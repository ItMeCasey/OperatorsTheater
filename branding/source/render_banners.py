"""Screenshots every asset in banners.html with headless Chrome into branding/banners/ and branding/thumbnail/.

Run after make_icon.py: python branding/source/render_banners.py
"""
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"  # Chrome, not Edge
ASSETS = {"banner": (800, 150, 2), "thumbnail": (460, 215, 1), "h_maps": (800, 46, 2), "h_enemies": (800, 46, 2), "h_safehouse": (800, 46, 2), "h_more": (800, 46, 2), "h_compat": (800, 46, 2), "h_faq": (800, 46, 2)}

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
    for name, (w, h, scale) in ASSETS.items():
        out = HERE.parent / ("thumbnail" if name == "thumbnail" else "banners")
        out.mkdir(exist_ok=True)
        target = out / f"{name}.png"
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--force-device-scale-factor={scale}",
                        "--allow-file-access-from-files", f"--user-data-dir={profile}", "--virtual-time-budget=2000",
                        f"--window-size={w},{max(h, 400)}", f"--screenshot={target}", f"{(HERE / 'banners.html').as_uri()}#{name}"],
                       check=True, capture_output=True, timeout=90)
        with Image.open(target) as im:
            cropped = im.crop((0, 0, w * scale, h * scale))
            cropped.load()
        cropped.save(target, optimize=True)
        print("wrote", target.name)
