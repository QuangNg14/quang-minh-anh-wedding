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
WALL_RGB = np.array([246.0, 240.0, 222.0], dtype=np.float32)  # matches --intro-wall (#f6f0de)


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


def paint_yellow_watercolor(h: int, w: int) -> np.ndarray:
    """Paint a bright, harmonious pale-yellow French limestone watercolor wash."""
    rng = np.random.default_rng(20271219)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h

    n_broad = smooth_noise(rng, h, w, 5, 8, blur=24)
    n_bloom = smooth_noise(rng, h, w, 9, 14, blur=14)
    n_mid = smooth_noise(rng, h, w, 18, 26, blur=6.5)
    n_fine = smooth_noise(rng, h, w, 46, 68, blur=1.8)

    gy, gx = np.gradient(n_bloom)
    wet_edge = np.clip(np.hypot(gx, gy) * 76.0, 0.0, 1.0)
    gy2, gx2 = np.gradient(n_mid)
    granulation = np.clip(np.hypot(gx2, gy2) * 40.0, 0.0, 1.0)

    center_glow = np.exp(-(((nx - 0.50) / 0.31) ** 2 + ((ny - 0.24) / 0.30) ** 2))
    side_lift = (
        np.exp(-(((nx - 0.19) / 0.16) ** 2 + ((ny - 0.38) / 0.26) ** 2))
        + np.exp(-(((nx - 0.81) / 0.16) ** 2 + ((ny - 0.38) / 0.26) ** 2))
    )

    # Sunlit warm cream-ivory cotton paper base (#fcf8eb).
    img = np.zeros((h, w, 3), dtype=np.float32)
    img[..., 0] = 252.0
    img[..., 1] = 248.0
    img[..., 2] = 235.0

    # Layer 1: harmonious pale buttercream-yellow watercolor wash (#f3e5be).
    butter_mask = np.clip(0.38 + 0.46 * n_broad + 0.18 * n_bloom - 0.24 * center_glow - 0.10 * side_lift, 0.12, 0.90)
    butter = np.array([243.0, 229.0, 190.0], dtype=np.float32)
    img = img * (1.0 - butter_mask[..., None]) + butter * butter_mask[..., None]

    # Layer 2: warm sunlit honey-cream glow (#fbf2d2) around the center arch and upper stone.
    sun_mask = np.clip(0.42 * center_glow + 0.28 * (1.0 - n_broad) * (0.4 + 0.6 * n_bloom), 0.0, 0.62)
    sunlit = np.array([251.0, 242.0, 210.0], dtype=np.float32)
    img = img * (1.0 - sun_mask[..., None]) + sunlit * sun_mask[..., None]

    # Layer 3: warm French-limestone / soft ochre watercolor pooling & wet edges (#dfd0a8).
    pool_mask = np.clip(
        0.24 * np.maximum(0.0, n_bloom - 0.43) * 1.9
        + 0.15 * wet_edge
        + 0.09 * granulation
        + 0.07 * n_fine,
        0.0,
        0.40,
    )
    limestone = np.array([223.0, 208.0, 168.0], dtype=np.float32)
    img = img * (1.0 - pool_mask[..., None]) + limestone * pool_mask[..., None]

    # Layer 4: bright airy cream highlights (#fffdf4) so the watercolor stays bright and fresh.
    light_puddle = np.clip(np.maximum(0.0, 0.36 - n_mid) * 1.5 + 0.20 * center_glow, 0.0, 0.42)
    cream = np.array([255.0, 253.0, 244.0], dtype=np.float32)
    img = img * (1.0 - light_puddle[..., None]) + cream * light_puddle[..., None]

    # Subtle architectural watercolor shadow washes under cornice, lintels, and step risers.
    shadow_bands = (
        0.17 * np.exp(-((ny - 0.27) / 0.055) ** 2) * (1.0 - 0.55 * center_glow)
        + 0.12 * np.exp(-((ny - 0.07) / 0.055) ** 2)
        + 0.14 * np.exp(-((ny - 0.90) / 0.024) ** 2)
    )
    shadow_col = np.array([213.0, 198.0, 165.0], dtype=np.float32)
    img = img * (1.0 - shadow_bands[..., None]) + shadow_col * shadow_bands[..., None]

    step_t = np.clip((ny - 0.90) / 0.10, 0.0, 1.0)
    step_col = np.array([244.0, 237.0, 217.0], dtype=np.float32)
    img = img * (1.0 - 0.48 * step_t[..., None]) + step_col * (0.48 * step_t[..., None])

    img *= tile_paper(h, w)
    return np.clip(img, 0, 255)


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

    # Intertwined Q (bold watercolor serif) and A (flowing calligraphic script).
    parts.append(f'<g transform="translate({cx} {cy})">')
    parts.append(
        '<path d="M-33,27 C-24,27 -17,15 -10,-2 L6,-36" '
        'fill="none" stroke="#62753d" stroke-width="2.1" stroke-linecap="round"/>'
    )
    parts.append(
        '<path fill="url(#monoFill)" fill-rule="evenodd" stroke="#3d4b23" stroke-width="0.7" '
        'd="M-3,-30 C16,-30 29,-16 29,1 C29,19 16,32 -3,32 C-22,32 -34,19 -34,1 C-34,-16 -22,-30 -3,-30Z '
        'M-3,-25.5 C-14,-25.5 -22,-14 -22,1 C-22,16 -14,27.5 -3,27.5 C9,27.5 17,16 17,1 C17,-14 9,-25.5 -3,-25.5Z"/>'
    )
    parts.append(
        '<path d="M-11,22 C-2,17 8,24 17,33 C25,40 35,41 40,34 C43,29 39,23 33,24" '
        'fill="none" stroke="url(#monoFill)" stroke-width="3.2" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M-11,22 C-2,17 8,24 17,33 C25,40 35,41 40,34" '
        'fill="none" stroke="#3d4b23" stroke-width="0.75" opacity="0.65"/>'
    )
    parts.append(
        '<path d="M-6,-38 C-1,-45 9,-44 10,-35 L21,20 C22,25 27,26 31,21" '
        'fill="none" stroke="#536531" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    parts.append(
        '<path d="M-6,-38 C-1,-45 9,-44 10,-35 L21,20 C22,25 27,26 31,21" '
        'fill="none" stroke="#8da064" stroke-width="1.0" stroke-linecap="round" opacity="0.65"/>'
    )
    parts.append(
        '<path d="M-33,27 C-39,27 -41,21 -36,18 C-30,15 -23,20 -25,25" '
        'fill="none" stroke="#62753d" stroke-width="1.75" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M-20,5 C-10,-4 8,-6 27,1" '
        'fill="none" stroke="#fbf7ec" stroke-width="4.4" stroke-linecap="round" opacity="0.34"/>'
    )
    parts.append(
        '<path d="M-21,6 C-11,-3 8,-5 29,2 C34,4 36,1 35,-2" '
        'fill="none" stroke="#536531" stroke-width="2.15" stroke-linecap="round"/>'
    )
    parts.append("</g>")
    parts.append("</svg>")

    png = resvg_py.svg_to_bytes("".join(parts), zoom=2.4)
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    return im.resize((out_w, out_h), Image.Resampling.LANCZOS)


def olive_palette_from_luma(luma: np.ndarray, wash: np.ndarray) -> np.ndarray:
    """Map grayscale luminance (0..1) into the site's olive-moss green watercolor ramp."""
    # Stops tuned so midtone matches #5f6b3a / #647045 sampled from the current doors.
    xp = np.array([0.00, 0.18, 0.36, 0.50, 0.66, 0.84, 1.00], dtype=np.float32)
    rp = np.array([34.0, 56.0, 82.0, 102.0, 126.0, 168.0, 224.0], dtype=np.float32)
    gp = np.array([42.0, 66.0, 94.0, 114.0, 138.0, 178.0, 228.0], dtype=np.float32)
    bp = np.array([18.0, 30.0, 48.0, 64.0, 84.0, 126.0, 198.0], dtype=np.float32)

    lum = np.clip(luma + (wash - 0.5) * 0.075, 0.0, 1.0)
    r = np.interp(lum, xp, rp)
    g = np.interp(lum, xp, gp)
    b = np.interp(lum, xp, bp)
    return np.stack([r, g, b], axis=-1)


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
    rng = np.random.default_rng(19122027)
    door_wash = smooth_noise(rng, h, w, 12, 18, blur=6)
    olive_rgb = olive_palette_from_luma(luma, door_wash) * tile_paper(h, w)

    # 1. Bright harmonious pale-yellow limestone watercolor facade + warm sepia-olive ink lines.
    facade_bg = paint_yellow_watercolor(h, w)
    ink_alpha = np.clip((244.0 - gray) / 188.0, 0.0, 1.0) ** 0.92

    # Cleanly remove the old winged stone cartouche above the center arch for the Q & A floral oval crest.
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    old_wings = (xx >= 438) & (xx <= 784) & (yy >= 53) & (yy <= 156)
    old_medallion = (((xx - SEAM_X) / 82.0) ** 2 + ((yy - 115.0) / 58.0) ** 2) <= 1.0
    erase_mask = np.where(old_wings | old_medallion, 1.0, 0.0).astype(np.float32)
    erase_soft = np.asarray(
        Image.fromarray((erase_mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)),
        dtype=np.float32,
    ) / 255.0
    ink_alpha = ink_alpha * (1.0 - erase_soft)

    ink_col = np.array([86.0, 74.0, 56.0], dtype=np.float32)
    facade_rgb = facade_bg * (1.0 - ink_alpha[..., None]) + ink_col * ink_alpha[..., None]

    # 2. Luminous sunlit cream-ivory frosted glass for the two flanking side doors.
    sheen = 0.5 + 0.5 * np.sin((xx * 0.025 + yy * 0.018))
    glass_rgb = np.zeros((h, w, 3), dtype=np.float32)
    glass_rgb[..., 0] = 250.0 + 4.0 * sheen
    glass_rgb[..., 1] = 246.0 + 4.0 * sheen
    glass_rgb[..., 2] = 232.0 + 5.0 * sheen
    glass_rgb *= tile_paper(h, w)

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
    frame_alpha = np.ones((h, w), dtype=np.float32)
    frame_alpha = np.where(in_swing_hole, 0.0, frame_alpha)
    frame_alpha = np.where(in_fanlight, center_glass_alpha, frame_alpha)

    top_blend = np.clip(yy / 22.0, 0.0, 1.0)
    side_blend = np.clip(np.minimum(xx, (w - 1) - xx) / 26.0, 0.0, 1.0)
    bot_blend = np.clip(((h - 1) - yy) / 16.0, 0.0, 1.0)
    edge_blend = top_blend * side_blend * bot_blend
    frame_rgb = WALL_RGB * (1.0 - edge_blend[..., None]) + combined_rgb * edge_blend[..., None]

    frame_rgba = np.dstack([frame_rgb, np.clip(frame_alpha * 255.0, 0, 255)]).astype(np.uint8)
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

    for fname in ("frame.webp", "door-left.webp", "door-right.webp"):
        p = OUT / fname
        im = Image.open(p)
        print(f"assets/art/{fname}  {im.width}x{im.height}  {p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    build()
