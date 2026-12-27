"""The MCP2221A and I2CMini transports against fake devices: transfer order and errors."""
import pytest

from nfc.transport_usb import I2CMiniTransport, Mcp2221Transport


class FakeMcp:
    def __init__(self):
        self.log = []

    def I2C_speed(self, freq):
        self.log.append(("speed", freq))

    def I2C_write(self, addr, data, kind="regular"):
        self.log.append(("write", addr, bytes(data), kind))

    def I2C_read(self, addr, size=1, kind="regular"):
        self.log.append(("read", addr, size, kind))
        return bytes(size)


class FakeSerial:
    closed = False

    def close(self):
        self.closed = True


class FakeMini:
    def __init__(self, present=(0x50,), ack=True, short=False):
        self.log = []
        self.ser = FakeSerial()
        self.present, self.ack, self.short = list(present), ack, short

    def setspeed(self, khz):
        self.log.append(("speed", khz))

    def scan(self, silent=False):
        return self.present

    def start(self, addr, rw):
        self.log.append(("start", addr, rw))
        return self.ack

    def write(self, data):
        self.log.append(("write", bytes(data)))
        return True

    def read(self, n):
        self.log.append(("read", n))
        return bytes(n)

    def stop(self):
        self.log.append(("stop",))

    def regrd(self, addr, reg, n):
        self.log.append(("regrd", addr, reg, n))
        return bytes(n - 1 if self.short else n)


def test_mcp2221_exchange_uses_a_repeated_start():
    dev = FakeMcp()
    t = Mcp2221Transport(freq=400_000, device=dev)
    t.write(b"\x02\x80")
    assert t.exchange(b"\x7f", 2) == bytes(2)
    assert dev.log == [
        ("speed", 400_000),
        ("read", 0x50, 1, "regular"),  # presence check
        ("write", 0x50, b"\x02\x80", "regular"),
        ("write", 0x50, b"\x7f", "nonstop"),
        ("read", 0x50, 2, "restart"),
    ]


def test_i2cmini_one_byte_read_is_one_command():
    dev = FakeMini()
    t = I2CMiniTransport(device=dev)
    assert t.exchange(b"\x9f", 64) == bytes(64)
    assert dev.log == [("speed", 100), ("regrd", 0x50, 0x9F, 64)]


def test_i2cmini_two_byte_read_uses_a_repeated_start():
    dev = FakeMini()
    t = I2CMiniTransport(device=dev)
    del dev.log[:]
    t.exchange(b"\xfb\x6a", 1)
    assert dev.log == [
        ("start", 0x50, 0), ("write", b"\xfb\x6a"),
        ("start", 0x50, 1), ("read", 1), ("stop",),
    ]


def test_i2cmini_long_write_is_sent_in_blocks():
    dev = FakeMini()
    t = I2CMiniTransport(device=dev)
    del dev.log[:]
    t.write(bytes(100))
    assert [len(e[1]) for e in dev.log if e[0] == "write"] == [64, 36]


def test_mcp2221_missing_unit():
    class Silent(FakeMcp):
        def I2C_read(self, addr, size=1, kind="regular"):
            raise RuntimeError("Device did not ACK.")

    with pytest.raises(OSError, match="nothing answers"):
        Mcp2221Transport(device=Silent())


def test_i2cmini_errors():
    with pytest.raises(OSError, match="nothing answers"):
        I2CMiniTransport(device=FakeMini(present=()))
    with pytest.raises(OSError, match="NACK"):
        I2CMiniTransport(device=FakeMini(ack=False)).write(b"\x02\x00")
    with pytest.raises(OSError, match="returned 1 of 2"):
        I2CMiniTransport(device=FakeMini(short=True)).exchange(b"\x5e", 2)
    with pytest.raises(ValueError):
        I2CMiniTransport(freq=200_000, device=FakeMini())
