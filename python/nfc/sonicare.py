"""Philips Sonicare BrushSync head: an NTAG213 with a usage counter, decoded from a dump.

Field map (byte addresses, 4 bytes per page) from kuenzi.dev/toothbrush and
blog.mbirth.uk/2026/03/29/sonicare-brush-head-nfc-data.html. Password algorithm from ATC1441's
gist 41af75048e4c22af1f5f0d4c1d94bb56 (test vector in tests/test_sonicare.py).

    0x7E        head type (0x01..0x16)
    0x84-0x85   intended total runtime in seconds (usually 21600)
    0x86-0x8F   manufacturing code, ASCII, also printed on the head
    0x90-0x91   accumulated runtime in seconds
    0x92        last intensity (0 low, 1 medium, 2 high)
    0x93        last mode (0 clean, 1 white+, 2 gum health, 3 deep clean+)
    0x98-0x9B   32-bit value, little-endian, written by the handle; mbirth reads it as the
                time of the last brushing, but on a used head it read 57597087 (not a Unix time)
                and a head stayed 0 after one session, so it is only shown raw

16 bit fields are little-endian (the intended runtime 0x5460 = 21600 s reads that way on a real
head). decode() keeps the raw bytes next to the reading. The page after the last user page (0x2B) holds the
password and always reads as zeros.
"""
from __future__ import annotations

from .nfca import Reader, t2_read
from .st25r3916 import NfcError

PAGES = 45  # NTAG213
PWD_AUTH = 0x1B
MFG_START, MFG_LEN = 0x86, 10

HEAD_TYPES = {0x10: "Premium All-in-One White", 0x11: "Premium All-in-One Black"}
INTENSITY = {0: "low", 1: "medium", 2: "high"}
MODE = {0: "clean", 1: "white+", 2: "gum health", 3: "deep clean+"}


def _crc16(data: bytes, seed: int) -> int:
    crc = seed
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def password(uid: bytes, mfg: bytes) -> bytes:
    """4-byte PWD_AUTH password: CRC-16/0x1021 of the UID (seed 0x49A3), then of the MFG string
    seeded with that CRC. The 32-bit value has the MFG CRC in the high half and the UID CRC in the
    low half, each with its bytes swapped, and goes out most significant byte first (the byte
    order of the Flipper app soniclear_pwd.c, which authenticates real heads)."""
    c1 = _crc16(uid, 0x49A3)
    c2 = _crc16(mfg, c1)
    return bytes([c2 & 0xFF, c2 >> 8, c1 & 0xFF, c1 >> 8])


def read_dump(rf: Reader) -> bytes:
    """All 45 pages (180 bytes). READ returns 4 pages, so pages 41-44 are one read."""
    out = b""
    for page in range(0, 41, 4):
        out += t2_read(rf, page)
    out += t2_read(rf, 41)[4:16]
    return out[:PAGES * 4]


def uid_of(dump: bytes) -> bytes:
    """7-byte UID from pages 0-1 (the check byte BCC0 sits at byte 3)."""
    return dump[0:3] + dump[4:8]


def mfg_of(dump: bytes) -> bytes:
    return dump[MFG_START:MFG_START + MFG_LEN]


def decode(dump: bytes) -> dict:
    if len(dump) < PAGES * 4:
        raise NfcError(f"dump is {len(dump)} bytes, need {PAGES * 4}")
    le16 = lambda a: dump[a] | dump[a + 1] << 8
    mfg = mfg_of(dump)
    ts = int.from_bytes(dump[0x98:0x9C], "little")
    return {
        "uid": uid_of(dump),
        "head_type": dump[0x7E],
        "head_name": HEAD_TYPES.get(dump[0x7E], "unknown"),
        "intended_runtime_s": le16(0x84),
        "intended_runtime_raw": dump[0x84:0x86],
        "mfg": mfg,
        "runtime_s": le16(0x90),
        "runtime_raw": dump[0x90:0x92],
        "intensity": INTENSITY.get(dump[0x92], f"unknown ({dump[0x92]})"),
        "mode": MODE.get(dump[0x93], f"unknown ({dump[0x93]})"),
        "last_brush_unix": ts,
        "last_brush_raw": dump[0x98:0x9C],
        "password": password(uid_of(dump), mfg),
        "ndef_url": _url(dump),
    }


def _url(dump: bytes) -> str | None:
    """The URI record from the NDEF TLV at byte 0x10 (https://www. prefix = 0x02)."""
    if dump[0x10] != 0x03:
        return None
    body = dump[0x12:0x12 + dump[0x11]]
    i = body.find(b"U")
    if i < 0 or i + 1 >= len(body):
        return None
    prefix = {0x01: "http://www.", 0x02: "https://www.", 0x03: "http://", 0x04: "https://"}
    return prefix.get(body[i + 1], "") + body[i + 2:].decode("ascii", "replace")


def authenticate(rf: Reader, pwd: bytes) -> bytes:
    """PWD_AUTH; returns the 2-byte PACK. A wrong password counts against AUTHLIM (3 on these
    heads), so only call this with a password that matched the test vector's algorithm."""
    pack = rf.transceive(bytes([PWD_AUTH]) + pwd, tx_crc=True, rx_crc=True)
    if len(pack) != 2:
        raise NfcError("PWD_AUTH refused (wrong password, or the tag is locked)")
    return pack


def dump_text(dump: bytes, version: bytes = b"", signature: bytes = b"") -> str:
    """A dump file: '#' comment lines, then one page per line as 8 hex digits (45 lines)."""
    info = decode(dump)
    lines = ["# Philips Sonicare brush head, NTAG213 dump, page 0 first",
             f"# UID {':'.join(f'{b:02X}' for b in info['uid'])}  MFG {info['mfg'].decode('ascii', 'replace')}"]
    if version:
        lines.append(f"# GET_VERSION {version.hex(' ').upper()}")
    if signature:
        lines.append(f"# SIGNATURE {signature.hex().upper()}")
    lines.append(f"# runtime {info['runtime_s']} s, password {info['password'].hex().upper()}")
    lines += [dump[i:i + 4].hex().upper() for i in range(0, PAGES * 4, 4)]
    return "\n".join(lines) + "\n"


def load_dump(text: str) -> bytes:
    """Inverse of dump_text; also takes plain hex in any spacing. '#' starts a comment."""
    body = "".join(line.split("#")[0] for line in text.splitlines())
    return bytes.fromhex("".join(body.split()))


def report(info: dict) -> str:
    from datetime import datetime, timezone
    mfg = info["mfg"].decode("ascii", "replace")
    ts = info["last_brush_unix"]
    when = (datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            if 1_700_000_000 <= ts < 2_500_000_000 else f"{ts} (not a Unix time)")
    lines = [
        f"UID:               {':'.join(f'{b:02X}' for b in info['uid'])}",
        f"Head type:         0x{info['head_type']:02X} {info['head_name']}",
        f"Runtime:           {info['runtime_s']} s of {info['intended_runtime_s']} s "
        f"(raw {info['runtime_raw'].hex(' ')} / {info['intended_runtime_raw'].hex(' ')}, little-endian)",
        f"MFG code:          {mfg!r}",
        f"Last intensity:    {info['intensity']}",
        f"Last mode:         {info['mode']}",
        f"Value at 0x98:     {when} (raw {info['last_brush_raw'].hex(' ')})",
        f"NDEF URL:          {info['ndef_url']}",
        f"Computed password: {info['password'].hex().upper()}",
    ]
    return "\n".join(lines)


if __name__ == "__main__":  # offline: python -m nfc.sonicare dump.hex (hex digits, any spacing)
    import sys
    print(report(decode(load_dump(open(sys.argv[1]).read()))))
