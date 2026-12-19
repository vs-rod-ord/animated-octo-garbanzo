#!/usr/bin/env python3
"""Build every examples/claude/*.yaml (gray) and examples/claude/cream/*.yaml
into examples/claude/built/<name>.olf and <name>_cream.olf.

Also checks the toolbar safe area: no element may extend below y=880.
Usage (from olf-dsl/):  python tools/build_claude_examples.py [name ...]
"""
import glob, json, os, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EX = os.path.join(ROOT, "examples", "claude")
OUT = os.path.join(EX, "built")
SAFE = 880


FULL = ("claude_half_plate", "claude_split_ledger", "claude_cover_caption",
        "claude_cover_coda", "claude_video_backdrop")   # plates/panels/scrims may run to y=1080; text may not


def overflow(olf, text_only=False):
    bad = []
    with zipfile.ZipFile(olf) as z:
        c = json.loads(z.read("content.json"))
    for n, pg in enumerate(c["olf"]["pageset"], 1):
        for el in pg["page"].get("elements", []):
            (kind, b), = el.items()
            if text_only and kind != "textarea":
                continue
            if isinstance(b, dict) and "y" in b and "height" in b:
                if b["y"] + b["height"] > SAFE + 1:
                    bad.append((n, kind, round(b["y"] + b["height"])))
    return bad


def main(names):
    os.makedirs(OUT, exist_ok=True)
    files = sorted(glob.glob(os.path.join(EX, "*.yaml"))) + \
        sorted(glob.glob(os.path.join(EX, "cream", "*.yaml")))
    if names:
        files = [f for f in files if os.path.basename(f)[:-5] in names]
    failed = 0
    for f in files:
        name = os.path.basename(f)[:-5]
        if os.path.basename(os.path.dirname(f)) == "cream":
            name += "_cream"
        tmp = os.path.join(tempfile.mkdtemp(), name + ".olf")   # zip in tmp
        r = subprocess.run([sys.executable, "-m", "olf_dsl", "build", f, "-o",
                            tmp, "--thumbnails"], cwd=ROOT,
                           capture_output=True, text=True)
        msg = (r.stdout + r.stderr).strip().splitlines()
        if r.returncode or not os.path.exists(tmp):
            failed += 1
            print(f"FAIL {name}: {' | '.join(msg[-3:])}")
            continue
        with open(tmp, "rb") as s, open(os.path.join(OUT, name + ".olf"), "wb") as d:
            d.write(s.read())
        warn = [m for m in msg if m.lower().startswith("warn")]
        bad = overflow(tmp, text_only=name.startswith(FULL))
        flag = "OK  " if not warn and not bad else "WARN"
        failed += bool(bad)
        print(f"{flag} {name}" + (f"  warnings={len(warn)}" if warn else "")
              + (f"  BELOW-SAFE-AREA={bad}" if bad else ""))
        for w in warn:
            print("     ", w)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
