# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path

# These scripts move windows or change the wallpaper only inside run.sh.
if (
    Path.cwd() != Path(os.environ["BASE"])
    or Path.home() != Path.cwd() / "home"
    or os.environ.get("WAYLAND_DISPLAY") != "bench"
):
    raise RuntimeError("Run inside the virtual test session")
from workload import *

new(1)
place()


def trial(act):
    subprocess.run(["bash", "trial.sh", act], check=True)
    QTest.qWait(400)
    run("front", 30)
    QTest.qWait(320)


trial("status")
shot("swap-fresh")
for i in range(3):
    trial("on")
    if i == 1:
        trial("on")  # Reconfigure to dump hit counters for the loaded plugin.
        shot("swap-reuse")
    trial("off")
trial("login")
shot("login-reuse")
trial("off")
shot("login-fresh")
