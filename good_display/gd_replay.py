"""Send a captured e-paper app session to a real Good Display NFC board.

Run from the repo root:

    uv run --project python --with pyscard python good_display/gd_replay.py capture.txt [--dry-run]   # Feather reader
    uv run --project python python good_display/gd_replay.py capture.txt --ft232h
    uv run --project python python good_display/gd_replay.py capture.txt --pn532    # PN532 on the FT232H

Takes the `C>` lines of a `arduino/tools/emulate.py --mode sniff` capture, picks one image transfer (the
`F0 DB 02` handshake up to the first `F0 D4` refresh, plus the SELECT just before it) and sends the
APDUs unchanged through a reader. After the refresh it keeps the connection, and so the field, up
while polling `F0 DE` (busy): the board is powered by the field while the panel redraws.

Readers: --pn532 is the one that has drawn an image on a board (NFC-D3-0213). --ft232h (the M5 unit)
got only damaged replies from that board, and the default PC/SC reader has not been tried with one.
See good-display-nfc-eink-protocol.md.

Every command, the board's answer and the time it took go to <capture>.replay.log. The log holds the
board's UID line (ATS). A transfer can report success and still show shifted parts: look at the panel.
"""
import argparse
import sys
import time
from pathlib import Path

BUSY_QUERY = bytes.fromhex("F0DE000001")


def hexs(b):
    return " ".join(f"{x:02X}" for x in b)


def load_session(path):
    with open(path) as f:
        cmds = [bytes.fromhex(l.strip()[2:]) for l in f if l.strip().startswith("C>")]
    refresh = next((i for i, c in enumerate(cmds) if c[:2] == b"\xF0\xD4"), None)
    if refresh is None:
        sys.exit("no refresh (F0 D4) in the capture: the transfer is incomplete, capture it again")
    starts = [i for i in range(refresh) if cmds[i][:3] == b"\xF0\xDB\x02"]
    if not starts:
        sys.exit("no handshake (F0 DB 02) before the refresh")
    start = starts[-1]
    if start and cmds[start - 1][:2] == b"\x00\xA4":
        start -= 1
    session = cmds[start:refresh + 1]
    if not any(c[:2] == b"\xF0\xD2" for c in session):
        sys.exit("no image blocks (F0 D2) in the transfer")
    return session


class Ft232hCard:
    """The same connect/transmit/getATR calls as a pyscard connection, on the FT232H."""

    def __init__(self, wait=180):
        self.wait = wait

    def connect(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
        from nfc.isodep import IsoDep, RfIsoDepLink
        from nfc.nfca import select_card
        from nfc.st25r3916 import NfcError, St25r3916
        from nfc.transport import FtdiTransport

        self.transport = FtdiTransport()
        self.rf = St25r3916(self.transport)
        self.rf.init()
        # The board runs off the field: give it time to start, and keep trying while it is positioned.
        print(f"waiting up to {self.wait:.0f} s for the board...", flush=True)
        end = time.monotonic() + self.wait
        while True:
            self.rf.field_reset()
            time.sleep(0.3)
            try:
                card = select_card(self.rf)
                break
            except NfcError as exc:
                if time.monotonic() > end:
                    self.close()
                    sys.exit(f"no board found: {exc}")
        print(f"UID {card.uid_hex}  ATQA {card.atqa.hex()}  SAK {card.sak:02X}")
        if not card.sak & 0x20:
            sys.exit("not an ISO-DEP card: is the e-paper board on the unit?")
        self.dep = IsoDep(RfIsoDepLink(self.rf))
        self.dep.activate()

    def getATR(self):  # no ATR without PC/SC: the ATS instead
        return self.dep.ats

    def transmit(self, apdu):
        r = self.dep.transceive(bytes(apdu))
        if len(r) < 2:
            raise OSError(f"short answer: {r.hex()}")
        return list(r[:-2]), r[-2], r[-1]

    def close(self):
        try:
            self.rf.field_off()
        finally:
            self.transport.close()


class Pn532Card:
    """The same calls on a PN532 on the FT232H's I2C or SPI port (python/nfc/pn532.py)."""

    def __init__(self, wait=180, aim=False, spi=False, gate=None):
        self.gate = gate  # called with the PN532 before the transfer, to wait for a good position
        self.spi = spi
        self.wait = wait
        self.aim = aim

    def connect(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
        from nfc.pn532 import open_pn532

        self.pn = open_pn532(self.spi)
        self.pn.setup()
        if self.gate:
            try:
                self.gate(self.pn)
                self.pn.field(False)  # the transfer starts with a freshly powered board
                self.pn.setup()
            except BaseException:  # Ctrl-C included: leave the field off
                self.pn.abort()
                self.close()
                raise
        print(f"waiting up to {self.wait:.0f} s for the board...", flush=True)
        end = time.monotonic() + self.wait
        self.pn.field(True)
        if self.aim:
            input("field is on: move the board until its light is solid, then press Enter ")
        while True:
            time.sleep(0.3)  # the board runs off the field and needs time to start
            target = self.pn.list_target()
            if target:
                break
            if time.monotonic() > end:
                self.close()
                sys.exit("no board found")
            self.pn.field(False)  # a board left half-selected needs a restart
            time.sleep(0.05)
            self.pn.field(True)
        atqa, sak, uid, self.ats = target
        print(f"UID {uid.hex()}  ATQA {atqa.hex()}  SAK {sak:02X}")
        if not sak & 0x20:
            self.close()
            sys.exit("not an ISO-DEP card: is the e-paper board on the antenna?")

    def getATR(self):
        return self.ats

    def transmit(self, apdu):
        r = self.pn.exchange(apdu)
        if len(r) < 2:
            raise OSError(f"short answer: {r.hex()}")
        return list(r[:-2]), r[-2], r[-1]

    def close(self):
        try:
            self.pn.field(False)
        finally:
            self.pn.close()


def pcsc_card(name):
    from smartcard.System import readers

    reader = next((r for r in readers() if name in str(r)), None)
    if reader is None:
        sys.exit(f"no PC/SC reader matching {name!r}; found: {[str(r) for r in readers()]}")
    return reader.createConnection()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("capture")
    ap.add_argument("--ft232h", action="store_true", help="use the FT232H instead of a PC/SC reader")
    ap.add_argument("--pn532", action="store_true", help="use a PN532 on the FT232H's I2C port")
    ap.add_argument("--spi", action="store_true", help="with --pn532: the PN532 is wired for SPI, not I2C")
    ap.add_argument("--aim", action="store_true", help="with --pn532: hold the field on until Enter, to position the board")
    ap.add_argument("--reader", default="NFC CCID", help="part of the PC/SC reader name")
    ap.add_argument("--hold", type=float, default=30, help="longest wait after the refresh, seconds")
    ap.add_argument("--dry-run", action="store_true", help="print the APDUs, send nothing")
    args = ap.parse_args()

    session = load_session(args.capture)
    images = sum(c[:2] == b"\xF0\xD2" for c in session)
    print(f"{len(session)} APDUs, {images} image blocks")
    if args.dry_run:
        for c in session:
            print(f"{len(c):3d}  {hexs(c[:12])}{' ...' if len(c) > 12 else ''}")
        return 0

    conn = Pn532Card(aim=args.aim, spi=args.spi) if args.pn532 else Ft232hCard() if args.ft232h else pcsc_card(args.reader)
    conn.connect()
    try:
        return replay(conn, session, args)
    finally:
        if args.pn532 or args.ft232h:
            conn.close()


def replay(conn, session, args) -> int:
    with open(args.capture + ".replay.log", "w") as log:
        def note(line, show=True):
            log.write(line + "\n")
            log.flush()
            if show:
                print(line)

        def send(c, show=True):
            t0 = time.monotonic()
            data, sw1, sw2 = conn.transmit(list(c))
            ms = (time.monotonic() - t0) * 1000
            note("C> " + hexs(c), show=False)
            note("R> " + hexs([*data, sw1, sw2]), show=False)
            note(f"# {ms:.0f} ms", show=False)  # a slow block points to radio retries
            if show:
                print(f"{hexs(c[:5])}  ->  {hexs([*data, sw1, sw2])}")
            return data, sw1, sw2

        note(("ATS " if args.ft232h or getattr(args, "pn532", False) else "ATR ") + hexs(conn.getATR()))
        for c in session:
            try:
                _, sw1, sw2 = send(c)
            except Exception as exc:  # pyscard and the FT232H drivers raise different types
                note(f"no answer to {hexs(c[:5])}: {exc}")
                if c[1] != 0xD4:
                    return 1
                break  # the panel may be redrawing: keep the field on
            # the SELECT is only an iOS requirement
            if c[0] == 0xF0 and (sw1, sw2) != (0x90, 0x00):
                what = "refresh refused" if c[1] == 0xD4 else "stopped"
                note(f"{what}: the board answered {sw1:02X} {sw2:02X}")
                return 1

        start = time.monotonic()
        while time.monotonic() - start < args.hold:
            time.sleep(1)
            try:
                data, sw1, sw2 = send(BUSY_QUERY)
            except Exception as exc:  # keep the field on for the rest of the hold time
                note(f"busy query failed: {exc}")
                continue
            if (sw1, sw2) != (0x90, 0x00):  # seen: 68 C6 in place of a lost refresh answer
                note(f"failed: the board answered {sw1:02X} {sw2:02X}")
                return 1
            elapsed = time.monotonic() - start
            # at least 3 s, in case the panel has not raised BUSY yet. Colour panels need longer: a
            # 1.54" four-colour one answered idle after 6 s, and switching the field off cuts its power
            if elapsed >= getattr(args, "min_wait", 20 if session[-1][2] == 0x85 else 3) and (sw1, sw2) == (0x90, 0x00) and data[:1] == [0]:
                note(f"idle after {elapsed:.0f} s: check the panel")
                return 0
        note(f"no idle answer within {args.hold:.0f} s: check the panel and the log")
        return 1


if __name__ == "__main__":
    sys.exit(main())
