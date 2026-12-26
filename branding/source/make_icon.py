"""Writes the icon sizes, icon.svg and the logo from branding/source/icon_source.png."""
import base64
import io
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "icon"
OUT.mkdir(exist_ok=True)
art = Image.open(HERE / "icon_source.png").convert("RGB")
for size in (32, 64, 128, 256, 512, 1024):
    art.resize((size, size), Image.Resampling.LANCZOS).save(OUT / f"icon_{size}.png", optimize=True)
art.resize((512, 512), Image.Resampling.LANCZOS).save(OUT / "ot_logo.png", optimize=True)
data = io.BytesIO()
art.resize((512, 512), Image.Resampling.LANCZOS).save(data, "PNG", optimize=True)
(OUT / "icon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><image width="512" height="512" href="data:image/png;base64,'
                              + base64.b64encode(data.getvalue()).decode() + '"/></svg>\n', encoding="utf-8", newline="\n")
