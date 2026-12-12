"""Build the responsive 3-door Hanoi architectural facade in olive green and pale-yellow watercolor.

Reads the source architectural elevation from _private/originals/opera-doors.jpg,
centers the main arched doorway on the canvas midpoint, recolors the doors to the
site's olive-moss palette, paints a bright sunlit slight-yellow limestone watercolor
wash (in Léa Sabban's villa watercolor style), replaces the upper center cartouche
with an olive-and-pink floral oval crest featuring intertwined Q & A letters, and exports:
  - assets/art/frame.webp       (3-door facade with open center doorway & transparent fanlight glass)
  - assets/art/door-left.webp   (left swinging wrought-iron & paneled olive door leaf)
  - assets/art/door-right.webp  (right swinging wrought-iron & paneled olive door leaf)

Usage: python scripts/build_facade_doors.py
"""
from pathlib import Path
import io
import math
import random

import numpy as np
import resvg_py
from PIL import Image, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_private" / "originals" / "opera-doors.jpg"
PAPER = ROOT / "assets" / "art" / "paper.webp"
OUT = ROOT / "assets" / "art"

# Source crop centering the main door meeting seam (orig x=637) at exact 50% of W=1222.
CROP_X0 = 26
FW, FH = 1222, 832

# Center doorway bounds in cropped 1222x832 coordinates.
DOOR_L = 462
DOOR_R = 753
SEAM_X = 611  # exact FW / 2
ARCH_TOP = 184
LEAF_TOP = 308
DOOR_BOT = 747

# Flanking side door inner grille windows (inset inside beaded rails so trim stays solid olive).
SIDE_WINDOWS = [
    (155, 323, 279, 597),   # left side door upper grille
    (929, 325, 1056, 599),  # right side door upper grille
]
DOOR_BOXES = [
    (140, 303, 294, 748),   # left side door full
    (457, 180, 758, 750),   # center arched door full
    (914, 305, 1072, 750),  # right side door full
]


def transom_y(x: np.ndarray) -> np.ndarray:
    """Gentle curved transom bar separating the fixed fanlight from the two swinging leaves."""
    cx = (DOOR_L + DOOR_R) / 2.0
    half = (DOOR_R - DOOR_L) / 2.0
    t = np.clip((x - cx) / half, -1.0, 1.0)
    return 310.0 + 21.0 * (t * t)


def arch_top_y(x: np.ndarray) -> np.ndarray:
    """Semicircular arch crown of the center doorway."""
    cx = (DOOR_L + DOOR_R) / 2.0
    rx = (DOOR_R - DOOR_L) / 2.0
    ry = 146.0
    t = np.clip((x - cx) / rx, -1.0, 1.0)
    return (ARCH_TOP + ry) - ry * np.sqrt(np.maximum(0.0, 1.0 - t * t))


def smooth_noise(rng: np.random.Generator, h: int, w: int, gh: int, gw: int, blur: float = 0.0) -> np.ndarray:
    grid = rng.random((gh, gw), dtype=np.float32)
    im = Image.fromarray((grid * 255).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BICUBIC)
    if blur > 0:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    arr = np.asarray(im, dtype=np.float32) / 255.0
    lo, hi = float(arr.min()), float(arr.max())
    return (arr - lo) / max(1e-5, hi - lo)


def tile_paper(h: int, w: int) -> np.ndarray:
    """Tile the seamless cotton-paper texture across (h, w) as a soft luminance multiplier."""
    tile = np.asarray(Image.open(PAPER).convert("RGB"), dtype=np.float32) / 255.0
    th, tw, _ = tile.shape
    reps_y = math.ceil(h / th)
    reps_x = math.ceil(w / tw)
    tiled = np.tile(tile, (reps_y, reps_x, 1))[:h, :w, :]
    # Keep paper bright and tactile rather than darkening the blush wash.
    return 0.94 + 0.06 * ((tiled - tiled.min()) / max(1e-5, tiled.max() - tiled.min()))


def smooth_steps(field: np.ndarray, levels: int = 4, sharpness: float = 11.0) -> np.ndarray:
    """Quantize a continuous field into distinct organic watercolor color-shade blocks."""
    out = np.zeros_like(field, dtype=np.float32)
    for k in range(1, levels):
        thresh = k / levels
        out += 1.0 / (1.0 + np.exp(-sharpness * (field - thresh)))
    return out / max(1, levels - 1)


def wet_edge_rim(stepped: np.ndarray, gain: float = 14.0) -> np.ndarray:
    """Pigment pooling along the crisp-soft perimeter of watercolor shade blocks."""
    gy, gx = np.gradient(stepped)
    return np.clip(np.hypot(gx, gy) * gain, 0.0, 1.0)


def paint_natural_surround(h: int, w: int, seed: int = 19122028) -> np.ndarray:
    """Paint a clean, natural sunlit warm ivory-limestone watercolor paper surround."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h

    n_broad = smooth_noise(rng, h, w, 5, 8, blur=24)
    n_mid = smooth_noise(rng, h, w, 12, 18, blur=10)
    b_wash = smooth_steps(n_broad, levels=4, sharpness=8.5)
    rim = wet_edge_rim(b_wash, gain=11.0)

    # Morning sunlight falls naturally from upper-left (0.18, 0.12) toward lower-right.
    sun = np.clip(1.0 - 0.55 * nx - 0.45 * ny, 0.0, 1.0)
    img = np.zeros((h, w, 3), dtype=np.float32)
    img[..., 0] = 250.0 + 4.0 * sun
    img[..., 1] = 245.0 + 6.0 * sun
    img[..., 2] = 231.0 + 10.0 * sun

    # Gentle cohesive warm limestone watercolor washes (all within one natural daylight family).
    warm_mask = np.clip(0.18 + 0.30 * b_wash * (0.45 + 0.55 * (1.0 - sun)) + 0.08 * rim, 0.0, 0.45)
    c_limestone = np.array([239.0, 230.0, 207.0], dtype=np.float32)
    img = img * (1.0 - warm_mask[..., None]) + c_limestone * warm_mask[..., None]

    # Subtle airy daylight sky bounce along the very top edge.
    top_air = np.clip((0.28 - ny) / 0.28, 0.0, 1.0) ** 1.6 * (0.35 + 0.65 * n_mid)
    c_air = np.array([236.0, 243.0, 248.0], dtype=np.float32)
    img = img * (1.0 - (0.28 * top_air)[..., None]) + c_air * (0.28 * top_air)[..., None]

    img *= tile_paper(h, w)
    return np.clip(img, 0, 255)


def paint_natural_daylight_wall(
    h: int, w: int, gray: np.ndarray, in_any_door: np.ndarray
) -> np.ndarray:
    """Paint natural upper-left morning daylight and architectural watercolor shadows on the house facade."""
    rng = np.random.default_rng(20271219)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h

    # 1. Unified sunlit warm ivory-cream limestone stucco with organic hand-painted watercolor grain.
    n_broad = smooth_noise(rng, h, w, 6, 9, blur=20)
    n_mid = smooth_noise(rng, h, w, 14, 21, blur=9)
    n_fine = smooth_noise(rng, h, w, 36, 52, blur=2.8)
    b_wash = smooth_steps(n_broad, levels=4, sharpness=9.0)
    rim = wet_edge_rim(b_wash, gain=12.0)

    # Diagonal morning sunlight streaming from upper-left across the facade.
    sun = np.clip(1.0 - 0.52 * nx - 0.42 * ny, 0.0, 1.0)
    beam = np.exp(-(((nx * 0.78 - ny * 0.48 - 0.14) / 0.34) ** 2))

    # Sunlit warm cream-limestone base (#fcf8ec sunlit -> #f2e9d3 shaded).
    img = np.zeros((h, w, 3), dtype=np.float32)
    img[..., 0] = 247.0 + 7.0 * sun + 3.0 * beam
    img[..., 1] = 241.0 + 9.0 * sun + 3.0 * beam
    img[..., 2] = 224.0 + 13.0 * sun + 4.0 * beam

    # Delicate cohesive warm stucco watercolor washes (no jarring off-hue blotches).
    stucco_m = np.clip(0.16 + 0.34 * b_wash * (0.55 + 0.45 * (1.0 - sun)) + 0.10 * rim + 0.06 * n_fine, 0.0, 0.46)
    c_stucco = np.array([235.0, 224.0, 198.0], dtype=np.float32)
    img = img * (1.0 - stucco_m[..., None]) + c_stucco * stucco_m[..., None]

    # 2. Subtle believable limestone block-to-block variation (+/-2.5% value within warm stone).
    open_wall = (gray > 205.0) & (~in_any_door)
    labels, n_labels = ndimage.label(open_wall)
    if n_labels > 0:
        counts = np.bincount(labels.ravel())
        block_delta = np.zeros(n_labels + 1, dtype=np.float32)
        for lbl in range(1, n_labels + 1):
            if 90 <= counts[lbl] <= 38000:
                block_delta[lbl] = float(rng.uniform(-0.028, 0.024))
        delta_map = block_delta[labels]
        delta_soft = np.asarray(
            Image.fromarray(((delta_map + 0.05) * 2550.0).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)),
            dtype=np.float32,
        ) / 2550.0 - 0.05
        img = img * (1.0 + delta_soft[..., None])

    # 3. Real architectural cast shadows (morning sun from upper-left casts cool-warm shadows down-and-right).
    shadow = np.zeros((h, w), dtype=np.float32)

    # 3a. Soft directional drop-shadow directly from the drawing's actual architectural relief lines.
    relief_lines = np.clip((220.0 - gray) / 140.0, 0.0, 1.0) * (~in_any_door)
    shifted = np.zeros_like(relief_lines)
    shifted[6:, 4:] = relief_lines[:-6, :-4]
    relief_sh = np.asarray(
        Image.fromarray((shifted * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5.5)),
        dtype=np.float32,
    ) / 255.0
    shadow += 0.36 * relief_sh

    # 3b. Overhanging upper cornice cast shadow (y=50..86).
    shadow += 0.34 * np.clip((yy - 49.0) / 4.0, 0.0, 1.0) * np.clip((86.0 - yy) / 30.0, 0.0, 1.0)

    # 3c. Diagonal shadows cast down-and-right by the 4 projecting fluted stone corbel brackets.
    for bx in (42.0, 426.0, 836.0):
        b_mask = (
            np.clip((xx - bx) / 6.0, 0.0, 1.0)
            * np.clip((bx + 44.0 - xx) / 34.0, 0.0, 1.0)
            * np.clip((yy - 20.0) / 15.0, 0.0, 1.0)
            * np.clip((228.0 - yy) / 36.0, 0.0, 1.0)
        )
        shadow += 0.28 * b_mask

    # 3d. Shadows under left & right upper ledges (y=94..122) and sculpted window pediments (y=240..285).
    for lx0, lx1 in ((76.0, 355.0), (850.0, 1130.0)):
        in_bay = np.clip((xx - lx0) / 10.0, 0.0, 1.0) * np.clip((lx1 - xx) / 10.0, 0.0, 1.0)
        shadow += 0.26 * in_bay * np.clip((yy - 92.0) / 4.0, 0.0, 1.0) * np.clip((124.0 - yy) / 26.0, 0.0, 1.0)
        shadow += 0.34 * in_bay * np.clip((yy - 242.0) / 5.0, 0.0, 1.0) * np.clip((288.0 - yy) / 34.0, 0.0, 1.0)

    # 3e. Deep recessed window/doorway stone reveals (top soffit & left inner jamb fall naturally into shade!).
    for rx0, rx1, ry0, ry1 in ((110.0, 149.0, 276.0, 744.0), (886.0, 922.0, 274.0, 747.0)):
        jamb = (
            np.clip((xx - rx0) / 4.0, 0.0, 1.0)
            * np.clip((rx1 - xx) / 4.0, 0.0, 1.0)
            * np.clip((yy - ry0) / 6.0, 0.0, 1.0)
            * np.clip((ry1 - yy) / 6.0, 0.0, 1.0)
        )
        shadow += 0.56 * jamb
    for sx0, sx1, sy0, sy1 in ((112.0, 316.0, 278.0, 311.0), (888.0, 1094.0, 275.0, 313.0)):
        soffit = (
            np.clip((xx - sx0) / 4.0, 0.0, 1.0)
            * np.clip((sx1 - xx) / 4.0, 0.0, 1.0)
            * np.clip((yy - sy0) / 4.0, 0.0, 1.0)
            * np.clip((sy1 - yy) / 5.0, 0.0, 1.0)
        )
        shadow += 0.52 * soffit

    # 3f. Center arch inner stone reveal shadow (upper-left curve sits in recessed shade).
    arch_dist = np.hypot((xx - SEAM_X) / 160.0, (yy - 332.0) / 160.0)
    arch_recess = (
        np.clip((arch_dist - 0.90) / 0.06, 0.0, 1.0)
        * np.clip((1.12 - arch_dist) / 0.09, 0.0, 1.0)
        * np.clip((338.0 - yy) / 24.0, 0.0, 1.0)
        * np.clip((SEAM_X + 60.0 - xx) / 140.0, 0.0, 1.0)
    )
    shadow += 0.34 * arch_recess

    # 3g. Foreground step vertical risers (alternating sunlit horizontal treads & shaded risers).
    for y0, y1 in ((756.0, 777.0), (783.0, 796.0), (813.0, 832.0)):
        riser = np.clip((yy - y0) / 2.5, 0.0, 1.0) * np.clip((y1 - yy) / 2.5, 0.0, 1.0)
        shadow += 0.28 * riser

    # Give the shadow wash soft watercolor organic edge variation so it looks brushed, never digital.
    shadow = np.clip(shadow * (0.88 + 0.26 * n_mid), 0.0, 0.78)
    # Plein-air cool daylight shadow color (#bfc7cf with subtle morning sky-bounce blue-taupe).
    c_shadow = np.array([191.0, 199.0, 207.0], dtype=np.float32)
    img = img * (1.0 - shadow[..., None]) + c_shadow * shadow[..., None]

    # Sunlit highlights on the right inner window jambs & step treads catching direct morning light.
    hi = np.zeros((h, w), dtype=np.float32)
    for hx0, hx1 in ((289.0, 322.0), (1066.0, 1100.0)):
        hi += 0.35 * np.clip((xx - hx0) / 4.0, 0.0, 1.0) * np.clip((hx1 - xx) / 6.0, 0.0, 1.0) * np.clip((yy - 305.0) / 15.0, 0.0, 1.0) * np.clip((745.0 - yy) / 15.0, 0.0, 1.0)
    hi += 0.24 * np.clip((yy - 746.0) / 2.0, 0.0, 1.0) * np.clip((756.0 - yy) / 2.0, 0.0, 1.0)
    c_sun_hi = np.array([255.0, 253.0, 245.0], dtype=np.float32)
    img = img * (1.0 - np.clip(hi, 0, 0.45)[..., None]) + c_sun_hi * np.clip(hi, 0, 0.45)[..., None]

    # Subtle airy daylight sky bounce along the very top balustrade.
    top_air = np.clip((0.14 - ny) / 0.14, 0.0, 1.0) ** 1.4
    c_air = np.array([236.0, 243.0, 248.0], dtype=np.float32)
    img = img * (1.0 - (0.30 * top_air)[..., None]) + c_air * (0.30 * top_air)[..., None]

    img *= tile_paper(h, w)
    return np.clip(img, 0, 255)


def paint_window_glass(h: int, w: int) -> np.ndarray:
    """Paint realistic daylight house window glass: pale morning sky reflection fading to interior shade."""
    rng = np.random.default_rng(771219)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny = np.clip((yy - 310.0) / 295.0, 0.0, 1.0)
    wash = smooth_noise(rng, h, w, 10, 16, blur=8)

    # Upper panes reflect soft pale morning sky (#dbe8f2); lower panes show cool shaded house interior (#b8c4c9).
    sky_refl = np.array([220.0, 233.0, 242.0], dtype=np.float32)
    interior = np.array([183.0, 194.0, 198.0], dtype=np.float32)
    glass = sky_refl * (1.0 - ny[..., None]) + interior * ny[..., None]

    # Subtle diagonal morning sunlight reflection streaks across the glass panes.
    diag = np.sin((xx * 0.038 + yy * 0.022))
    glint = np.clip((diag - 0.42) / 0.58, 0.0, 1.0) ** 1.6 * (0.35 + 0.65 * (1.0 - ny))
    glint_col = np.array([248.0, 251.0, 252.0], dtype=np.float32)
    glass = glass * (1.0 - (0.48 * glint)[..., None]) + glint_col * (0.48 * glint)[..., None]

    # Soft watercolor granulation inside the glass wash.
    glass = glass * (0.95 + 0.09 * wash[..., None]) * tile_paper(h, w)
    return np.clip(glass, 0, 255)


def olive_palette_from_luma(luma: np.ndarray, light_grad: np.ndarray, wash: np.ndarray) -> np.ndarray:
    """Map luminance into natural daylight-shaded olive-moss watercolor doors."""
    xp = np.array([0.00, 0.18, 0.36, 0.50, 0.66, 0.84, 1.00], dtype=np.float32)
    rp = np.array([32.0, 52.0, 79.0, 101.0, 127.0, 170.0, 224.0], dtype=np.float32)
    gp = np.array([40.0, 64.0, 92.0, 114.0, 140.0, 180.0, 229.0], dtype=np.float32)
    bp = np.array([18.0, 29.0, 46.0, 63.0, 84.0, 126.0, 198.0], dtype=np.float32)

    # Natural upper-left sunlit warmth -> lower-right architectural shade + soft watercolor brushwork.
    lum = np.clip(luma + (light_grad - 0.5) * 0.14 + (wash - 0.5) * 0.09, 0.0, 1.0)
    r = np.interp(lum, xp, rp)
    g = np.interp(lum, xp, gp)
    b = np.interp(lum, xp, bp)
    return np.stack([r, g, b], axis=-1)


def render_qa_floral_crest(out_w: int, out_h: int) -> Image.Image:
    """Render an olive-and-pink watercolor floral oval crest with intertwined Q & A letters."""
    rng = random.Random(2027)
    W, H = 320, 240
    cx, cy = 160.0, 120.0
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        "<defs>",
        '<linearGradient id="ringFill" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#96a86e"/><stop offset="48%" stop-color="#697b42"/>'
        '<stop offset="100%" stop-color="#4e5e2d"/></linearGradient>',
        '<radialGradient id="ovalBg" cx="44%" cy="38%" r="65%">'
        '<stop offset="0%" stop-color="#fffef9"/><stop offset="78%" stop-color="#fbf7ec"/>'
        '<stop offset="100%" stop-color="#f2ead4"/></radialGradient>',
        '<linearGradient id="monoFill" x1="0.1" y1="0" x2="0.9" y2="1">'
        '<stop offset="0%" stop-color="#7c8e54"/><stop offset="50%" stop-color="#5d6e39"/>'
        '<stop offset="100%" stop-color="#455427"/></linearGradient>',
        '<radialGradient id="dahliaPet" cx="50%" cy="85%" r="80%">'
        '<stop offset="0%" stop-color="#c95c6c"/><stop offset="52%" stop-color="#e99aa6"/>'
        '<stop offset="100%" stop-color="#fae0e4"/></radialGradient>',
        '<linearGradient id="leafFill" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#9eb073"/><stop offset="60%" stop-color="#6e8046"/>'
        '<stop offset="100%" stop-color="#4a582b"/></linearGradient>',
        "</defs>",
    ]

    def leaf_svg(x: float, y: float, ang_deg: float, length: float, width: float) -> str:
        return (
            f'<g transform="translate({x:.1f} {y:.1f}) rotate({ang_deg:.1f})">'
            f'<path d="M0,0 C{width:.1f},{-length*0.32:.1f} {width*0.75:.1f},{-length*0.78:.1f} 0,{-length:.1f} '
            f'C{-width*0.75:.1f},{-length*0.78:.1f} {-width:.1f},{-length*0.32:.1f} 0,0Z" '
            f'fill="url(#leafFill)" stroke="#3e4b23" stroke-width="0.95"/>'
            f'<path d="M0,-2 Q{width*0.12:.1f},{-length*0.5:.1f} 0,{-length*0.86:.1f}" '
            f'fill="none" stroke="#3c4821" stroke-width="0.7" opacity="0.72"/>'
            "</g>"
        )

    def dahlia_svg(x: float, y: float, r: float, rot: float) -> str:
        out = [f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot:.1f})">']
        for ring_n, ring_r, pw, op in [(14, r, r * 0.28, 0.94), (10, r * 0.72, r * 0.22, 0.96)]:
            for i in range(ring_n):
                a = i * (360.0 / ring_n) + (12 if ring_n == 10 else 0) + rng.uniform(-4, 4)
                rl = ring_r * rng.uniform(0.90, 1.08)
                out.append(
                    f'<g transform="rotate({a:.1f})">'
                    f'<path d="M0,0 C{pw:.1f},{-rl*0.35:.1f} {pw*0.65:.1f},{-rl*0.85:.1f} 0,{-rl:.1f} '
                    f'C{-pw*0.65:.1f},{-rl*0.85:.1f} {-pw:.1f},{-rl*0.35:.1f} 0,0Z" '
                    f'fill="url(#dahliaPet)" stroke="#9e4857" stroke-width="0.65" opacity="{op}"/>'
                    f'<path d="M0,-2 L0,{-rl*0.82:.1f}" stroke="#b95666" stroke-width="0.55" opacity="0.55"/>'
                    "</g>"
                )
        out.append(f'<circle cx="0" cy="0" r="{r*0.24:.1f}" fill="#f1cf68" stroke="#b58d2e" stroke-width="0.7"/>')
        for k in range(7):
            a = k * 51.4
            dx, dy = r * 0.13 * math.cos(math.radians(a)), r * 0.13 * math.sin(math.radians(a))
            out.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="1.15" fill="#d3962e"/>')
        out.append("</g>")
        return "".join(out)

    def hydrangea_svg(x: float, y: float, r: float, palette: str = "pink") -> str:
        out = [f'<g transform="translate({x:.1f} {y:.1f})">']
        cols = (
            ["#f7d5da", "#e89da8", "#d67786", "#fbe9ec"]
            if palette == "pink"
            else ["#8da061", "#6d8045", "#566733", "#a4b678"]
        )
        stroke = "#9c4755" if palette == "pink" else "#3c4a22"
        count = 13 if palette == "pink" else 16
        for i in range(count):
            ang = i * 2.39996
            dist = r * 0.78 * math.sqrt((i + 0.5) / count)
            fx, fy = dist * math.cos(ang), dist * math.sin(ang)
            fr = r * (0.25 if palette == "pink" else 0.19) * rng.uniform(0.85, 1.15)
            col = cols[i % len(cols)]
            if palette == "pink":
                for p in range(4):
                    pa = p * 90 + rng.uniform(-12, 12)
                    px = fx + fr * 0.62 * math.cos(math.radians(pa))
                    py = fy + fr * 0.62 * math.sin(math.radians(pa))
                    out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{fr*0.62:.1f}" fill="{col}" stroke="{stroke}" stroke-width="0.5"/>')
                out.append(f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="1.0" fill="#e8c35d"/>')
            else:
                out.append(f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="{fr:.1f}" fill="{col}" stroke="{stroke}" stroke-width="0.55"/>')
                out.append(f'<circle cx="{fx-fr*0.25:.1f}" cy="{fy-fr*0.25:.1f}" r="{fr*0.32:.1f}" fill="#c6d49f" opacity="0.65"/>')
        out.append("</g>")
        return "".join(out)

    def bud_svg(x: float, y: float, ang_deg: float, s: float = 1.0) -> str:
        return (
            f'<g transform="translate({x:.1f} {y:.1f}) rotate({ang_deg:.1f}) scale({s:.2f})">'
            '<path d="M0,0 C4,-5 5,-12 0,-16 C-5,-12 -4,-5 0,0Z" fill="#ec9ca7" stroke="#9b4453" stroke-width="0.75"/>'
            '<path d="M0,0 C3,-3 4,-7 2,-9 M0,0 C-3,-3 -4,-7 -2,-9" fill="none" stroke="#4d5d2c" stroke-width="1.2"/>'
            "</g>"
        )

    for sign in (-1, 1):
        side_parts = []
        for lx, ly, ang, length, width in [
            (30, -82, -22, 27, 8.2),
            (60, -64, -56, 29, 8.8),
            (72, -32, -80, 32, 9.6),
            (74, -6, -96, 26, 8.2),
            (69, 26, -118, 28, 8.4),
            (58, 56, -138, 27, 8.2),
            (34, 80, -162, 24, 7.6),
        ]:
            side_parts.append(leaf_svg(cx + sign * lx, cy + ly, sign * ang, length, width))
        side_parts.append(hydrangea_svg(cx + sign * 64, cy - 6, 17.5, "olive"))
        side_parts.append(hydrangea_svg(cx + sign * 58, cy + 16, 13.0, "olive"))
        side_parts.append(bud_svg(cx + sign * 82, cy + 16, sign * -108, 1.05))
        side_parts.append(hydrangea_svg(cx + sign * 39, cy - 69, 15.5, "pink"))
        side_parts.append(dahlia_svg(cx + sign * 62, cy - 48, 21.5, sign * -18))
        side_parts.append(hydrangea_svg(cx + sign * 42, cy + 68, 14.5, "pink"))
        side_parts.append(dahlia_svg(cx + sign * 62, cy + 48, 19.5, sign * 24))
        parts.extend(side_parts)

    # Double-lined olive watercolor oval ring.
    parts.append(
        f'<ellipse cx="{cx}" cy="{cy}" rx="57" ry="70" fill="url(#ovalBg)" '
        'stroke="url(#ringFill)" stroke-width="6.8"/>'
    )
    parts.append(
        f'<ellipse cx="{cx}" cy="{cy}" rx="60.4" ry="73.4" fill="none" '
        'stroke="#3f4d24" stroke-width="1.15" opacity="0.88"/>'
    )
    parts.append(
        f'<ellipse cx="{cx}" cy="{cy}" rx="53.6" ry="66.6" fill="none" '
        'stroke="#3f4d24" stroke-width="1.05" opacity="0.82"/>'
    )
    parts.append(
        f'<path d="M{cx-44:.1f},{cy-45:.1f} A57,70 0 0,1 {cx+16:.1f},{cy-67:.1f}" '
        'fill="none" stroke="#c3d29b" stroke-width="1.5" stroke-linecap="round" opacity="0.55"/>'
    )

    # Intertwined Q (lush olive watercolor Didone serif) and A (delicate hairline French calligraphy, matching reference).
    parts.append(f'<g transform="translate({cx} {cy})">')
    # Airy hairline ascending stroke of calligraphic A weaving behind Q's lower-left curve.
    parts.append(
        '<path d="M-31,26 C-21,26 -14,13 -8,-4 L5,-36" '
        'fill="none" stroke="#6a7d43" stroke-width="1.65" stroke-linecap="round"/>'
    )
    # Lush watercolor Didone serif Q ring (high thick/thin contrast like the reference O).
    parts.append(
        '<path fill="url(#monoFill)" fill-rule="evenodd" stroke="#3f4e24" stroke-width="0.65" '
        'd="M-2,-31 C17,-31 30,-17 30,1 C30,19 17,33 -2,33 C-21,33 -33,19 -33,1 C-33,-17 -21,-31 -2,-31Z '
        'M-2,-28 C-12.5,-28 -20,-15 -20,1 C-20,17 -12.5,29.5 -2,29.5 C9,29.5 16.5,17 16.5,1 C16.5,-15 9,-28 -2,-28Z"/>'
    )
    # Graceful sweeping hairline Q tail curling right in copperplate style.
    parts.append(
        '<path d="M-10,23 C-1,19 9,25 18,33 C27,41 39,40 42,32 C44,26 39,20 32,22 C26,24 23,30 27,34" '
        'fill="none" stroke="#5b6d37" stroke-width="2.25" stroke-linecap="round"/>'
    )
    # Calligraphic hairline A apex flourish, sculpted downstroke, and delicate weaving crossbar.
    parts.append(
        '<path d="M-12,-32 C-6,-44 7,-45 9,-34 L19,18 C20,24 26,25 31,20" '
        'fill="none" stroke="#586a35" stroke-width="2.55" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    parts.append(
        '<path d="M-31,26 C-38,26 -40,20 -35,16 C-29,13 -22,19 -24,24" '
        'fill="none" stroke="#6a7d43" stroke-width="1.45" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M-22,4 C-11,-5 9,-7 28,1" '
        'fill="none" stroke="#fbf7ec" stroke-width="4.0" stroke-linecap="round" opacity="0.38"/>'
    )
    parts.append(
        '<path d="M-24,5 C-12,-4 9,-6 30,2 C35,4 38,0 36,-3" '
        'fill="none" stroke="#5b6d37" stroke-width="1.65" stroke-linecap="round"/>'
    )
    parts.append("</g>")
    parts.append("</svg>")

    png = resvg_py.svg_to_bytes("".join(parts), zoom=2.4)
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    return im.resize((out_w, out_h), Image.Resampling.LANCZOS)


def build() -> None:
    raw = np.asarray(Image.open(SRC).convert("RGB"), dtype=np.float32)
    src = raw[:, CROP_X0 : CROP_X0 + FW, :]  # 832 x 1222 x 3
    assert src.shape[:2] == (FH, FW), f"Expected {(FH, FW)} after crop, got {src.shape[:2]}"
    h, w, _ = src.shape

    r, g, b = src[..., 0], src[..., 1], src[..., 2]
    gray = 0.299 * r + 0.587 * g + 0.114 * b
    luma = gray / 255.0

    # Identify painted teal-green door pixels cleanly across the 3 door regions.
    in_any_door = np.zeros((h, w), dtype=bool)
    for x0, y0, x1, y1 in DOOR_BOXES:
        in_any_door[y0:y1, x0:x1] = True

    teal_strength = np.clip((g - r - 5.0) / 26.0, 0.0, 1.0)
    dark_in_door = np.clip((118.0 - gray) / 52.0, 0.0, 1.0)
    # Olive weight: 1 for painted teal metal/wood & crisp door ironwork ink, 0 for glass & wall.
    olive_w = np.where(in_any_door, np.maximum(teal_strength, dark_in_door * 0.96), 0.0)

    # Smooth painterly wash variation for the olive doors.
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rng = np.random.default_rng(19122027)
    door_wash = smooth_noise(rng, h, w, 12, 18, blur=8)
    door_light = np.clip(1.0 - 0.55 * (xx / w) - 0.45 * (yy / h), 0.0, 1.0)
    olive_rgb = olive_palette_from_luma(luma, door_light, door_wash) * tile_paper(h, w)

    # 1. Natural upper-left morning daylight & architectural watercolor shadows on the house facade.
    facade_bg = paint_natural_daylight_wall(h, w, gray, in_any_door)
    ink_alpha = np.clip((244.0 - gray) / 188.0, 0.0, 1.0) ** 0.92

    # Cleanly remove the old winged stone cartouche above the center arch for the Q & A floral oval crest.
    old_wings = (xx >= 438) & (xx <= 784) & (yy >= 53) & (yy <= 156)
    old_medallion = (((xx - SEAM_X) / 82.0) ** 2 + ((yy - 115.0) / 58.0) ** 2) <= 1.0
    erase_mask = np.where(old_wings | old_medallion, 1.0, 0.0).astype(np.float32)
    erase_soft = np.asarray(
        Image.fromarray((erase_mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)),
        dtype=np.float32,
    ) / 255.0
    ink_alpha = ink_alpha * (1.0 - erase_soft)
    # Keep the natural cornice overhang shadow intact across the top of the erased cartouche zone.
    clean_wall = paint_natural_surround(h, w, seed=20271221)
    cornice_sh = 0.34 * np.clip((yy - 49.0) / 4.0, 0.0, 1.0) * np.clip((86.0 - yy) / 30.0, 0.0, 1.0)
    clean_wall = clean_wall * (1.0 - cornice_sh[..., None]) + np.array([191.0, 199.0, 207.0], dtype=np.float32) * cornice_sh[..., None]
    facade_bg = facade_bg * (1.0 - erase_soft[..., None]) + clean_wall * erase_soft[..., None]

    ink_col = np.array([82.0, 74.0, 62.0], dtype=np.float32)  # natural warm sepia-charcoal architectural ink
    facade_rgb = facade_bg * (1.0 - ink_alpha[..., None]) + ink_col * ink_alpha[..., None]

    # 2. Natural daylight house window glass (morning sky reflection + cool shaded interior depth).
    glass_rgb = paint_window_glass(h, w)

    in_side_win = np.zeros((h, w), dtype=bool)
    for x0, y0, x1, y1 in SIDE_WINDOWS:
        in_side_win[y0:y1, x0:x1] = True

    side_glass_mask = in_side_win & (olive_w < 0.45) & (gray > 125.0)
    facade_rgb = np.where(side_glass_mask[..., None], glass_rgb, facade_rgb)

    combined_rgb = facade_rgb * (1.0 - olive_w[..., None]) + olive_rgb * olive_w[..., None]
    combined_rgb = np.clip(combined_rgb, 0, 255)

    # 3. Build exact masks for the center doorway opening, fanlight glass, and swinging leaves.
    ty = transom_y(xx)
    ay = arch_top_y(xx)
    in_center_x = (xx >= DOOR_L) & (xx < DOOR_R)
    in_swing_hole = in_center_x & (yy >= ty) & (yy < DOOR_BOT)
    in_fanlight = in_center_x & (yy >= ay + 6.0) & (yy < ty - 2.0)

    center_glass_alpha = np.clip((olive_w - 0.14) / 0.34, 0.0, 1.0)
    center_glass_alpha = np.where(yy >= 608, 1.0, center_glass_alpha)

    # --- Export frame.webp ---
    # Softly feather outer 26px to alpha=0 so the facade blends organically onto the sunlit wall-bg.webp.
    frame_alpha = np.ones((h, w), dtype=np.float32)
    frame_alpha = np.where(in_swing_hole, 0.0, frame_alpha)
    frame_alpha = np.where(in_fanlight, center_glass_alpha, frame_alpha)

    top_fade = np.clip(yy / 26.0, 0.0, 1.0)
    side_fade = np.clip(np.minimum(xx, (w - 1) - xx) / 30.0, 0.0, 1.0)
    bot_fade = np.clip(((h - 1) - yy) / 20.0, 0.0, 1.0)
    frame_alpha *= top_fade * side_fade * bot_fade

    frame_rgba = np.dstack([combined_rgb, np.clip(frame_alpha * 255.0, 0, 255)]).astype(np.uint8)
    scale = 1.25
    fw_out, fh_out = round(w * scale), round(h * scale)
    frame_im = Image.fromarray(frame_rgba, mode="RGBA").resize((fw_out, fh_out), Image.Resampling.LANCZOS)

    # Composite the high-DPI olive & pink floral Q & A oval crest nestled cleanly between the cornice and main gate arch.
    crest_w, crest_h = round(210 * scale), round(158 * scale)
    crest_im = render_qa_floral_crest(crest_w, crest_h)
    crest_x = round(SEAM_X * scale - crest_w / 2)
    crest_y = round(117 * scale - crest_h / 2)
    frame_im.alpha_composite(crest_im, (crest_x, crest_y))

    frame_im.save(OUT / "frame.webp", "WEBP", quality=88, method=6)

    # --- Export wall-bg.webp (clean sunlit ivory-limestone watercolor surround behind the facade) ---
    wall_arr = paint_natural_surround(960, 1440, seed=19122028).astype(np.uint8)
    Image.fromarray(wall_arr, mode="RGB").save(OUT / "wall-bg.webp", "WEBP", quality=84, method=6)

    # --- Export door-left.webp and door-right.webp ---
    for name, x0, x1 in [
        ("door-left.webp", DOOR_L, SEAM_X),
        ("door-right.webp", SEAM_X, DOOR_R),
    ]:
        sub_rgb = combined_rgb[LEAF_TOP:DOOR_BOT, x0:x1, :]
        sub_xx = xx[LEAF_TOP:DOOR_BOT, x0:x1]
        sub_yy = yy[LEAF_TOP:DOOR_BOT, x0:x1]
        sub_ty = transom_y(sub_xx)
        # Smooth 1.5px anti-aliased top edge following the underside of the transom bar.
        top_mask = np.clip((sub_yy - (sub_ty - 1.0)) / 1.5, 0.0, 1.0)
        leaf_a = center_glass_alpha[LEAF_TOP:DOOR_BOT, x0:x1] * top_mask
        # Keep the beaded hinge stile, beaded meeting stile, and bottom rail 100% solid olive.
        lw = x1 - x0
        lx = np.arange(lw)[None, :]
        frame_rail = (lx < 13) | (lx >= lw - 13) | (sub_yy >= DOOR_BOT - 8)
        leaf_a = np.where(frame_rail & (top_mask > 0.5), 1.0, leaf_a)

        leaf_rgba = np.dstack([sub_rgb, np.clip(leaf_a * 255.0, 0, 255)]).astype(np.uint8)
        lw_out, lh_out = round(lw * scale), round((DOOR_BOT - LEAF_TOP) * scale)
        leaf_im = Image.fromarray(leaf_rgba, mode="RGBA").resize((lw_out, lh_out), Image.Resampling.LANCZOS)
        leaf_im.save(OUT / name, "WEBP", quality=88, method=6)

    for fname in ("frame.webp", "door-left.webp", "door-right.webp", "wall-bg.webp"):
        p = OUT / fname
        im = Image.open(p)
        print(f"assets/art/{fname}  {im.width}x{im.height}  {p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    build()
