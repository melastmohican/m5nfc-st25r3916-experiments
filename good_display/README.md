# Good Display NFC e-paper boards

Write pictures to Good Display's passive NFC e-paper boards without the phone app. Run every command here from the repo root.

<img src="../images/good-display-panels.jpg" width="800" alt="Five e-paper panels, 1.54, 2.13 and 2.66 inch, each showing the same archer picture">

| File | What it is |
|---|---|
| `gd_send.py` | send your own picture |
| `gd_meter.py` | find a good spot for the board on the PN532 |
| `gd_scripts.py` | get the panel scripts from the Android app |
| `gd_replay.py` | send a captured app transfer |
| `gd_image.py` | rebuild the picture from a capture |
| `samples/` | two transfers captured from the iOS app: 2.13" BW and 1.54" BWRY, and `melastmohican.jpg`, a test picture |
| [`good-display-nfc-eink-protocol.md`](good-display-nfc-eink-protocol.md) | the protocol |
| [`good-display-nfc-panels.md`](good-display-nfc-panels.md) | every panel the app supports |

The PN532 driver is in [`../python/nfc/pn532.py`](../python/nfc/pn532.py), the capture tools are [`../python/tools/listen_probe.py`](../python/tools/listen_probe.py) and [`../arduino/tools/emulate.py`](../arduino/tools/emulate.py).

## Hardware

| Part | Used for |
|---|---|
| [Good Display NFC-D3-0213](https://www.good-display.com/product/563.html) board and e-paper panels | the thing being written to |
| [Adafruit FT232H breakout](https://shop.adafruit.com/products/2266) | I2C master between the computer and either reader |
| [PN532 module](https://www.amazon.com/dp/B0GTNRDXYB/), a clone of the Elechouse V3 ([Elechouse manual](https://www.elechouse.com/elechouse/images/product/PN532_module_V3/PN532_%20Manual_V3.pdf)), the red board in the photos | writing to the board |
| [M5Stack NFC Universal Unit (ST25R3916)](https://shop.m5stack.com/products/nfc-universal-unit-st25r3916) | capturing what the app sends (not needed for `gd_send.py`) |

The rest of this repo is about the M5 unit. This folder also needs a PN532 because, in our tests, the M5
unit captured the app's transfer but could not write to the board, and the PN532 wrote to it but could not
capture. The cause is not known ([details](good-display-nfc-eink-protocol.md#replaying-to-a-real-board)).

## Replay an app transfer

Capture what the NFC-D3-Pro app sends, then send it to the board without the app. It needs two readers on the FT232H, one at a time:

1. **Capture, with the M5 unit.** Run this, hold the phone to the unit, send the image from the app, and press Ctrl-C once when the app shows success. Use a new file name each time.

   ```
   mkdir -p good_display/captures
   uv run --project python python python/tools/listen_probe.py 600 sniff | tee -i good_display/captures/NAME.txt
   uv run --project python --with pillow python good_display/gd_image.py good_display/captures/NAME.txt good_display/captures/NAME.png   # check the picture
   ```

2. **Send, with a PN532** in I2C mode (address `0x24`) wired to the FT232H in place of the M5 unit. Lay the board on the antenna:

   ```
   uv run --project python python good_display/gd_replay.py good_display/captures/NAME.txt --pn532 --aim
   ```

   `--aim` holds the field on until you press Enter, so you can move the board until its LED is solid. Without it the script waits for the board and sends at once. Look at the panel afterwards: a marginal position can leave parts displaced although every command succeeded.

Replay is tested with one board and panel (NFC-D3-0213, 2.13" two-colour).. Results and limits: [`good-display-nfc-eink-protocol.md`](good-display-nfc-eink-protocol.md#replaying-to-a-real-board). Your captures go in `good_display/captures/`, which is git-ignored, as are all `.replay.log` files: they contain the board's UID. To try the replay without a capture of your own, use one from `samples/`.

## PN532 over SPI

The PN532 also works over SPI: add `--spi` to `gd_send.py`, or `--pn532 --spi` to `gd_replay.py`. I2C is the
default. Tested by sending a picture to the 2.13" BW panel.

1. Set the module's switches to SPI with the power off: switch 1 to `0`, switch 2 to `1`.
2. On the FT232H, turn the `I2C Mode` switch **off** and unplug the Qwiic cable. With the switch on, D1 and D2
   are joined and every byte read from the PN532 is `00`. Turn it back on for the M5 unit over Qwiic.
3. Wire by name. MISO and MOSI cross over, because the module's header lists MISO first.

| PN532 | FT232H | Wire colour here |
|---|---|---|
| SCK | D0 | green |
| MISO | D2 | orange |
| MOSI | D1 | yellow |
| SS | D3 | white |
| VCC | 5V | red |
| GND | GND | black |

IRQ and RSTO are not connected.

<img src="../images/pn532-spi-wiring.jpg" width="600" alt="PN532 module wired to the FT232H breakout for SPI with six coloured jumper wires">

The four-wire cable at the top of the photo is left over from I2C. It is not part of the SPI wiring: unplug it.

## Send your own picture

`gd_send.py` builds the whole transfer from a picture file, so no phone or capture is needed.
It takes the panel scripts from your copy of the NFC-D3-Pro Android app: Good Display's board pages
link it at <https://www.e-paper-display.com/NFC-D3-Pro.apk>. It needs `jadx` (`brew install jadx` on a
Mac); the output, `good_display/gd_panels.json`, is git-ignored:

```
python3 good_display/gd_scripts.py path/to/NFC-D3-Pro.apk
uv run --project python --with pillow python good_display/gd_send.py picture.jpeg --preview card.png --dry-run
uv run --project python --with pillow python good_display/gd_send.py picture.jpeg --aim      # PN532 on the FT232H
```

`--panel` and `--type` pick the panel (default 2.13 `bw`). Line art usually reads best with
`--no-dither`; `--crop` and `--gamma` help with detailed or dark pictures. Built from a captured
2.13" picture, the transfer equals the captured one byte for byte. It has drawn on five panels:
1.54" BWR, 2.13" BW and BWRY, 2.66" BW and BWR.

| | | |
|:---:|:---:|:---:|
| <a href="../images/good-display-154-bwr.jpg"><img src="../images/good-display-154-bwr.jpg" width="260" alt="1.54-inch BWR panel on the NFC-D3-0213 board next to a PN532"></a><br>1.54" BWR | <a href="../images/good-display-213-bw.jpg"><img src="../images/good-display-213-bw.jpg" width="260" alt="2.13-inch BW panel on the NFC-D3-0213 board next to a PN532"></a><br>2.13" BW | <a href="../images/good-display-213-bwry.jpg"><img src="../images/good-display-213-bwry.jpg" width="260" alt="2.13-inch BWRY panel on the NFC-D3-0213 board next to a PN532"></a><br>2.13" BWRY |
| <a href="../images/good-display-266-bw.jpg"><img src="../images/good-display-266-bw.jpg" width="260" alt="2.66-inch BW panel on the NFC-D3-0213 board next to a PN532"></a><br>2.66" BW | <a href="../images/good-display-266-bwr.jpg"><img src="../images/good-display-266-bwr.jpg" width="260" alt="2.66-inch BWR panel on the NFC-D3-0213 board next to a PN532"></a><br>2.66" BWR | |

**Where the board lies on the antenna matters.** If its light blinks, blocks get no answer or no board is
found, move it and run the command again.

To find a good spot first, run the meter and slide the board in small steps. It sends one image block over and
over (never the refresh, so the panel does not change) and shows how many of the last 20 got through:

```
uv run --project python --with pillow python good_display/gd_meter.py        # add --spi for a PN532 on SPI
```

The score covers the last 20 attempts, so it climbs for a few seconds after a move. Wait for 100%.

To position and send in one go, add `--wait-full` to `gd_send.py`: it shows the same score and starts sending
once it has stayed at 100% for 3 seconds. The light on the board is not enough, it is also on below 100%.

Positions that reached 100% on the NFC-D3-0213, with an edge of the PN532's white antenna loop:

- just outside the three pads `PREVGH`, `GND` and `PREVGL`, with the edge parallel to the board;
- over the row of components below the FPC connector (`R3` to `C13`).

These were measured with the meter, which does not test the refresh. A send can still fail there.
