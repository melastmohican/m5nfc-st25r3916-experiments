"""PN532 host frames (nfc/pn532.py): no hardware needed."""
import pytest

from nfc.pn532 import Pn532Error, build_frame, parse_frame


def test_short_frame():
    assert build_frame([0x02]) == bytes.fromhex("0000FF02FED4022A00")


def test_a_255_byte_apdu_needs_an_extended_frame():
    data = b"\x40\x01" + bytes(255)
    f = build_frame(data)
    assert f[:8] == bytes([0, 0, 0xFF, 0xFF, 0xFF, 0x01, 0x02, 0xFD])  # LEN = 258 with D4
    assert f[8:-2] == b"\xd4" + data
    assert (sum(f[8:-1]) & 0xFF) == 0


def test_parse_the_firmware_version_reply():
    assert parse_frame(bytes.fromhex("0000FF06FAD50332010607E800")) == bytes.fromhex("0332010607")


def test_parse_refuses_a_damaged_frame():
    with pytest.raises(Pn532Error):
        parse_frame(bytes.fromhex("0000FF06FAD50332010607E900"))
