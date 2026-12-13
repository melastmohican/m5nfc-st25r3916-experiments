#!/usr/bin/env python3
"""Find the best spot for a board on the PN532: send one image block over and over and show how many get through.

    uv run --project python --with pillow python good_display/gd_meter.py [--spi] [--seconds 120]

It never sends the refresh command, so the panel does not change. Needs gd_panels.json (see gd_scripts.py).
Slide the board in small steps and wait for the last 20 attempts to settle. Ctrl-C stops it.
A line stays on screen each time 100% is reached or lost, and every attempt goes to gd_meter.replay.log.
A good score means the link is good while the panel is idle; the refresh draws more power and can still fail.
"""
import argparse
import json
import sys
import time
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "python"))

import gd_send  # noqa: E402
from nfc.pn532 import Pn532Error, open_pn532  # noqa: E402

WINDOW = 20


def line(results, state):
    ok = sum(results)
    percent = 100 * ok // len(results) if results else 0
    bar = "#" * (percent // 5)
    return f"\r{percent:3d}% [{bar:<20}] {ok:2d}/{len(results):2d}  {state:<28}"


def connect(pn, preamble):
    """Restart the field, find the board and send the set-up commands."""
    pn.field(False)
    time.sleep(0.05)
    pn.field(True)
    time.sleep(0.3)  # the board runs off the field and needs time to start
    if not pn.list_target():
        return "no board found"
    for apdu in preamble:
        if not pn.exchange(apdu, timeout=1.0).endswith(b"\x90\x00"):
            return "set-up refused"
    return None


def watch(pn, panel, key, kind, log=None, seconds=None, hold=None):
    """Show the live score. Returns True once it has stayed at 100% for `hold` seconds.

    Without `hold` it runs for `seconds`, or until Ctrl-C.
    """
    blank = [(b"\xFF" * 250, 0xFF)]
    session = gd_send.build_session(panel, blank, kind, key)
    preamble, block = session[:-2], session[-2]  # session[-1] is the refresh: never sent
    pn.command([0x32, 0x02, 0x00, 0x0B, 0x0C])  # give up on a card answer after 0.2 s, not 3.3 s
    results = deque(maxlen=WINDOW)
    connected = False
    start = time.monotonic()
    full_since, holds = None, []
    try:
        while seconds is None or time.monotonic() - start < seconds:
            try:
                state = None if connected else connect(pn, preamble)
                if state is None:
                    connected = True
                    ok = pn.exchange(block, timeout=1.0).endswith(b"\x90\x00")
                    state = "ok" if ok else "block refused"
                else:
                    ok = False
            except Pn532Error as exc:
                ok, state = False, str(exc).replace("card exchange failed, ", "")
            connected = ok
            results.append(ok)
            now = time.monotonic() - start
            full = len(results) == WINDOW and all(results)
            if log:
                log.write(f"{now:7.1f}s {100 * sum(results) // len(results):3d}%  {state}\n")
                log.flush()
            if full and full_since is None:
                full_since = now
                print(f"\r{now:6.1f}s  reached 100%" + " " * 40)
            elif not full and full_since is not None:
                holds.append(now - full_since)
                print(f"\r{now:6.1f}s  lost 100% after {now - full_since:.1f}s" + " " * 30)
                full_since = None
            print(line(results, state), end="", flush=True)
            if hold is not None and full_since is not None and now - full_since >= hold:
                print()
                return True
        return False
    finally:
        if hold is None:
            if full_since is not None:
                holds.append(time.monotonic() - start - full_since)
            print(f"\n100% reached {len(holds)} time(s), longest {max(holds, default=0):.1f}s.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--spi", action="store_true", help="the PN532 is wired for SPI, not I2C")
    ap.add_argument("--seconds", type=float, help="stop after this long (default: until Ctrl-C)")
    ap.add_argument("--log", default="gd_meter", help="log file name, without .replay.log")
    args = ap.parse_args()

    if not gd_send.PANELS.exists():
        sys.exit(f"no {gd_send.PANELS.name}: run gd_scripts.py on the app first")
    key = gd_send.SIZES["2.13"]
    panel = json.loads(gd_send.PANELS.read_text())[f"{gd_send.TYPES['bw']}-{key}"]

    pn = open_pn532(args.spi)
    try:
        pn.setup()
        with open(args.log + ".replay.log", "w") as log:
            print(f"every attempt goes to {log.name}")
            watch(pn, panel, key, "bw", log, args.seconds)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            pn.abort()  # Ctrl-C can land in the middle of a command
            pn.field(False)
        finally:
            pn.close()


if __name__ == "__main__":
    main()
