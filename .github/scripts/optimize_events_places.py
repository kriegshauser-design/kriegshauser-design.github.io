from pathlib import Path
from html import unescape
from urllib.parse import unquote
import re
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "Events-Places.html"
IMAGE_DIR = ROOT / "images"
MAX_WIDTH = 1600
QUALITY = 82

html = PAGE.read_text(encoding="utf-8")
pattern = re.compile(r'(<img\\b[^>]*?\\bsrc=")([^"]+)(")')
converted = []
before_total = 0
after_total = 0

def convert(match):
    global before_total, after_total
    prefix, src, suffix = match.groups()
    relative = unquote(unescape(src)).lstrip("/")
    source = ROOT / relative
    if not source.is_file() or source.parent != IMAGE_DIR:
        return match.group(0)

    output = source.with_suffix(".webp")
    with Image.open(source) as original:
        image = ImageOps.exif_transpose(original)
        if image.width > MAX_WIDTH:
            height = round(image.height * MAX_WIDTH / image.width)
            image = image.resize((MAX_WIDTH, height), Image.Resampling.LANCZOS)

        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGBA" if "A" in image.getbands() else "RGB")

        save_options = {
            "format": "WEBP",
            "quality": QUALITY,
            "method": 6,
        }
        icc = original.info.get("icc_profile")
        if icc:
            save_options["icc_profile"] = icc
        image.save(output, **save_options)

    old_size = source.stat().st_size
    new_size = output.stat().st_size
    before_total += old_size
    after_total += new_size
    converted.append((source.name, old_size, new_size))
    return prefix + "/images/" + output.name + suffix

updated = pattern.sub(convert, html)
PAGE.write_text(updated, encoding="utf-8")

print(f"Converted {len(converted)} page images")
print(f"Original total: {before_total / 1024 / 1024:.2f} MB")
print(f"Optimized total: {after_total / 1024 / 1024:.2f} MB")
for name, old, new in converted:
    print(f"{name}: {old / 1024:.0f} KB -> {new / 1024:.0f} KB")
