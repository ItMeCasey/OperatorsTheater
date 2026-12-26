"""Captures smooth cinematic MP4 flythrough videos for all 7 Escape from Varga raid maps.

Usage:
    python scripts/flythrough.py                  # all 7 maps
    python scripts/flythrough.py downtown metro   # specific maps

Outputs:
    gallery/flythroughs/<map>.mp4  (1920x1080 H.264)
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "neoforge-26.3"
SHOTS = FOLDER / "run" / "screenshots"
OUT_DIR = ROOT / "gallery" / "flythroughs"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TOOLS = Path.home() / ".claude" / "tools"
ISOLATED = str(TOOLS / "launch-isolated.ps1")
DESKTOP = "OperatorsTheaterFly"
LOG = Path(os.environ["LOCALAPPDATA"]) / "launch-isolated" / f"{DESKTOP}.log"
GRADLE = f'"C:\\Program Files\\Git\\usr\\bin\\bash.exe" "{(TOOLS / "gradle-slot.sh").as_posix()}" ./gradlew'

def _latest_jar(folder: str, pattern: str) -> str:
    matches = sorted(Path(folder).glob(pattern))
    return str(matches[-1]) if matches else ""


DEV_JARS = ";".join(p for p in [
    r"C:\Users\casey\.gradle\caches\modules-2\files-2.1\com.itmecasey\arceffects\26.3-neoforge-2026.12.5\12550ddde824ff5c4ea8fb3f1cc3b423f7b150ec\arceffects-26.3-neoforge-2026.12.5.jar",
    _latest_jar(r"H:\Minecraft Projects\OperatorsArmory\neoforge-26.3\build\libs", "oa-neoforge-mc26.3-*.jar"),
    _latest_jar(r"H:\Minecraft Projects\OperatorsExchange\neoforge-26.3\build\libs", "oe-neoforge-mc26.3-*.jar"),
    _latest_jar(r"H:\Minecraft Projects\OperatorsInfirmary\neoforge-26.3\build\libs", "oi-neoforge-mc26.3-*.jar"),
] if p)

# Hand-crafted cinematic routes: (x, y, z, yaw, pitch) per map
ROUTES = {
    "downtown": [
        (232, 74, 108, 0, 4),        # North Ave looking south down canyon of brick storefronts & skytowers
        (220, 72, 212, -25, 0),      # Approaching compact Memorial Plaza past sidewalk metro canopy
        (195, 88, 286, -135, -8),    # Sweeping up toward Twin Modern Glass Spires & skybridges
        (270, 148, 360, -145, 16),   # Pulling back high over South Midtown skyscrapers
        (397, 86, 515, 0, 18),       # Descending over Varga Central Park pond & pavilion
    ],
    "old_town": [
        (180, 104, 320, 180, 24),    # South overview over terracotta rooftops
        (180, 72, 224, 180, 4),      # Descending along central street to river crossing
        (165, 76, 152, 130, 8),      # Turning past stone river banks
        (132, 92, 118, 90, 18),      # Rising over church & market square
    ],
    "factory": [
        (256, 108, 296, 135, 24),    # Overview of container yard & main hall
        (184, 80, 198, 120, 12),     # Sweeping over loading dock toward warehouse
        (146, 70, 124, 90, 0),       # Gliding inside the main conveyor hall
        (108, 72, 96, 45, 4),        # Looking across hall skylights & catwalks
    ],
    "dam": [
        (128, 142, 70, 0, 22),       # High over reservoir & boat dock looking at dam crest
        (128, 118, 190, 0, 12),      # Approaching concrete spillway & intake tower
        (128, 98, 295, 180, 14),     # Sweeping past dam face into the lower valley
        (160, 82, 365, 145, 10),     # Powerhouse hall & river exit view
    ],
    "harbor": [
        (256, 118, 225, 180, 26),    # High coastal overview of canal & piers
        (256, 82, 165, 180, 10),     # Gliding over swing bridge & drydock freighter
        (206, 78, 120, 120, 8),      # Passing container stacks & rail yard
        (120, 92, 96, 80, 14),       # Wide look back at lighthouse & sea horizon
    ],
    "metro": [
        (46, 76, 36, -45, 22),       # West surface plaza with new kiosks, trees & glass canopies
        (104, 72, 62, -135, 12),     # Sweeping across dressed surface plaza toward stair canopy
        (144, 44, 43, -90, 2),       # Underground tiled station platform looking east
        (320, 44, 55, -90, 2),       # Deep station concourse toward depot tracks
    ],
    "quarry": [
        (136, 112, 66, 0, 28),       # North overview of miner village & limestone pit
        (136, 84, 150, 0, 14),       # Approaching conveyor gallery over the deep pit
        (136, 71, 200, 0, 2),        # Inside the elevated conveyor gallery corridor
        (136, 86, 336, 180, 20),     # South rim looking back across the stepped pit lake
    ],
}


def launcher(*args):
    subprocess.run(["powershell", "-NoProfile", "-File", ISOLATED, "-Desktop", DESKTOP, "-WorkDir", str(ROOT), *args],
                   stdout=subprocess.DEVNULL, check=False)


def main():
    wanted = sys.argv[1:] or list(ROUTES.keys())
    wanted = [m for m in wanted if m in ROUTES]
    if not wanted:
        print("No valid maps specified.")
        return 1

    # Remove stale flythrough frames for requested maps
    for m in wanted:
        for old in SHOTS.glob(f"ot_fly_{m}_*.png"):
            old.unlink()

    # Write combined route file
    views_file = FOLDER / "build" / "flythrough_views.txt"
    views_file.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for m in wanted:
        for x, y, z, yaw, pitch in ROUTES[m]:
            lines.append(f"{m} {x} {y} {z} {yaw} {pitch}")
    views_file.write_text("\n".join(lines) + "\n")

    # Configure options.txt cleanly
    opts = FOLDER / "run" / "options.txt"
    opts.parent.mkdir(parents=True, exist_ok=True)
    settings = {
        "tutorialStep": "none",
        "onboardAccessibility": "false",
        "skipMultiplayerWarning": "true",
        "joinedFirstServer": "true",
        "guiScale": "3",
        "overrideWidth": "1920",
        "overrideHeight": "1080",
        "fullscreen": "false",
        "renderDistance": "20",
        "simulationDistance": "14",
    }
    cur = opts.read_text().splitlines() if opts.exists() else []
    cur = [l for l in cur if l.split(":")[0] not in settings] + [f"{k}:{v}" for k, v in settings.items()]
    opts.write_text("\n".join(cur) + "\n")

    cmd = (
        f'cd /d "{FOLDER}" && '
        f'set "OT_TOUR=flythrough"&& '
        f'set "OT_VIEWS={views_file}"&& '
        f'{GRADLE} runClient -PdevTools "-PdevJars={DEV_JARS}" --offline --no-daemon'
    )
    if LOG.exists():
        LOG.unlink()
    launcher("-Run", "-RunDir", str(FOLDER / "run"), "-Command", cmd)
    ok = False
    try:
        deadline = time.time() + 1800
        while time.time() < deadline:
            time.sleep(5)
            text = LOG.read_text(encoding="utf-8", errors="replace") if LOG.exists() else ""
            if "OT-TOUR done" in text:
                ok = True
                time.sleep(8)
                break
            if any(end in text for end in ("BUILD FAILED", "Loading errors encountered", "Mod loading has failed", "Preparing crash report", "---- Minecraft Crash Report")):
                break
    finally:
        launcher("-Kill")

    text = LOG.read_text(encoding="utf-8", errors="replace") if LOG.exists() else ""
    for line in text.splitlines():
        if "OT-TOUR" in line or "FAILED" in line or "Failed to load registries" in line:
            print(line[:220])

    # Stitch each map's frames into an H.264 MP4 with ffmpeg
    for m in wanted:
        frames = sorted(SHOTS.glob(f"ot_fly_{m}_*.png"))
        if not frames:
            print(f"[SKIP] {m}: 0 frames captured")
            continue
        out_mp4 = OUT_DIR / f"{m}.mp4"
        ff = [
            "ffmpeg", "-y",
            "-framerate", "12",
            "-i", str(SHOTS / f"ot_fly_{m}_%04d.png"),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-crf", "18",
            "-preset", "medium",
            "-vf", "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,fade=t=in:st=0:d=0.4,fade=t=out:st=6.3:d=0.4",
            "-movflags", "+faststart",
            str(out_mp4),
        ]
        res = subprocess.run(ff, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if res.returncode == 0 and out_mp4.exists():
            print(f"[OK] {m}.mp4  ({len(frames)} frames -> {out_mp4.stat().st_size/1024/1024:.2f} MB)")
        else:
            print(f"[ERR] {m} ffmpeg failed: {res.stderr[-300:]}")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
