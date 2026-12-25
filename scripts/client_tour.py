"""Runs the dev screenshot tour on a real client, hidden and muted, and leaves the frames in <module>/run/screenshots.

The client runs through the studio's isolated launcher (its own hidden Windows desktop) and quits by itself when the tour ends.
With the word blocks it shows every block instead of a raid, with the word strays, wardens or crows those people, with the word maps and names of maps the views of scripts/views.txt.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "neoforge-26.3"
TOOLS = Path.home() / ".claude" / "tools"
ISOLATED = str(TOOLS / "launch-isolated.ps1")
DESKTOP = "OperatorsTheaterTest"
OPTIONS = FOLDER / "run" / "options.txt"
OPTIONS.parent.mkdir(parents=True, exist_ok=True)
wanted = {"tutorialStep": "none", "onboardAccessibility": "false", "skipMultiplayerWarning": "true", "joinedFirstServer": "true"}
lines = OPTIONS.read_text().splitlines() if OPTIONS.exists() else []
lines = [l for l in lines if l.split(":")[0] not in wanted] + [f"{k}:{v}" for k, v in wanted.items()]
OPTIONS.write_text("\n".join(lines) + "\n")
LOG = Path(os.environ["LOCALAPPDATA"]) / "launch-isolated" / f"{DESKTOP}.log"
GRADLE = f'"C:\\Program Files\\Git\\usr\\bin\\bash.exe" "{(TOOLS / "gradle-slot.sh").as_posix()}" ./gradlew'


def launcher(*args):
    subprocess.run(["powershell", "-NoProfile", "-File", ISOLATED, "-Desktop", DESKTOP, "-WorkDir", str(ROOT), *args],
                   stdout=subprocess.DEVNULL, check=False)


VIEWS = FOLDER / "build" / "views.txt"
VIEWS.parent.mkdir(exist_ok=True)


def raised(line):
    """The views are written for the flat map; its hills lift the camera with the ground."""
    name, x, y, z, *turn = line.split()
    file = ROOT / f"build/{name}_rise.npz"
    if file.exists():
        for base, up in np.load(file).items():
            if float(y) > int(base):
                y = float(y) + int(up[min(max(int(float(x)), 0), up.shape[0] - 1), min(max(int(float(z)), 0), up.shape[1] - 1)])
    return " ".join(str(v) for v in (name, x, y, z, *turn))


VIEWS.write_text("\n".join(raised(l) for l in (ROOT / "scripts/views.txt").read_text().splitlines() if l and l.split()[0] in (sys.argv[2:] or [l.split()[0]])))
command = f'cd /d "{FOLDER}" && set "OT_TOUR={sys.argv[1] if len(sys.argv) > 1 else 1}"&& set "OT_VIEWS={VIEWS}"&& {GRADLE} runClient -PdevTools --offline --no-daemon'
if LOG.exists():
    LOG.unlink()
launcher("-Run", "-RunDir", str(FOLDER / "run"), "-Command", command)
result = 1
try:
    deadline = time.time() + 1500
    while time.time() < deadline:
        time.sleep(3)
        text = LOG.read_text(encoding="utf-8", errors="replace") if LOG.exists() else ""
        if "OT-TOUR done" in text:
            result = 0
            time.sleep(10)
            break
        if any(end in text for end in ("BUILD FAILED", "BUILD SUCCESSFUL", "Loading errors encountered", "Mod loading has failed", "Preparing crash report", "---- Minecraft Crash Report")):
            break
finally:
    launcher("-Kill")
text = LOG.read_text(encoding="utf-8", errors="replace") if LOG.exists() else ""
for line in text.splitlines():
    if any(key in line for key in ("OT-TOUR", "Unable to load", "Unable to bake", "Missing model", "Missing block model", "FAILED", "error:")) or "ot:" in line and "WARN" in line:
        print(line[:220])
print("frames:", len(list((FOLDER / "run" / "screenshots").glob("ot_*.png"))), "exit", result)
sys.exit(result)
