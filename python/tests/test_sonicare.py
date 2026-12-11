"""Sonicare password algorithm and field decoding, offline."""
from nfc import sonicare

UID = bytes.fromhex("04ECFCA2941090")
MFG = b"221214 12K"


def make_dump():
    d = bytearray(180)
    d[0:3], d[3], d[4:8] = UID[0:3], 0x88 ^ UID[0] ^ UID[1] ^ UID[2], UID[3:7]
    d[0x7E] = 0x10
    d[0x84:0x86] = (21600).to_bytes(2, "little")
    d[0x86:0x90] = MFG
    d[0x90:0x92] = (300).to_bytes(2, "little")
    d[0x92], d[0x93] = 2, 3
    d[0x98:0x9C] = (1_700_000_000).to_bytes(4, "little")
    return bytes(d)


def test_password_vector():
    assert sonicare.password(UID, MFG).hex().upper() == "61F0A50F"


def test_decode():
    info = sonicare.decode(make_dump())
    assert info["uid"] == UID and info["mfg"] == MFG
    assert info["head_name"] == "Premium All-in-One White"
    assert (info["runtime_s"], info["intended_runtime_s"]) == (300, 21600)
    assert (info["intensity"], info["mode"]) == ("high", "deep clean+")
    assert info["password"].hex().upper() == "61F0A50F"
    assert "2023-11-14" in sonicare.report(info)  # a plausible Unix time is shown as a date


def test_dump_file_round_trip():
    dump = make_dump()
    text = sonicare.dump_text(dump, bytes(8), bytes(32))
    assert text.count("\n") == 45 + 5 and text.startswith("# ")
    assert sonicare.load_dump(text) == dump
