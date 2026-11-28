"""Resize and grade the couple's photos into web-ready WebP files under assets/photos.

Originals live in the git-ignored _private/ folder and are never committed.
Saving through Pillow without `exif=` drops all metadata (including GPS).
A gentle warm film grade keeps every photo inside the site palette.

Usage: python scripts/optimize_photos.py
"""
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_private" / "originals"
OUT = ROOT / "assets" / "photos"

# name: (original file in _private/originals, output widths)
PHOTOS = {
    "first-question-2019": ("first-question-2019.jpg", (480, 720)),
    "proposal": ("proposal.jpg", (480, 720)),
    "city-hall-2026": ("city-hall-2026.jpg", (480, 720)),
    "colonnade": ("colonnade.jpg", (600, 900)),
    "registration-2026": ("registration-2026.jpg", (600, 900)),
}


def grade(im: Image.Image) -> Image.Image:
    """Soft warm film look: slightly less saturation, lifted blacks, warm highlights."""
    im = ImageEnhance.Color(im).enhance(0.86)
    r, g, b = im.split()
    r = r.point(lambda v: min(255, round(10 + v * 0.95 * 1.02)))
    g = g.point(lambda v: round(9 + v * 0.95))
    b = b.point(lambda v: round(12 + v * 0.95 * 0.95))
    return Image.merge("RGB", (r, g, b))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (rel, widths) in PHOTOS.items():
        im = grade(ImageOps.exif_transpose(Image.open(SRC / rel)).convert("RGB"))
        for w in widths:
            w = min(w, im.width)
            h = round(im.height * w / im.width)
            dest = OUT / f"{name}-{w}.webp"
            im.resize((w, h), Image.LANCZOS).save(dest, "WEBP", quality=80, method=6)
            print(f"{dest.relative_to(ROOT)}  {w}x{h}  {dest.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
