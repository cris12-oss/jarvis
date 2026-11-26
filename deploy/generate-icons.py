from pathlib import Path

from PIL import Image, ImageDraw

output = Path(__file__).resolve().parent.parent / "web"
for size in (192, 512):
    icon = Image.new("RGB", (size, size), "#0e151b")
    draw = ImageDraw.Draw(icon)
    draw.ellipse((size * .19, size * .19, size * .81, size * .81), outline="#88f0d8", width=size // 25)
    draw.ellipse((size * .38, size * .38, size * .62, size * .62), fill="#88f0d8")
    name = "icon.png" if size == 192 else f"icon-{size}.png"
    icon.save(output / name)
