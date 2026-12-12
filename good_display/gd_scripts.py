"""Extract the panel set-up scripts from your copy of Good Display's Android app, for gd_send.py.

Run from the repo root:

    python3 good_display/gd_scripts.py path/to/NFC-D3-Pro.apk      # needs jadx on the PATH
    python3 good_display/gd_scripts.py path/to/data.java             # already decompiled

The app is only decompiled and read as text, never run. The result, gd_panels.json next to this
file, is vendor code and is git-ignored: each user makes their own.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

OUT = Path(__file__).with_name("gd_panels.json")


def parse(src):
    """{"<colours>-<app size key>": {w, h, setup, da[, alt]}} from data.setEpdInit."""
    body = src[src.index("setEpdInit(int"):]
    consts = dict(re.findall(r'public static String (\w+) = "(\w*)";', src))
    panels = {}
    for colours, switch in re.findall(r"if \(epdColor == (\d)\) \{(.*?)\n        \}", body, re.S):
        for case, block in re.findall(r"case ([^:]+):(.*?)break;", switch, re.S):
            key = 420 if "EASING" in case else int(case)  # jadx renames the constant 420
            env, init = dict(consts), {}
            for name, expr in re.findall(r"^\s*(\w+(?:\[\d\])?) = (.*?);$", block, re.M):
                value = "".join(t.strip()[1:-1] if t.strip().startswith('"') else env[t.strip()]
                                for t in expr.split(" + "))
                (init if name.startswith("epd_init") else env)[name] = value
            setup = bytes.fromhex(init["epd_init[0]"])
            if setup[:4] != b"\xF0\xDB\x00\x00" or setup[4] != len(setup) - 5 or setup[5] != 0xA0:
                raise ValueError(f"unexpected set-up for {colours}-{key}")
            width = int.from_bytes(setup[9:11], "big")
            panels[f"{colours}-{key}"] = {
                "w": width // 2 if colours == "4" else width,  # four colours count bits
                "h": int.from_bytes(setup[11:13], "big"),
                "setup": setup.hex(),
                "da": init["epd_init[1]"].lower(),
            }
            alt = init.get("epd_init[2]")  # a second script the Android app holds but never sends
            if alt:
                panels[f"{colours}-{key}"]["alt"] = alt.lower()
    return panels


def main() -> int:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    source = Path(sys.argv[1]).expanduser()
    with tempfile.TemporaryDirectory() as tmp:
        if source.suffix == ".apk":
            # jadx reports errors for some unrelated classes and exits non-zero
            subprocess.run(["jadx", "--no-res", "-d", tmp, str(source)], stdout=subprocess.DEVNULL, check=False)
            source = next(Path(tmp).rglob("com/example/myapplication*/data.java"), None)  # renamed in newer builds
            if source is None:
                sys.exit("data.java not found: is this the NFC-D3-Pro app?")
        panels = parse(source.read_text())
    OUT.write_text(json.dumps(panels, indent=1) + "\n")
    print(f"{len(panels)} panel scripts -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
