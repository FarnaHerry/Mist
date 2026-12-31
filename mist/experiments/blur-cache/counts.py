# SPDX-License-Identifier: GPL-2.0-or-later
import json
import os
import time
from pathlib import Path


def snapshot():
    read = {}
    for tag, pid in [("kwin", os.environ["KPID"]), ("shell", os.environ["SPID"])]:
        d = Path("/proc") / pid
        read[tag] = sum(map(int, (d / "stat").read_text().split()[13:15])) / os.sysconf(
            "SC_CLK_TCK"
        )
        g = {}
        resident = {}
        for f in (d / "fdinfo").iterdir():
            try:
                e = dict(
                    l.split(":", 1) for l in f.read_text().splitlines() if ":" in l
                )
            except FileNotFoundError:
                continue
            if "drm-cycles-rcs" in e:
                g[e["drm-client-id"].strip()] = (
                    int(e["drm-cycles-rcs"]),
                    int(e["drm-total-cycles-rcs"]),
                )
            if "drm-resident-gtt" in e:
                resident[e["drm-client-id"].strip()] = int(
                    e["drm-resident-gtt"].split()[0]
                )
        read[tag + "_mem"] = sum(resident.values()) / 1024
        assert g
        read[tag + "_gpu"] = g
    return time.monotonic(), read


def save(case, a, b, app_pct, pss, paints, meta):
    dur = b[0] - a[0]
    data = {
        "case": case,
        "style": os.environ["MODE"],
        "dur": dur,
        "app_pct": app_pct,
        "pss": pss,
        "paints": paints,
        "render_pct": 0,
    }
    for tag in ("kwin", "shell"):
        pid = os.environ[{"kwin": "KPID", "shell": "SPID"}[tag]]
        data[tag + "_pss"] = next(
            int(x.split()[1]) / 1024
            for x in Path("/proc", pid, "smaps_rollup").read_text().splitlines()
            if x.startswith("Pss:")
        )
        data[tag + "_pct"] = (b[1][tag] - a[1][tag]) * 100 / dur
        g = a[1][tag + "_gpu"]
        data["render_pct"] += sum(
            100 * (x - g[k][0]) / (y - g[k][1])
            for k, (x, y) in b[1][tag + "_gpu"].items()
            if k in g and y > g[k][1]
        )
    data.update(
        meta,
        kwin_gtt=b[1]["kwin_mem"],
        shell_gtt=b[1]["shell_mem"],
        total_pss=pss + data["shell_pss"] + data["kwin_pss"],
    )
    with open(os.environ["OUT"], "a") as f:
        print(json.dumps(data), file=f)
