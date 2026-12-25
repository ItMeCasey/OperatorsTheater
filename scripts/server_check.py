"""Headless self test on a dedicated server, run twice on the same world: the second run checks what a restart does to raids.

Usage: python scripts/server_check.py [neoforge-26.3 [more Gradle arguments, such as --offline]]

The jars named in OT_TEST_MODS run along. Makes its own world folder (run/check), listens on a free port of 127.0.0.1 and needs no display.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASH = os.environ.get("GIT_BASH", "C:/Program Files/Git/bin/bash.exe")
# Windows without English counter names, and vanilla's flat world without settings
NOISE = ("HkeyPerformanceDataUtil", "No key layers in MapLike")
SLOT = (Path.home() / ".claude" / "tools" / "gradle-slot.sh").as_posix()


def run(folder, second):
    env = dict(os.environ, MOD_SELFTEST="1", OT_RUN="run/check")
    env.pop("OT_SECOND_RUN", None)
    if second:
        env["OT_SECOND_RUN"] = "1"
    result = subprocess.run([BASH, SLOT, "./gradlew", "runServer", "--no-daemon", "-q", "-PdevTools", *sys.argv[2:]], cwd=folder, env=env, capture_output=True,
                            text=True, errors="replace", timeout=900, stdin=subprocess.DEVNULL)
    text = result.stdout + result.stderr
    (folder / "build" / f"server_check_{2 if second else 1}.log").write_text(text, encoding="utf-8")
    lines = [line[line.index("SELFTEST"):] for line in text.splitlines() if "SELFTEST" in line]
    errors = [line for line in text.splitlines() if not any(n in line for n in NOISE) and ("/ERROR]" in line or "error:" in line or "com.itmecasey.ot" in line and "Exception" in line)]
    print("\n".join(lines + errors[:20]), flush=True)
    return "SELFTEST DONE failures=0" in lines and not errors


def main():
    folder = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "neoforge-26.3")
    work = folder / "run" / "check"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    (work / "eula.txt").write_text("eula=true\n")
    (work / "server.properties").write_text("server-ip=127.0.0.1\nserver-port=0\nonline-mode=false\nlevel-type=minecraft\\:flat\nmax-tick-time=-1\npause-when-empty-seconds=0\n")
    # jars to test together with, such as Operator's Armory
    for jar in filter(None, os.environ.get("OT_TEST_MODS", "").split(os.pathsep)):
        (work / "mods").mkdir(exist_ok=True)
        shutil.copy(jar, work / "mods")
    # the load test (OT_LOAD=cap or a number of raids) is one run of its own
    ok = run(folder, False) and (bool(os.environ.get("OT_LOAD")) or run(folder, True))
    print("SERVER PASS" if ok else f"SERVER FAIL (logs in {folder.name}/build)")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
