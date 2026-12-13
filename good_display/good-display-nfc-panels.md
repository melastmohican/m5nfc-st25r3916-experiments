# Panels supported by NFC-D3-Pro

Read from the Android app (`NFC-D3-Pro.apk`, decompiled with JADX, never run): `data.setEpdInit` holds one script per panel and colour, `writeTag` sends it.
No captures are needed to get these. How the protocol works is in [good-display-nfc-eink-protocol.md](good-display-nfc-eink-protocol.md).

**What is solid and what is not:**

- Everything except the last two columns comes from the app's code.
- **The app never names a panel or a controller IC.** "Likely panel" and "IC" are matched by size, resolution and colour against a list of Good Display panels. Treat them as inferred.
- Drawn on a real board (NFC-D3-0213): **1.54" BWR**, **2.13" BW**, **2.13" BWRY**, **2.66" BW** and **2.66" BWR**. Six transfers captured from the iOS app matched the Android scripts byte for byte; the rest is code reading.

## BW: black/white (2-colour)

| App size | Type | Pixels | `A0` res, chan | `F0 DA` | Set-up bytes | Script | Image | Likely panel | IC | Owned |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.97" | BW | 88 x 184 | `07 20` | `F00720` | 103 | S | 1 x 2,024 B (9 blocks) | none found | unknown |  |
| 1.53" | BW | 152 x 152 | `12 20` | `F01220` | 98 | S | 1 x 2,888 B (12 blocks) | GDEY0154D61LT | SSD1680 |  |
| 1.54" | BW | 200 x 200 | `12 20` | `F01220` | 98 | S | 1 x 5,000 B (20 blocks) | GDEY0154D67 | SSD1681 |  |
| 2.13" | BW | 122 x 250 | `00 20` | `F00020` | 103 | S | 1 x 4,000 B (16 blocks) | GDEY0213B74 / GDEM0213B74 | SSD1680 | **yes** (both; GDEM0213B74 proven) |
| 2.66" | BW | 152 x 296 | `06 20` | `F00620` | 103 | S | 1 x 5,624 B (23 blocks) | GDEY0266T90 | SSD1680 | **yes** |
| 2.7" | BW | 176 x 264 | `04 20` | `F00420` | 98 | S | 1 x 5,808 B (24 blocks) | GDEY027T91 | SSD1680 |  |
| 2.9" | BW | 128 x 296 | `01 20` | `F00120` | 103 | S | 1 x 4,736 B (19 blocks) | GDEY029T94 | SSD1680 |  |
| 3.7" | BW | 240 x 416 | `51 20` | `F05120` | 94 | U | 2 x 12,480 B (50 blocks) | GDEY037T03 | UC8253 | **yes** |
| 4.2" | BW | 400 x 300 | `03 30` | `F00330` | 99 | S | 2 x 15,000 B (60 blocks) | GDEY042T81 | SSD1683 | **yes** |

## BWR: black/white/red (3-colour)

| App size | Type | Pixels | `A0` res, chan | `F0 DA` | Set-up bytes | Script | Image | Likely panel | IC | Owned |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.97" | BWR | 88 x 184 | `07 30` | `F00730` | 104 | S | 2 x 2,024 B (9 blocks) | none found | unknown |  |
| 1.53" | BWR | 152 x 152 | `12 20` | `F01230` | 99 | S | 2 x 2,888 B (12 blocks) | GDEM0154Z91 | SSD1680 |  |
| 1.54" | BWR | 200 x 200 | `12 30` | `F01230` | 99 | S | 2 x 5,000 B (20 blocks) | GDEM0154Z90 | SSD1681 | **yes** |
| 2.13" | BWR | 122 x 250 | `00 30` | `F00030` | 104 | S | 2 x 4,000 B (16 blocks) | GDEY0213Z98 | SSD1680 (inferred) |  |
| 2.66" | BWR | 152 x 296 | `06 30` | `F00630` | 104 | S | 2 x 5,624 B (23 blocks) | GDEY0266Z90 | SSD1680 | **yes** |
| 2.7" | BWR | 176 x 264 | `04 30` | `F00430` | 99 | S | 2 x 5,808 B (24 blocks) | GDEM027Z71 | SSD1680 |  |
| 2.9" | BWR | 128 x 296 | `01 30` | `F00130` | 104 | S | 2 x 4,736 B (19 blocks) | GDEY029Z95 | SSD1680 |  |
| 3.7" | BWR | 240 x 416 | `51 30` | `F05130` | 94 | U | 2 x 12,480 B (50 blocks) | GDEY037Z03 | UC8253 |  |
| 4.2" | BWR | 400 x 300 | `03 30` | `F00330` | 99 | S | 2 x 15,000 B (60 blocks) | GDEY042Z98 | SSD1683 |  |

## BWRY: black/white/red/yellow (4-colour)

| App size | Type | Pixels | `A0` res, chan | `F0 DA` | Set-up bytes | Script | Image | Likely panel | IC | Owned |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.97" | BWRY | 88 x 184 | `07 20` | `F00720` | 133 | Q | 1 x 4,048 B (17 blocks) | none found | unknown |  |
| 1.53" | BWRY | 152 x 152 | `12 20` | `F01220` | 90 | Q | 1 x 5,776 B (24 blocks) | GDEY0154F51 | JD79661 |  |
| 1.54" | BWRY | 200 x 200 | `12 20` | `F01220` | 82 | Q | 1 x 10,000 B (40 blocks) | GDEM0154F51H | JD79660 | **yes** (also GDEM0154F61H, other IC) |
| 2.13" | BWRY | 128 x 250 | `00 20` | `F00020` | 80 | Q | 1 x 8,000 B (32 blocks) | GDEY0213F51 | JD79661 | **yes** (also GDEY0213F52, other IC) |
| 2.66" | BWRY | 152 x 296 | `06 20` | `F00620` | 136 | Q | 1 x 11,248 B (45 blocks) | GDEY0266F51 | JD79661 |  |
| 2.66" hi-res | BWRY | 184 x 360 | `06 20` | `F00620` | 122 | Q | 1 x 16,560 B (67 blocks) | GDEY0266F51H / F52H | JD79667 |  |
| 2.7" | BWRY | 176 x 264 | `06 20` | `F00620` | 137 | Q | 1 x 11,616 B (47 blocks) | none found | unknown |  |
| 2.9" | BWRY | 128 x 296 | `01 20` | `F00120` | 136 | Q | 1 x 9,472 B (38 blocks) | GDEY029F52 | JD79661 | **yes** |
| 2.9" hi-res | BWRY | 168 x 384 | `01 20` | `F00120` | 122 | Q | 1 x 16,128 B (65 blocks) | GDEY029F51H | JD79667 | **yes** |
| 3.7" | BWRY | 240 x 416 | `51 20` | `F05120` | 165 | Q | 1 x 24,960 B (100 blocks) | GDEM037F51 | IST7163 | **yes** |
| 4.2" | BWRY | 400 x 300 | `06 20` | `F00620` | 100 | Q | 1 x 30,000 B (120 blocks) | GDEY0420F51 or GDEM042F86 | HX8717 or SSD2683 |  |

## Your panels

From `epd.db`, 2026-12-11. **Owned** above means the likely panel for that row is in the inventory: 11 of the 29 rows.
A match says the app has a script for that panel, not that a particular NFC board will drive it. `gd_send.py` has drawn 1.54" BWR, 2.13" BW and BWRY, 2.66" BW and BWR (2026-12-11). **Position on the reader matters:** a misplaced board blinks, drops blocks or is not found.

| Type | Owned, with an app script |
|---|---|
| BW | 2.13", 2.66", 3.7", 4.2" |
| BWR | 1.54", 2.66" |
| BWRY | 1.54", 2.13", 2.9", 2.9" hi-res, 3.7" |

Owned panels up to 4.3" with no matching row:

| Panel | Why |
|---|---|
| GDEW0102I4FC (1.02", BW), GDEW0215T12 (2.15", BW), GDEM035F86 (3.5", BWRY), SE0352N14TNGA0 (3.52", BWR), GDEM0397F81 (3.97", BWRY), GDEQ0426T82 (4.26", BW) | the app has no such size |
| GDEY0266T90H (2.66", BW, 360 x 184) | the app's only 184 x 360 script is BWRY |
| GDEM0154F61H (BWRY, SSD2681), GDEY0213F52 (BWRY, JD79676A) | size is in the app, but its script is assumed to be for the other chip; untested |
| Pervasive E2154QS0F1 (BWRY), E2266KS0C1 (BW), E2290KS0F1 (BW), E2417QS0A3 (BWRY) | different maker and controllers; the app's scripts are not expected to work |

Notes on the tables:

- **Pixels** are what the `A0` entry says (width halved for four-colour, where it counts bits). The app's 2.13" image is 128 wide, of which 122 are visible on a 122 x 250 panel.
- `F0 DA` is followed by the two bytes shown, after `F0 DA 00 00 03`.
- **App quirks:** 1.53" 3-colour sends chan `20` (the others send `30`). 4.2" black/white sends chan `30` and the same `A0` entry and `F0 DA` as 3-colour.
- For four-colour 2.7", the `A0` entry says 176 x 264 but the script's resolution command says 176 x 296.

## Parameters by colour

| | BW | BWR | BWRY |
|---|---|---|---|
| Bits per pixel | 1 | 1 per plane | 2 |
| Planes (`F0 D2` P1) | 0 (two for 3.7" and 4.2", below) | 0 = black/white, 1 = red (inverted) | 0 |
| Refresh | `F0 D4 05 80 00` (4.2": `85`) | `F0 D4 05 80 00` (4.2": `85`) | `F0 D4 85 80 00` |
| App waits with field on | 2 s | 16 s | 12 s up to 2.9" (128 x 296); 20 s for 2.9" hi-res, 3.7", 4.2" |

Common to all: `F0 DB 02 00 00`, then the set-up, then `F0 DA`, then `F0 D2 <plane> <block> FA` + 250 bytes, then the refresh. No PIN or authentication.

Two-plane black/white:

- **3.7":** plane 0 is all `FF`, the picture goes to plane 1 (old/new data of a UC-type controller).
- **4.2":** plane 0 is the picture, plane 1 is the red buffer inverted (empty for a black/white picture, as far as the code shows).

## Script families

| Script | Opcodes (in send order) | Looks like | Used by |
|---|---|---|---|
| S | `12 01 11 44 45 3C [21] 18 4E 4F 24 [26] 22 20 10` | SSD168x | every 2- and 3-colour size except 3.7" |
| U | `00 04 10 12 02 07` | UC8xxx | 3.7" 2- and 3-colour |
| Q | `4D 00 01 03 06 50 60 61 ... 04 10 12 02 07` and variants | JD796xx and other quad chips | all four-colour |

`21` appears only for 0.97", 2.13", 2.66" and 2.9". `26` marks the red RAM write (3-colour, and 4.2").

## Values that change per panel

### Script S (2- and 3-colour)

| Size | `01` driver output | `44` RAM X | `45` RAM Y | `3C` border |
|---|---|---|---|---|
| 0.97" | `270101` | `000A` | `27010000` | `05` |
| 1.53" | `970001` | `0012` | `97000000` | `05` |
| 1.54" | `C70001` | `0018` | `C7000000` | `05` |
| 2.13" | `270101` | `000F` | `27010000` | `05` |
| 2.66" | `270101` | `0012` | `27010000` | `05` |
| 2.7" | `270101` | `0015` | `27010000` | `05` |
| 2.9" | `270101` | `000F` | `27010000` | `05` |
| 4.2" | `2B0101` | `0031` | `2B010000` | `01` |

### Script U (3.7")

| Colour | `00` panel setting |
|---|---|
| 2-colour | `1F` |
| 3-colour | `0F` |

### Script Q (four-colour)

| Size | `00` | `01` | `06` booster | `61` resolution | `E6` (fast) |
|---|---|---|---|---|---|
| 0.97" | `0F29` | `0700` | `05003F0A25121A` | `005800B8` | `5D` |
| 1.53" | `0F29` | - | `0D123020192A22` | `00980098` | - |
| 1.54" | - | - | - | - | `5C` |
| 2.13" | - | - | `0F0A2F25221D25` | - | `5A` |
| 2.66" | `0F29` | `0700` | `05003F0A25121A` | `00980128` | `68` |
| 2.66" hi-res | `0F29` | `0700` | `05003F0A25121A` | `00B80168` | - |
| 2.7" | `0F29` | `0700` | `05003F0A25121A` | `00B00128` | `5C` |
| 2.9" | `0F29` | `0700` | `05003F0A25121A` | `00800128` | `5A` |
| 2.9" hi-res | `0F29` | `0700` | `05003F0A25121A` | `00A80180` | - |
| 3.7" | `0F29` | `070022780A22` | `C0C0C0` | `00F001A0` | - |
| 4.2" | `2F69` | `07F0` | `0F8B9C96` | `0190012C` | - |

## Test log, 2026-12-11

Board NFC-D3-0213, PN532 on the FT232H (I2C, 100 kHz), pictures built by `gd_send.py`, no app.

| Panel (likely model) | Ribbon print | Result | Idle after |
|---|---|---|---|
| 1.54" BWR (GDEM0154Z90) | FPC-8101 | drawn | 20 s |
| 2.13" BW (GDEM0213B74) | FPC-7528B | drawn | 5 s |
| 2.13" BWRY (GDEY0213F51) | FPC-A002 | drawn | 15 s |
| 2.66" BW (GDEY0266T90) | FPC-7510 | drawn | 8 s |
| 2.66" BWR (GDEY0266Z90) | FPC-7510 | drawn | 27 s |
| 1.54" BWRY (GDEM0154F51H) | FPC-8101 | **not drawn** | 6 to 26 s |

Drawn means seen on the panel. Models are identified by size, type and ribbon print, so treat them as likely. GDEM0154F61H and GDEY0213F52 were not tried.

**1.54" BWRY.** It draws from the iPhone app. Through the PN532 the board accepted every command and the panel did not change:
- with the Android script and with the second script (`--alt`), which is what the iOS app sends for this panel (captured, byte for byte);
- with a replay of the iPhone's own transfer (a different picture);
- with the iPhone's NDEF file reads added before the set-up.

2026-12-12, the PN532 wired for SPI: the same result. All 40 image blocks answered `90 00`, the reply to `F0 D4` came back
damaged (CRC error), the board went idle and the panel did not change, also with the board moved. The iPhone app then
drew on the same board and panel.

Tried again the same day from a spot where `gd_meter.py` had held 100% (`gd_send.py --wait-full`, SPI): all 40 blocks
answered `90 00`, `F0 D4` got no answer (status `0x0B`), the board stayed silent for 60 s and the panel did not change.

The cause is not known. Less field power than the phone's is a guess, not measured. `F0 DE` answered idle almost at once, so it is no guide on this panel.

**Failures seen along the way**
- **Wrong script for the panel:** the 2.13" BWR (SSD-style) script sent to the 2.13" BWRY panel was accepted, but the refresh answered `68 C6` (twice). What the code means is not documented.
- **Placement:** links dropped at an image block, at the first `SELECT` or at the refresh, and the board was sometimes not found, with its light blinking. Moving the board and retrying worked. Several panels needed more than one attempt.
- **`idle` is not proof of a redraw:** look at the panel.

**Android and iOS differ.** The tables above are the Android app's scripts. For 1.54" BWRY the iOS app sends the app's second, unused string; `gd_send.py` uses that one. 0.97" and 2.7" BWRY also have a different second string, not captured.

## Compared with what Good Display lists for the board

The [NFC-D3-0213 page](https://www.good-display.com/product/563.html), read 2026-12-12, contradicts itself.
Its title and description say 2.13" only, monochrome and four-colour. One spec line says 2.13" and 2.66",
monochrome, three-colour and four-colour. It names GDEY0213B74 and GDEY0213F52 as compatible panels.

| Drawn here (see the test log) | Title and description | Spec line |
|---|---|---|
| 2.13" BW | listed | listed |
| 2.13" BWRY | listed | listed |
| 2.66" BW | not listed | listed |
| 2.66" BWR | not listed | listed |
| 1.54" BWR | not listed | not listed |

## A newer build of the app

The APK linked from the board pages, downloaded 2026-12-11 (6,212,014 bytes, server date 2026-11-16), compared with the one these tables come from (6,182,051 bytes):
- **28 of the 29 scripts are identical**, 1.54" BWRY included.
- **3.7" BWRY has a new script** (97 bytes instead of 165; booster `0705221F162A1C`, `00` = `2F29`, and a fast-mode step `E6 5C`). Neither version has been tried here.
- The refresh answer is now checked: `90 00` or `00 90 00` count as success (the app shows "(CA)" for the second), anything else is "Update error". The wait times are the same, now shown as a countdown.

## Gaps

- No Good Display panel found for 0.97" (any colour) or four-colour 2.7".
- The full script bytes are not copied here; they are vendor code. The other sizes have never been sent to real hardware (see the test log).
- Which of the sizes a given NFC board (D1-0154, D3-0213, D3-029) accepts is not decided by the app.
