# M5Stack NFC unit (ST25R3916): read, write and emulate NTAG215 tags

Six ways to read and write NTAG215 NFC tags, and to make the unit act as a tag, with an [M5Stack NFC Universal Unit (ST25R3916)](https://shop.m5stack.com/products/nfc-universal-unit-st25r3916), a small I2C module with a 13.56 MHz antenna:

| Folder | Setup | You use it as |
|---|---|---|
| [`python/`](python) | Mac, FT232H breakout, the unit | a command-line tool |
| [`micropython/`](micropython) | Feather RP2350 running MicroPython, the unit | a USB smart-card (PC/SC) reader and a serial command line |
| [`arduino/`](arduino) | Feather RP2350 running Arduino-Pico firmware, the unit | a USB smart-card (PC/SC) reader and a serial command line |
| [`tinygo/`](tinygo) | Feather RP2350 running TinyGo (Go) firmware, the unit | a USB smart-card (PC/SC) reader and a serial command line |
| [`rust/`](rust) | Feather RP2350 running Rust (Embassy) firmware, the unit | a USB smart-card (PC/SC) reader and a serial command line |
| [`zephyr/`](zephyr) | Feather RP2350 running Zephyr (C++) firmware, the unit | a USB smart-card (PC/SC) reader and a serial command line |

```
python/        Mac --USB--> FT232H ----------I2C--+
micropython/   Mac --USB--> Feather RP2350 --I2C--+--> M5Stack NFC unit --13.56 MHz--> NTAG215 tag
arduino/       Mac --USB--> Feather RP2350 --I2C--+
tinygo/        Mac --USB--> Feather RP2350 --I2C--+
rust/          Mac --USB--> Feather RP2350 --I2C--+
zephyr/        Mac --USB--> Feather RP2350 --I2C--+
```

| `python/`: FT232H and the unit | `micropython/`, `arduino/`, `tinygo/`, `rust/`, `zephyr/`: Feather RP2350 and the unit |
|---|---|
| <img src="images/ft232h-nfc-unit.jpg" width="300" alt="FT232H breakout connected to the NFC unit"> | <img src="images/feather-nfc-unit.jpg" width="400" alt="Feather RP2350 connected to the NFC unit"> |

The five Feather variants present a standard CCID reader, so the Mac needs no custom driver: `pyscard`, OpenSC, `pcsctest` and `system_profiler` all work with them.

## What all six do

- Find a tag and print its UID, ATQA and SAK, and tell whether it is an NTAG215.
- Identify an NTAG (`ident`: version, signature, counter) and a DESFire card (`desfire`: ATS, version, application IDs; no keys).
- Dump all 135 pages (4 bytes each).
- Read and write NDEF text and URI records. A phone (iPhone, NFC Tools) reads the records written by `python/` and `arduino/`; the `micropython/`, `tinygo/`, `rust/` and `zephyr/` records have not been checked with a phone.
- Write single pages, and read each one back to verify it.
- Refuse writes to the UID, lock bytes, capability container and configuration pages unless forced. Those bits are one-way, so use a spare tag if you experiment with them.
- Act as a tag: `emulate` makes the unit answer like an NTAG215 (Type 2) or an NFC Forum Type 4 NDEF tag (ISO-DEP), so a phone can read it and write NDEF to it. See "Acting as a tag" below.

## Acting as a tag

The ST25R3916 can be the tag as well as the reader. The chip answers REQA and anticollision by itself from its passive target memory, and the firmware answers everything after that. A phone allows about 5 ms for the tag's first reply, so every state change on the way from select to the first command has to be fast.

| Mode | The unit pretends to be | What a phone does |
|---|---|---|
| `t2` | an NTAG215 (135 pages: `READ`, `FAST_READ`, `WRITE`, `GET_VERSION`, `READ_SIG`, `HLTA`) | identifies it as an NTAG215 and writes a text record |
| `t4` | an NFC Forum Type 4 NDEF tag (ISO-DEP: RATS/ATS, I-, R- and S-blocks, NDEF files `E103` and `E104`) | selects the NDEF application, reads the capability container, writes a record |
| `sniff` | an ISO-DEP card that logs every APDU | whatever the app sends is recorded |

Checked on 21 Nov 2026 with an iPhone and the NFC Tools app, in `t2` and `t4`, in all six folders: the phone identified the tag, wrote a text record, and `emu-dump` decoded it. `sniff` has been tried in `arduino/` and `python/`, with Good Display's NFC-D3-Pro app (see [`good_display/good-display-nfc-eink-protocol.md`](good_display/good-display-nfc-eink-protocol.md)).

`python/` needed one more trick. `pyftdi` does one USB round trip per I2C byte, which made a Type 2 command take about 11 ms, too slow for a phone. Sending raw MPSSE batches (one USB write and one read) at 400 kHz brings it to about 1.7 ms. Details are in [`python/README.md`](python/README.md#acting-as-a-tag).

On the Feather builds, start `emulate` before you bring the phone close: the PC/SC reader otherwise probes for a card every 300 ms with its field on, and an iPhone near a reader field opens Wallet.

Writing pictures to Good Display's NFC e-paper boards without their app is in [`good_display/`](good_display/README.md).

## Shared interface

The goal is the same functionality in every implementation: the same command set, the same output and the same PC/SC behaviour. This section is that target; the last table says which pieces each folder has today. `python/` has no PC/SC side because the FT232H is an I2C adapter, not a reader.

### Commands (`python/`: `python -m nfc.cli <command>`; the Feather variants: type the command on the USB serial port at 115200 baud)

Every command on the serial port ends with a line `ok` or `error: <reason>`.

| Command | What it does | Output |
|---|---|---|
| `chip` | Checks that the ST25R3916 answers. | `ST25R3916 present: type=0x05 revision=2` |
| `detect` | Finds a card. | `UID:  04:64:31:66:D3:2A:81`, `ATQA: 4400  SAK: 0x00`, then `Type: NTAG215`, or for an ISO-DEP card `Type: ISO-DEP card (ISO 14443-4); try desfire` |
| `dump` | All 135 pages of an NTAG215. | one line per page: number, 4 hex bytes, ASCII |
| `read-ndef` | Decodes the NDEF message. (Type 4 tags over ISO-DEP too, in `python/` only.) | `text[en]: hello`, `uri: https://example.com`, or `no NDEF message` |
| `write-ndef [--text T] [--lang L] [--uri U]` | Writes text and/or URI records. | `wrote N page(s)` (pages that already match are skipped) |
| `write-page <page> <8 hex> [--force]` | Writes one page and reads it back. | `page 20 = 52555354 (verified where readable)` |
| `cycles [N]` | N rounds of select and full dump, compared with the first. | `50/50 cycles OK; per cycle avg 167 ms, max 168 ms` |
| `ident` | NTAG identification: `GET_VERSION` (NTAG21x datasheet 10.1), `READ_SIG` (10.8), `READ_CNT` (10.6). | `Version: 00 04 04 02 01 00 11 03`, `Type: NTAG215 (NXP)`, `Signature: <64 hex digits>`, `Counter: 0` or `Counter: not readable (NAK)` |
| `desfire` | ISO-DEP identification of a DESFire card, no keys. | `UID`, `ATQA`/`SAK`, `ATS:  06 75 77 81 02 80`, `Version: HW 1.0 SW 1.4 vendor 0x04 type 0x01 storage 4096 bytes`, `Card UID`, the `GET_VERSION` and `GET_APPLICATION_IDS` status words, one `AID` line per application |
| `emulate [S] [t2\|t4\|sniff]` | Acts as a tag (UID `04112233445566`) for S seconds (default 30) or until a byte arrives on the serial port (`python/`: `tools/listen_probe.py`). `t2` is an NTAG215, `t4` a Type 4 NDEF tag, `sniff` an ISO-DEP card that logs every APDU. | the event log and a summary |
| `emu-dump` | What the last `emulate` run captured: the tag memory or NDEF file, decoded NDEF, or the APDUs (`C>` command, `R>` answer). | memory dump, `text[en]: ...`, or APDU lines |
| `help` | Lists the commands. | |

Allowed to differ: developer conveniences such as `bootsel` (Rust).

### PC/SC reader (Feather variants)

The reader presents a CCID device. The ATR is `3B 8F 80 01 80 4F 0C A0 00 00 03 06 03 00 03 00 00 00 00 68` for Type 2 tags, and for an ISO-DEP card it is built from the card's ATS (`3B 81 80 01 80 80` for a DESFire EV1). Card insert and remove events are sent.

| APDU | Meaning | Reply |
|---|---|---|
| `FF CA 00 00 <Le>` | UID (answered by the reader, for any card) | UID + `90 00` |
| `FF B0 00 <page> <Le>` | Read `Le` bytes from `page` (`Le` = 0 reads 16), up to 255 | data + `90 00` |
| `FF D6 00 <page> 04 <4 bytes>` | Write one page, then read it back | `90 00` |
| `FF 60 00 00 00` | NTAG `GET_VERSION` | 8 bytes + `90 00` |
| `FF 3C 00 00 00` | NTAG `READ_SIG` | 32 bytes + `90 00` |
| `FF 39 00 02 00` | NTAG `READ_CNT` | 3 bytes (counter, low byte first) + `90 00` |
| anything else, card is ISO-DEP | passed to the card unchanged; the card's reply and status words come back | card's reply |

The code after `FF` is the native command code. Status words: `6A 82` a read beyond the last page, or the tag refused the page address (NAK `0h`); `69 82` write refused (UID, lock bytes, capability container, configuration, password pages, or a page beyond the last); `65 81` memory failure (any other NAK, or a failed read-back); `67 00` wrong length; `6B 00` bad P1/P2; `6A 81` the tag does not support the command or refused it with a NAK (`ident` APDUs); `6D 00` unknown instruction; `6E 00` unknown class (Type 2 tags). If a Type 2 tag does not answer an `ident` APDU, the reader reselects it: a tag that still answers gives `6A 81`, a missing tag is reported absent.

### What each folder has today

| | `python/` | `micropython/` | `arduino/` | `tinygo/` | `rust/` | `zephyr/` |
|---|---|---|---|---|---|---|
| `chip`, `detect`, `dump`, `read-ndef`, `write-ndef`, `write-page` | yes | yes | yes | yes | yes | yes |
| `cycles` | yes | yes | yes | yes | yes | yes |
| `ident` and the `FF 60/3C/39` APDUs | yes (`ident` only: no PC/SC side) | yes | yes | yes | yes | yes |
| `desfire` | yes | yes | yes | yes | yes | yes |
| `emulate [S] [t2\|t4\|sniff]` and `emu-dump` | yes (`tools/listen_probe.py`, 400 kHz, batched I2C) | yes | yes | yes | yes | yes |
| `FF CA`, `FF B0`, `FF D6` | n/a | yes | yes | yes | yes | yes |
| ISO-DEP pass-through, ATR from the ATS | n/a | yes | yes | yes | yes | yes |
| `FF CA` answered by the reader for ISO-DEP cards | n/a | yes | yes | yes | yes | yes |
| Insert and remove events | n/a | yes | yes | yes | yes (not while an ISO-DEP session is open) | yes |
| Same `UID` format everywhere (colons) | yes | n/a | yes | yes | yes | yes |

## Comparison

| | `python/` | `micropython/` | `arduino/` | `tinygo/` | `rust/` | `zephyr/` |
|---|---|---|---|---|---|---|
| Runs on | Mac (Python 3.10+, `uv`) | Feather RP2350, MicroPython | Feather RP2350, Arduino-Pico (C++, PlatformIO) | Feather RP2350, TinyGo (Go) | Feather RP2350, Rust (Embassy, Cargo) | Feather RP2350, Zephyr (C++, west) |
| Talks to the unit through | FT232H via `pyftdi` | the Feather's Qwiic port (I2C1) | the Feather's Qwiic port (I2C1) | the Feather's Qwiic port (I2C1) | the Feather's Qwiic port (I2C1), driver crate `rnfc-st25r39` | the Feather's Qwiic port (I2C1) |
| Extra hardware | FT232H breakout | Qwiic cable | Qwiic cable | Qwiic cable | Qwiic cable | Qwiic cable |
| Interface to the Mac | CLI: `python -m nfc.cli` | USB PC/SC reader and serial CLI | USB PC/SC reader and serial CLI | USB PC/SC reader and serial CLI | USB PC/SC reader and serial CLI | USB PC/SC reader and serial CLI |
| Commands | `chip`, `detect`, `dump`, `read-ndef`, `write-ndef`, `write-page`, `ident`, `desfire`, `cycles`, `emulate`, `emu-dump` | the shared pseudo-APDUs (`FF CA`, `FF B0`, `FF D6`, `FF 60/3C/39`, ISO-DEP pass-through) and the same serial commands as `python/` | the same | the same | the same | the same |
| Live card insert and remove events | no | yes | yes | yes | yes | yes |
| Full 135-page dump | about 0.7 s | about 260 ms | about 180 ms | about 184 ms | about 167 ms | about 162 ms |
| Longest read per command | n/a | 255 bytes | 255 bytes | 255 bytes | 255 bytes | 255 bytes |
| Tests | 46 (1 skipped), against a software fake chip or a scripted card | 60: the CCID message layer, the serial CLI, `ident`, the APDUs, pass-through, and the ISO-DEP framing (Annex B scenarios) against a fake chip or a scripted card | 5 host test programs: the CCID message layer, `ident`, the ISO-DEP framing (Annex B scenarios) and the Type 2 and ISO-DEP tag models; `cycles` on hardware | 24 Go tests: NDEF, CRC, the CCID message layer, `ident`, NAK mapping, and the ISO-DEP framing (Annex B scenarios); `cycles` on hardware | 18 host tests (CCID layer, NDEF, guards, parsing, tag models); `cycles` on hardware | 5 host test programs (the same as `arduino/`); `cycles` on hardware |
| Reliability run | 50 of 50 dumps | 20 of 20 dumps | 50 of 50 dumps | 50 of 50 dumps | 50 of 50 dumps | 50 of 50 cycles |
| Easiest to change | yes: a script on the Mac | yes: Python on the board, no build | needs a PlatformIO build | needs TinyGo and a copy to the BOOTSEL drive | needs Rust, picotool and a first BOOTSEL; the chip driver is a dependency, not code to edit | needs a Zephyr workspace (about 7 GB), `west` and a copy to the BOOTSEL drive; the heaviest setup of the six |

How to choose:

- **`python/`** if you want to script tag access from the Mac and have an FT232H.
- **`micropython/`**, **`arduino/`**, **`tinygo/`**, **`rust/`** or **`zephyr/`** if you want a USB reader that any PC/SC software can use. `arduino/` is faster and handles longer reads; `micropython/` is quicker to modify; `tinygo/` is the same as `arduino/` written in Go; `rust/` is the same again in Rust, and the only one that reuses a published chip driver instead of porting one; `zephyr/` is the `arduino/` code on the Zephyr RTOS, with its own USB CCID class because Zephyr has none.
- Only one firmware can be on a Feather at a time. Switching between `micropython/`, `arduino/`, `tinygo/`, `rust/` and `zephyr/` means flashing the board again; each README says how.

## Supported tags and limits

- Reading and writing work for NTAG215 and other Type 2 tags with 4- or 7-byte UIDs. Only NTAG215 has been tested.
- Other ISO 14443-A cards are detected (UID, ATQA, SAK) but their content cannot be read. DESFire cards, such as an ORCA card, are identified through an ISO-DEP layer that every folder has (`desfire`), and the five Feather readers pass unauthenticated commands through to them over PC/SC; file contents need keys, which this repo does not have.
- Peer-to-peer (NFC-DEP with LLCP and SNEP) exists in `python/` only: `tools/dep_probe.py` and `tools/snep_receive.py` let the unit receive an NDEF message from a PN532 running the Seeed `p2p_raw` example, and `tools/snep_send.py` sends one to it (see [`python/README.md`](python/README.md)). It was tested with a PN532 only, since phones no longer do peer-to-peer. The Feather variants do not have it.
- The unit is powered from the Feather's Qwiic 3.3V, or from 5V with the FT232H. Read range was tested only with a tag or card lying on the unit.
- Passports were not readable. A US passport (issued 2020, closed and open, four positions, a 3-minute scan) gave no answer on NFC-A, and no answer on NFC-B either, although the reader's antenna measurably coupled to the passport's. No known Type B card was available to check the NFC-B probe (`python/tools/probe_nfc_b.py`), so whether the cause is too little field, a Type B chip, or this passport is open.

## Getting started

Pick a folder and follow its README: it lists the hardware, the wiring, the setup and a check that everything works.

- [`python/README.md`](python/README.md)
- [`micropython/README.md`](micropython/README.md)
- [`arduino/README.md`](arduino/README.md)
- [`tinygo/README.md`](tinygo/README.md)
- [`rust/README.md`](rust/README.md)
- [`zephyr/README.md`](zephyr/README.md)

## Hardware

- [M5Stack NFC Universal Unit (ST25R3916)](https://shop.m5stack.com/products/nfc-universal-unit-st25r3916): I2C address 0x50, runs from 5V with its own 3.3V regulator and I2C pull-ups
- [Adafruit FT232H breakout](https://shop.adafruit.com/products/2266) for `python/`
- Adafruit Feather RP2350 (the PSRAM/HSTX model) for `micropython/`, `arduino/`, `tinygo/`, `rust/` and `zephyr/`
- NTAG215 tags
- A MIFARE DESFire card for `desfire` (an ORCA transit card was used)

## License

[MIT](LICENSE).
