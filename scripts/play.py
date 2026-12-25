"""Opens a world that starts on the player's Safehouse floor, with Operator's Armory, BEI and Show Me What This Is when they are built.

The world is kept in neoforge-26.3/run/play (the pictures run uses run/play-shot); delete its saves to start over. /shdemo tier 0..3, /shdemo flats 1..4 and /shdemo finish set the floor up.
With the word hidden it runs on the isolated desktop, takes pictures and quits.
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "neoforge-26.3"
TOOLS = Path.home() / ".claude" / "tools"
BASH = r"C:\Program Files\Git\usr\bin\bash.exe"
PROJECTS = Path(os.environ.get("OT_PROJECTS", "H:/Minecraft Projects"))
# bash started from PowerShell has none of its own tools on the path; both ways of running inherit this one
os.environ["PATH"] = str(Path(BASH).parent) + os.pathsep + os.environ["PATH"]


def newest(folder, pattern):
    jars = [p for p in folder.glob(pattern) if not any(w in p.name for w in ("sources", "-api", "-dev"))]
    return max(jars, key=lambda p: p.stat().st_mtime) if jars else None


found = [newest(PROJECTS / "OperatorsArmory/neoforge-26.3/build/libs", "oa-*.jar")]
if found[0]:
    cache = Path.home() / ".gradle/caches/modules-2/files-2.1/com.itmecasey/arceffects"
    found.append(newest(cache, "**/arceffects-26.3-neoforge-*.jar"))
found += [newest(PROJECTS / folder, "*.jar") for folder in ("BEI/versions/mc26.3/neoforge/build/libs", "SMWTI/versions/mc26.3/neoforge/build/libs")]
jars = ";".join(str(p) for p in found if p)
# the pictures run has its own world, so that the one played in is never touched by it
NAME = "run/play-shot" if "hidden" in sys.argv else "run/play"
RUN = FOLDER / NAME
RUN.mkdir(parents=True, exist_ok=True)
subprocess.run([sys.executable, str(TOOLS / "showcase-options.py"), str(RUN)], check=True)
gradle = [(TOOLS / "gradle-slot.sh").as_posix(), "./gradlew", "runClient", "-PdevTools", f"-PdevJars={jars}", "--no-daemon"]
if "hidden" not in sys.argv:
    game = subprocess.Popen([BASH, *gradle], cwd=FOLDER, env=os.environ | {"OT_PLAY": "1", "OT_RUN": NAME})
    subprocess.run(["powershell", "-NoProfile", "-File", str(TOOLS / "place-window.ps1"), "-Session", "Operators Theater Safehouse", "-Wait", "600"], check=False)
    sys.exit(game.wait())
DESKTOP = "OperatorsSafehouseTest"
# always a new world: reopening one stops at a question nobody is there to answer
shutil.rmtree(RUN / "saves", ignore_errors=True)
launcher = ["powershell", "-NoProfile", "-File", str(TOOLS / "launch-isolated.ps1"), "-Desktop", DESKTOP, "-WorkDir", str(ROOT)]
log = Path(os.environ["LOCALAPPDATA"]) / "launch-isolated" / f"{DESKTOP}.log"
log.unlink(missing_ok=True)
line = " ".join(f'"{part}"' for part in [BASH, *gradle])
subprocess.run([*launcher, "-Run", "-RunDir", str(RUN), "-Command", f'cd /d "{FOLDER}" && set "OT_PLAY=shot"&& set "OT_RUN={NAME}"&& {line}'], stdout=subprocess.DEVNULL, check=False)
text = ""
try:
    end = time.time() + 900
    ends = ("BUILD SUCCESSFUL", "BUILD FAILED", "Loading errors encountered", "Mod loading has failed", "Preparing crash report", "---- Minecraft Crash Report")
    while time.time() < end and not any(word in text for word in ends):
        time.sleep(3)
        text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
finally:
    subprocess.run([*launcher, "-Kill"], stdout=subprocess.DEVNULL, check=False)
for row in text.splitlines():
    if any(word in row for word in ("OT-PLAY", "Unable to load", "Missing model", "Missing block model", "FAILED", "error:", "Exception", "safehouse", "Safehouse")):
        print(row[:220])
print("done" if "OT-PLAY done" in text else "NOT DONE: " + str(log))
sys.exit("OT-PLAY done" not in text)
