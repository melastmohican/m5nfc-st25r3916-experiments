"""Draw a picture on a Good Display NFC e-paper board without the phone app.

Run from the repo root. Once, to get the panel scripts (see gd_scripts.py):

    python3 good_display/gd_scripts.py path/to/NFC-D3-Pro.apk

Then:

    uv run --project python --with pillow python good_display/gd_send.py logo.jpeg --preview card.png --dry-run
    uv run --project python --with pillow python good_display/gd_send.py logo.jpeg --aim          # send, PN532

--layout card (default) draws a demo card like Good Display's, with the picture as its logo;
--layout full fills the panel with the picture. Only 2.13" BW has drawn on a real board; see
good-display-nfc-panels.md. The reader and busy polling are those of gd_replay.py.
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

import gd_replay

PANELS = Path(__file__).with_name("gd_panels.json")
TYPES = {"bw": 2, "bwr": 3, "bwry": 4}
SIZES = {"0.97": 97, "1.53": 153, "1.54": 154, "2.13": 213, "2.66": 266, "2.66h": 267,
         "2.7": 270, "2.9": 290, "2.9h": 291, "3.7": 370, "4.2": 420}
# in the app's pixel code order for four colours: black, white, yellow, red
COLOURS = [(0, 0, 0), (255, 255, 255), (255, 255, 0), (255, 0, 0)]
PALETTES = {"bw": [0, 1], "bwr": [0, 1, 3], "bwry": [0, 1, 2, 3]}
BLACK, WHITE, YELLOW, RED = range(4)
SELECT_NDEF = bytes.fromhex("00A4040007D276000085010100")


def crop_background(im):
    """Trim the plain border around a logo, judged by the top-left pixel."""
    diff = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((0, 0))))
    box = diff.convert("L").point(lambda v: 255 if v > 30 else 0).getbbox()
    return im.crop(box) if box else im


def sharpen(im):
    """Keep thin outlines visible after scaling down."""
    return im.filter(ImageFilter.UnsharpMask(radius=1, percent=150, threshold=0))


def quantize(im, kind, dither):
    """RGB to the panel's colours, as a "P" image whose pixel values index COLOURS."""
    used = PALETTES[kind]
    pal = Image.new("P", (1, 1))
    # unused slots repeat black, which the remap below folds back
    pal.putpalette([v for i in range(256) for v in COLOURS[used[i] if i < len(used) else 0]])
    q = im.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE)
    out = q.point([used[i] if i < len(used) else used[0] for i in range(256)])
    out.putpalette([v for c in COLOURS for v in c])
    return out


def font(size):
    for name in ("/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def fitted(draw, text, width, size):
    f = font(size)
    while size > 6 and draw.textlength(text, font=f) > width:
        size -= 1
        f = font(size)
    return f


def card(picture, size, inches, kind, dither):
    """The demo card: text and a name bar, with the picture where Good Display has its bird."""
    w, h = size
    canvas = quantize(Image.new("RGB", size, "white"), kind, False)
    wide = w >= h * 1.5
    side = h if wide else min(w, h * 3 // 5)
    logo = quantize(sharpen(ImageOps.contain(picture, (side, side), Image.Resampling.LANCZOS)), kind, dither)
    canvas.paste(logo, (w - logo.width, (h - logo.height) // 2) if wide else ((w - logo.width) // 2, 0))

    draw = ImageDraw.Draw(canvas)
    draw.fontmode = "1"  # no anti-aliasing: the panel has no greys
    left, width = 2, (w - logo.width - 4 if wide else w - 4)
    top, height = (0, h) if wide else (logo.height, h - logo.height)
    lines = [f'{inches.rstrip("h")} INCH', "E-PAPER DISPLAY", "Resolution:", f"{w}X{h}", "GOOD DISPLAY"]
    step = height // len(lines)
    accent = {"bw": BLACK, "bwr": RED, "bwry": RED}[kind]
    for i, text in enumerate(lines):
        f = fitted(draw, text, width - 4, max(7, step * 4 // 5))
        y = top + i * step + step // 2
        if i == len(lines) - 1:
            draw.rectangle([left, y - step // 2, left + draw.textlength(text, font=f) + 4, y + step // 2 - 1], fill=accent)
            draw.text((left + 2, y), text, font=f, fill=WHITE, anchor="lm")
        else:
            draw.text((left, y), text, font=f, fill=BLACK, anchor="lm")
    return canvas


def render(path, panel, size_name, kind, layout, dither, crop=None, gamma=1.0):
    """The picture as the app's buffer would hold it: (upright preview, RAM-oriented image)."""
    w, h = panel["w"], panel["h"]
    visible = 122 if size_name == "2.13" else w  # 2.13" four-colour is 128 wide in RAM
    portrait = visible < h
    upright_size = (h, visible) if portrait else (visible, h)
    with Image.open(path) as im:
        picture = ImageOps.exif_transpose(im).convert("RGB")
    picture = picture.crop(crop) if crop else crop_background(picture)
    if gamma != 1.0:  # below 1 lightens the midtones
        picture = picture.point([round(255 * (i / 255) ** gamma) for i in range(256)] * 3)
    if layout == "card":
        upright = card(picture, upright_size, size_name, kind, dither)
    else:
        upright = quantize(sharpen(ImageOps.pad(picture, upright_size, Image.Resampling.LANCZOS, color="white")), kind, dither)
    ram = Image.new("P", (w, h), WHITE)
    # top of the card goes to the left edge of a portrait panel, as in the app's capture
    ram.paste(upright.transpose(Image.Transpose.ROTATE_90) if portrait else upright, (0, 0))
    return upright, ram


def pack(pixels, width, bits, pad):
    """Rows of pixel codes to bytes, MSB first; each row is padded to whole bytes."""
    per = 8 // bits
    out = bytearray()
    for y in range(0, len(pixels), width):
        row = pixels[y:y + width]
        row += [pad] * (-len(row) % per)
        for i in range(0, len(row), per):
            byte = 0
            for code in row[i:i + per]:
                byte = byte << bits | code
            out.append(byte)
    return bytes(out)


def planes(ram, kind, key):
    """[(data, pad byte)] per F0 D2 image index, the way the app builds them."""
    px, w = list(ram.tobytes()), ram.width
    if kind == "bwry":
        return [(pack(px, w, 2, WHITE), 0x55)]
    bw = (pack([0 if p == BLACK else 1 for p in px], w, 1, 1), 0xFF)
    red = (pack([1 if p == RED else 0 for p in px], w, 1, 0), 0x00)
    if kind == "bw" and key == 370:  # 3.7": old data all white, the picture is the new data
        return [(b"\xFF" * len(bw[0]), 0xFF), bw]
    if kind == "bwr" or key == 420:
        return [bw, red]
    return [bw]


def build_session(panel, image_planes, kind, key):
    cmds = [SELECT_NDEF, bytes.fromhex("F0DB020000"), bytes.fromhex(panel["setup"]), bytes.fromhex(panel["da"])]
    for index, (data, pad) in enumerate(image_planes):
        for block, start in enumerate(range(0, len(data), 250)):
            chunk = data[start:start + 250].ljust(250, bytes([pad]))
            cmds.append(bytes([0xF0, 0xD2, index, block, 250]) + chunk)
    p1 = 0x85 if kind == "bwry" or key == 420 else 0x05
    cmds.append(bytes([0xF0, 0xD4, p1, 0x80, 0x00]))
    return cmds


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image")
    ap.add_argument("--panel", default="2.13", choices=SIZES, help="size; h = the higher resolution variant")
    ap.add_argument("--type", default="bw", choices=TYPES)
    ap.add_argument("--layout", default="card", choices=["card", "full"])
    ap.add_argument("--no-dither", action="store_true", help="nearest colour only")
    ap.add_argument("--crop", type=lambda v: tuple(int(n) for n in v.split(",")), help="LEFT,TOP,RIGHT,BOTTOM of the source")
    ap.add_argument("--gamma", type=float, default=1.0, help="below 1 lightens, e.g. 0.6 for a dark picture")
    ap.add_argument("--alt", action="store_true", help="the app's second set-up script, where it has one")
    ap.add_argument("--preview", help="save the upright picture as a PNG")
    ap.add_argument("--dry-run", action="store_true", help="build everything, send nothing")
    ap.add_argument("--ft232h", action="store_true", help="the M5 unit (has not worked as a sender)")
    ap.add_argument("--pcsc", metavar="NAME", help="a PC/SC reader instead of the PN532")
    ap.add_argument("--spi", action="store_true", help="the PN532 is wired to the FT232H for SPI, not I2C")
    ap.add_argument("--wait-full", action="store_true",
                    help="PN532: show the link score and send once it has stayed at 100%% for 3 s")
    ap.add_argument("--aim", action="store_true", help="hold the field on until Enter, to position the board")
    ap.add_argument("--hold", type=float, help="longest wait after the refresh, seconds")
    ap.add_argument("--log", default="gd_send", help="log file name, without .replay.log")
    args = ap.parse_args()

    if not PANELS.exists():
        sys.exit(f"no {PANELS.name}: run gd_scripts.py on the app first")
    key = SIZES[args.panel]
    panel = json.loads(PANELS.read_text()).get(f"{TYPES[args.type]}-{key}")
    if panel is None:
        sys.exit(f'the app has no {args.panel}" {args.type.upper()} panel')

    # 1.54" BWRY: the iOS app sends the second script (captured 2026-12-11), not the one Android sends
    if args.alt or (args.type, key) == ("bwry", 154):
        if "alt" not in panel:
            sys.exit("no second script for this panel")
        panel["setup"] = panel["alt"]

    upright, ram = render(args.image, panel, args.panel, args.type, args.layout, not args.no_dither,
                          args.crop, args.gamma)
    if args.preview:
        upright.save(args.preview)
    session = build_session(panel, planes(ram, args.type, key), args.type, key)
    blocks = sum(c[:2] == b"\xF0\xD2" for c in session)
    print(f'{args.panel}" {args.type.upper()} {ram.width}x{ram.height}: {len(session)} APDUs, {blocks} image blocks')
    if args.dry_run:
        return 0

    pn532 = not (args.ft232h or args.pcsc)
    gate = None
    if args.wait_full:
        if not pn532:
            sys.exit("--wait-full needs the PN532")
        import gd_meter

        def gate(pn):
            print("move the board until the score holds at 100%; sending starts by itself", flush=True)
            gd_meter.watch(pn, panel, key, args.type, hold=3)

    if pn532:
        conn = gd_replay.Pn532Card(aim=args.aim, spi=args.spi, gate=gate)
    else:
        conn = gd_replay.Ft232hCard() if args.ft232h else gd_replay.pcsc_card(args.pcsc)
    # keep the field on at least this long, whatever F0 DE says (the Android app waits 2, 16, 12-20 s)
    run = argparse.Namespace(capture=args.log, pn532=pn532, ft232h=args.ft232h,
                             min_wait={"bw": 3, "bwr": 16, "bwry": 20}[args.type],
                             hold=args.hold or (30 if args.type == "bw" else 60))
    conn.connect()
    try:
        return gd_replay.replay(conn, session, run)
    finally:
        if pn532 or args.ft232h:
            conn.close()


if __name__ == "__main__":
    sys.exit(main())
