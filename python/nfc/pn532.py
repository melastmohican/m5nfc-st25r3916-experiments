"""A minimal PN532 reader on the FT232H's I2C port, enough to talk APDUs to an ISO-DEP card.

The PN532 does RATS, chaining and waiting-time extension itself, so this is only the host frame
format (PN532 user manual UM0701-02, section 6.2) and a few commands.
"""
import time

ADDR = 0x24
_ACK = bytes.fromhex("0000FF00FF00")


class Pn532Error(Exception):
    pass


def build_frame(data):
    """Host-to-PN532 frame for `data` (command code and parameters), extended if it is long."""
    body = b"\xd4" + bytes(data)
    n = len(body)
    if n <= 0xFF:
        head = bytes([n, -n & 0xFF])
    else:
        head = bytes([0xFF, 0xFF, n >> 8, n & 0xFF, -((n >> 8) + (n & 0xFF)) & 0xFF])
    return b"\x00\x00\xff" + head + body + bytes([-sum(body) & 0xFF, 0])


def parse_frame(raw):
    """The data (response code and values) of a PN532-to-host frame."""
    i = raw.find(b"\x00\xff")
    if i < 0:
        raise Pn532Error(f"no frame start in {raw[:16].hex()}")
    p = i + 2
    if raw[p:p + 2] == b"\xff\xff":
        n, p = raw[p + 2] << 8 | raw[p + 3], p + 5
    else:
        n, p = raw[p], p + 2
    body = raw[p:p + n]
    if len(body) != n or n < 1 or p + n >= len(raw) or (sum(body) + raw[p + n]) & 0xFF:
        raise Pn532Error("truncated or damaged frame")
    if body[0] != 0xD5:
        raise Pn532Error(f"error frame: {body.hex()}")
    return bytes(body[1:])


class Pn532:
    def __init__(self, url="ftdi://ftdi:232h/1", freq=100_000):
        from pyftdi.i2c import I2cController

        self._ctrl = I2cController()
        self._ctrl.configure(url, frequency=freq)
        self._port = self._ctrl.get_port(ADDR)

    def close(self):
        self._ctrl.terminate()

    def _read(self, n, timeout):
        """Wait for the ready bit, then read n bytes (without the status byte)."""
        from pyftdi.i2c import I2cNackError

        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try:
                if self._port.read(1)[0] & 1:
                    return bytes(self._port.read(n + 1))[1:]
            except I2cNackError:
                pass  # the PN532 NACKs while it is busy
            time.sleep(0.005)
        raise Pn532Error("PN532 not ready (timeout)")

    def command(self, data, timeout=1.0, max_response=280):
        from pyftdi.i2c import I2cNackError

        frame = build_frame(data)
        for attempt in range(3):  # the first write after sleep can be NACKed
            try:
                self._port.write(frame)
                break
            except I2cNackError:
                if attempt == 2:
                    raise
                time.sleep(0.01)
        if self._read(6, 1.0) != _ACK:
            raise Pn532Error("no ACK")
        res = parse_frame(self._read(max_response, timeout))
        if res[0] != data[0] + 1:
            raise Pn532Error(f"unexpected response {res.hex()}")
        return res[1:]

    def setup(self):
        """Returns the firmware version (IC, version, revision, support)."""
        version = self.command([0x02])
        self.command([0x14, 0x01, 0x00, 0x01])  # SAMConfiguration: normal mode
        self.command([0x32, 0x05, 0xFF, 0x01, 0x02])  # give up after a few activation attempts
        self.command([0x32, 0x02, 0x00, 0x0B, 0x10])  # longest wait for a card answer: 3.3 s
        return version

    def field(self, on):
        self.command([0x32, 0x01, 0x01 if on else 0x00])

    def list_target(self):
        """One ISO 14443-A card as (atqa, sak, uid, ats), or None. Does RATS for ISO-DEP cards."""
        r = self.command([0x4A, 0x01, 0x00], timeout=2.0)
        if not r or r[0] == 0:
            return None
        n = r[5]
        return r[2:4], r[4], r[6:6 + n], r[6 + n:]

    def exchange(self, apdu, timeout=10.0):
        r = self.command(b"\x40\x01" + bytes(apdu), timeout=timeout)
        if r[0] & 0x3F:
            raise Pn532Error(f"card exchange failed, status 0x{r[0] & 0x3F:02X}")
        return r[1:]
