# SPDX-License-Identifier: GPL-2.0-or-later
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat


def img(tag, region=(0, 120, 3120, 1840)):
    return Image.open(Path(".") / (tag + ".png")).convert("RGB").crop(region)


def diff(a, b):
    delta = ImageChops.difference(a, b)
    stat = ImageStat.Stat(delta)
    return {
        "mean": round(sum(stat.mean) / 3, 6),
        "max": max(r[1] for r in stat.extrema),
        "rect": delta.getbbox(),
    }


task = sys.argv[1] if len(sys.argv) > 1 else "visual"
cases = {
    "media": ["wall", "movie1", "movie2"],
    "multi": ["left", "right", "scaled", "split", "desktop", "overview"],
    "swap": ["swap", "login"],
    "visual": [
        "single",
        "front",
        "under",
        "pattern",
        "return",
        "move",
        "resize",
        "hide",
        "restore",
        "close",
    ],
}
rows = {}
for t in cases[task]:
    with Image.open(t + "-reuse.png") as image:
        region = (0, 120, image.width, 1840)
    r = diff(img(t + "-reuse", region), img(t + "-fresh", region))
    print(t, r)
    rows[t] = r
for first, second in {
    "visual": [("pattern-reuse", "return-reuse")],
    "media": [("before", "wall-reuse"), ("movie1-reuse", "movie2-reuse")],
}.get(task, []):
    roi = (800, 610, 2070, 1450)
    r = diff(img(first, roi), img(second, roi))
    print("inside front", r)
    assert r["mean"] > 5
Path(task + ".json").write_text(json.dumps(rows))
assert all(r["max"] == 0 for r in rows.values()), (
    "Cached image differs from the fresh reference"
)
