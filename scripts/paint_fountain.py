"""Render the fountain portrait and its watercolor from the private original, using Pillow only.

Run: python scripts/paint_fountain.py
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "_private" / "notion-review" / "background.jpg"
WATERCOLOR_SRC = ROOT / "_private" / "originals" / "fountain-watercolor-source.png"
OUT = ROOT / "assets" / "photos"


def paper_noise(rng: random.Random, size: tuple[int, int], cells: tuple[int, int]) -> Image.Image:
    noise = Image.frombytes("L", cells, rng.randbytes(cells[0] * cells[1]))
    return noise.resize(size, Image.Resampling.BICUBIC)


def pigment(r: float, g: float, b: float) -> tuple[float, float, float]:
    light = .30 * r + .59 * g + .11 * b
    value = .24 + .74 * light ** .76
    mid = math.sin(math.pi * light)
    return (value + .009 + (r - light) * .85 + .031 * mid,
            value + (g - light) * .96 + .003 * mid,
            value - .019 + (b - light) * .88 + .029 * (1 - mid))


def brushwork(wash: Image.Image, rng: random.Random) -> Image.Image:
    w, h = wash.size
    canvas = wash.resize((w // 18, h // 18), Image.Resampling.BOX).resize(wash.size, Image.Resampling.BICUBIC)
    ink = ImageDraw.Draw(canvas, "RGBA")
    for step, strength in ((19, 122), (8, 131), (3, 111)):
        sample = wash.filter(ImageFilter.GaussianBlur(step * .25))
        pigment_at, light = sample.load(), sample.convert("L").load()
        for row in range(0, h, step):
            for col in range(0, w, step):
                x, y = min(w - 1, col + rng.randrange(step)), min(h - 1, row + rng.randrange(step))
                gx = light[min(w - 1, x + step), y] - light[max(0, x - step), y]
                gy = light[x, min(h - 1, y + step)] - light[x, max(0, y - step)]
                if step == 3 and abs(gx) + abs(gy) < 7:
                    continue
                angle = math.atan2(gx, -gy) + rng.uniform(-.48, .48) if abs(gx) + abs(gy) > 8 else rng.uniform(-.9, .15)
                length, width = step * rng.uniform(.98, 1.77), step * rng.uniform(.48, .91)
                a, b = length * math.cos(angle), length * math.sin(angle)
                c, d = -width * math.sin(angle), width * math.cos(angle)
                points = [(x + a * u + c * v, y + b * u + d * v) for u, v in
                          [(-1, -.18), (-.54, -.89), (.32, -1), (1, -.28), (.76, .64), (-.12, .94), (-.83, .67)]]
                ink.polygon(points, fill=(*pigment_at[x, y], rng.randint(strength - 25, strength + 25)))
    return canvas


def watercolor(photo: Image.Image) -> Image.Image:
    rng = random.Random(24617)
    w, h = photo.size
    luminosity = photo.convert("L")
    wash = photo.filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.Color3DLUT.generate(33, pigment))
    broad = paper_noise(rng, photo.size, (14, 23))
    wet = Image.blend(broad, paper_noise(rng, photo.size, (57, 91)), .34)
    sky = ImageOps.colorize(wet, "#cedfe9", "#fffbf3", mid="#e6eff3")
    haze = Image.linear_gradient("L").resize((1, h)).point(lambda v: min(174, round(v * 1.24))).resize(photo.size)
    sky.paste((251, 248, 239), mask=haze)
    sky_height = Image.linear_gradient("L").resize((1, h)).point(lambda v: max(0, min(255, (147 - v) * 13))).resize(photo.size)
    sky_mask = ImageChops.multiply(luminosity.point(lambda v: max(0, min(255, (v - 193) * 5))), sky_height)
    wash.paste(sky, mask=sky_mask)
    art = brushwork(wash, rng)

    # Reserve the fine stone carving, water jets and the couple, without photographic detail in the surrounding washes.
    local_light = luminosity.filter(ImageFilter.GaussianBlur(4.5))
    relief = ImageChops.subtract(local_light, luminosity)
    edges = relief.point(lambda v: min(180, 34 + 3 * v))
    figures = Image.new("L", photo.size)
    ImageDraw.Draw(figures).ellipse((.477 * w, .655 * h, .569 * w, .808 * h), fill=185)
    art.paste(wash, mask=ImageChops.lighter(edges, figures.filter(ImageFilter.GaussianBlur(5))))
    # Pigment pools on the dark side of carving edges; water and sunlit stone lift back to the paper.
    art.paste((100, 79, 74), mask=relief.point(lambda v: min(96, max(0, v - 4) * 2)))
    glints = ImageChops.subtract(luminosity, local_light)
    art.paste((253, 247, 230), mask=glints.point(lambda v: min(148, max(0, v - 7) * 3)))

    # Broken crimson and rose dabs follow just the sunlit edges of the two outer trees.
    ink, tone = ImageDraw.Draw(art, "RGBA"), luminosity.load()
    for bx, by in [(.048, .214), (.141, .296), (.074, .336), (.108, .421), (.187, .51),
                   (.048, .582), (.97, .505), (.904, .551), (.876, .601), (.957, .638)]:
        for _ in range(34):
            x, y = round(rng.gauss(bx, .018) * w), round(rng.gauss(by, .012) * h)
            if not (0 <= x < w and 0 <= y < h and 58 < tone[x, y] < 177):
                continue
            r = rng.uniform(1.2, 3.1)
            color = rng.choice([(135, 64, 78), (161, 84, 92), (184, 104, 115), (212, 150, 144)])
            ink.polygon([(x-r, y), (x, y-r*.7), (x+r, y-r*.5), (x+r*.5, y+r*.7)], fill=(*color, 155))

    fiber = Image.blend(wet, paper_noise(rng, photo.size, photo.size), .61)
    return ImageChops.add(art, fiber.point(lambda v: 119 + round(v / 15)).convert("RGB"), offset=-127)


def main() -> None:
    with Image.open(SOURCE) as original:
        photo = ImageOps.exif_transpose(original).convert("RGB")
    photo.thumbnail((960, 1440), Image.Resampling.LANCZOS)
    photo.info.clear()
    OUT.mkdir(exist_ok=True, parents=True)
    photo.save(OUT / "fountain-photo.webp", quality=80, method=6)
    if WATERCOLOR_SRC.exists():
        with Image.open(WATERCOLOR_SRC) as painted:
            wc = ImageOps.exif_transpose(painted).convert("RGB")
        wc.thumbnail((1086, 1448), Image.Resampling.LANCZOS)
        wc.info.clear()
        wc.save(OUT / "fountain-watercolor.webp", quality=85, method=6)
    else:
        watercolor(photo).save(OUT / "fountain-watercolor.webp", quality=83, method=6)


if __name__ == "__main__":
    main()
