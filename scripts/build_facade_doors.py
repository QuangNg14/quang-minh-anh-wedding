"""Build the responsive 3-door Hanoi architectural facade in olive green and bright blush watercolor.

Reads the source architectural elevation from _private/originals/opera-doors.jpg,
centers the main arched doorway on the canvas midpoint, recolors the doors to the
site's olive-moss palette, paints a bright sunlit blush-pink watercolor wash across
the architectural facade, and exports:
  - assets/art/frame.webp       (3-door facade with open center doorway & transparent fanlight glass)
  - assets/art/door-left.webp   (left swinging wrought-iron & paneled olive door leaf)
  - assets/art/door-right.webp  (right swinging wrought-iron & paneled olive door leaf)

Usage: python scripts/build_facade_doors.py
"""
from pathlib import Path
import math

import numpy as np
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
WALL_RGB = np.array([247.0, 226.0, 232.0], dtype=np.float32)  # matches --intro-wall (#f7e2e8)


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


def paint_blush_watercolor(h: int, w: int) -> np.ndarray:
    """Paint a bright, luminous blush-pink watercolor wash for the architectural facade."""
    rng = np.random.default_rng(20271219)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h

    # Multi-scale pigment clouds for authentic hand-painted watercolor washes & blooms.
    n_broad = smooth_noise(rng, h, w, 5, 8, blur=24)
    n_bloom = smooth_noise(rng, h, w, 9, 14, blur=14)
    n_mid = smooth_noise(rng, h, w, 18, 26, blur=6.5)
    n_fine = smooth_noise(rng, h, w, 46, 68, blur=1.8)

    # Organic watercolor wet-edge rings where pigment settles along wash edges.
    gy, gx = np.gradient(n_bloom)
    wet_edge = np.clip(np.hypot(gx, gy) * 78.0, 0.0, 1.0)
    gy2, gx2 = np.gradient(n_mid)
    granulation = np.clip(np.hypot(gx2, gy2) * 42.0, 0.0, 1.0)

    # Luminous sunlit blush-ivory paper base (#fef5f7) with radiant center-arch glow.
    center_glow = np.exp(-(((nx - 0.50) / 0.30) ** 2 + ((ny - 0.25) / 0.30) ** 2))
    side_lift = np.exp(-(((nx - 0.19) / 0.16) ** 2 + ((ny - 0.38) / 0.26) ** 2)) + \
                np.exp(-(((nx - 0.81) / 0.16) ** 2 + ((ny - 0.38) / 0.26) ** 2))

    img = np.zeros((h, w, 3), dtype=np.float32)
    img[..., 0] = 253.0
    img[..., 1] = 242.0
    img[..., 2] = 245.0

    # Layer 1: bright rose-petal pink wash (#f5cedb) echoing the top blush of the site's palette.
    pink_mask = np.clip(0.38 + 0.48 * n_broad + 0.18 * n_bloom - 0.28 * center_glow - 0.10 * side_lift, 0.10, 0.90)
    pink = np.array([245.0, 204.0, 218.0], dtype=np.float32)
    img = img * (1.0 - pink_mask[..., None]) + pink * pink_mask[..., None]

    # Layer 2: warm sunlit peach-blush & champagne watercolor blooms (#fde4dc) for radiance.
    peach_mask = np.clip(0.42 * center_glow + 0.30 * (1.0 - n_broad) * (0.4 + 0.6 * n_bloom), 0.0, 0.62)
    peach = np.array([253.0, 232.0, 224.0], dtype=np.float32)
    img = img * (1.0 - peach_mask[..., None]) + peach * peach_mask[..., None]

    # Layer 3: translucent rosy-pink watercolor blooms & wet edges (#ebadc1) for clear brush character.
    bloom_mask = np.clip(
        0.26 * np.maximum(0.0, n_bloom - 0.42) * 1.9
        + 0.16 * wet_edge
        + 0.09 * granulation
        + 0.07 * n_fine,
        0.0,
        0.44,
    )
    rose_bloom = np.array([235.0, 174.0, 195.0], dtype=np.float32)
    img = img * (1.0 - bloom_mask[..., None]) + rose_bloom * bloom_mask[..., None]

    # Layer 4: bright creamy-pink highlight puddles so the watercolor feels fresh and airy.
    light_puddle = np.clip(np.maximum(0.0, 0.38 - n_mid) * 1.6 + 0.22 * center_glow, 0.0, 0.46)
    cream_blush = np.array([255.0, 246.0, 248.0], dtype=np.float32)
    img = img * (1.0 - light_puddle[..., None]) + cream_blush * light_puddle[..., None]

    # Architectural sunlit watercolor washes beneath upper cornice, lintels, and step risers.
    shadow_bands = (
        0.18 * np.exp(-((ny - 0.27) / 0.055) ** 2) * (1.0 - 0.55 * center_glow)
        + 0.13 * np.exp(-((ny - 0.07) / 0.055) ** 2)
        + 0.14 * np.exp(-((ny - 0.90) / 0.024) ** 2)
    )
    shadow_col = np.array([228.0, 180.0, 196.0], dtype=np.float32)
    img = img * (1.0 - shadow_bands[..., None]) + shadow_col * shadow_bands[..., None]

    # Warm sunlit blush-ivory wash on the foreground steps.
    step_t = np.clip((ny - 0.90) / 0.10, 0.0, 1.0)
    step_col = np.array([250.0, 236.0, 240.0], dtype=np.float32)
    img = img * (1.0 - 0.50 * step_t[..., None]) + step_col * (0.50 * step_t[..., None])

    # Soft cold-press watercolor paper grain.
    img *= tile_paper(h, w)
    return np.clip(img, 0, 255)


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

    # 1. Bright blush-pink watercolor facade with warm rose-umber architectural ink lines.
    facade_bg = paint_blush_watercolor(h, w)
    # Crisp architectural linework extracted from the white-ground elevation.
    ink_alpha = np.clip((244.0 - gray) / 188.0, 0.0, 1.0) ** 0.92
    # Warm rose-taupe architectural ink (#5c444a) that harmonizes with blush pink and olive.
    ink_col = np.array([90.0, 66.0, 72.0], dtype=np.float32)
    facade_rgb = facade_bg * (1.0 - ink_alpha[..., None]) + ink_col * ink_alpha[..., None]

    # 2. Luminous blush-champagne frosted glass for the two flanking side doors
    #    (also fixes the unshaded bright patch in the left side door's upper panes).
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    sheen = 0.5 + 0.5 * np.sin((xx * 0.025 + yy * 0.018))
    glass_rgb = np.zeros((h, w, 3), dtype=np.float32)
    glass_rgb[..., 0] = 249.0 + 4.0 * sheen
    glass_rgb[..., 1] = 238.0 + 5.0 * sheen
    glass_rgb[..., 2] = 240.0 + 4.0 * sheen
    glass_rgb *= tile_paper(h, w)

    in_side_win = np.zeros((h, w), dtype=bool)
    for x0, y0, x1, y1 in SIDE_WINDOWS:
        in_side_win[y0:y1, x0:x1] = True

    # Replace neutral gray/white pane interiors in side doors with unified warm blush glass.
    side_glass_mask = in_side_win & (olive_w < 0.45) & (gray > 125.0)
    # Soften boundary between olive ironwork and glass.
    facade_rgb = np.where(side_glass_mask[..., None], glass_rgb, facade_rgb)

    # Composite olive-green doors onto the blush watercolor facade.
    combined_rgb = facade_rgb * (1.0 - olive_w[..., None]) + olive_rgb * olive_w[..., None]
    combined_rgb = np.clip(combined_rgb, 0, 255)

    # 3. Build exact masks for the center doorway opening, fanlight glass, and swinging leaves.
    ty = transom_y(xx)
    ay = arch_top_y(xx)
    in_center_x = (xx >= DOOR_L) & (xx < DOOR_R)
    in_swing_hole = in_center_x & (yy >= ty) & (yy < DOOR_BOT)
    in_fanlight = in_center_x & (yy >= ay + 6.0) & (yy < ty - 2.0)

    # Inside the center doorway & fanlight, compute glass transparency so wrought-iron filigree
    # opens onto the warm glow (closed) and the watercolor fountain portrait (opening).
    center_glass_alpha = np.clip((olive_w - 0.14) / 0.34, 0.0, 1.0)
    # Keep solid lower kick-panels (y >= 608) 100% opaque olive wood/metal.
    center_glass_alpha = np.where(yy >= 608, 1.0, center_glass_alpha)

    # --- Export frame.webp ---
    frame_alpha = np.ones((h, w), dtype=np.float32)
    # Cut out the center swinging doorway cleanly.
    frame_alpha = np.where(in_swing_hole, 0.0, frame_alpha)
    # Make fanlight glass panes transparent while keeping the olive radial scrollwork opaque.
    frame_alpha = np.where(in_fanlight, center_glass_alpha, frame_alpha)

    # Blend the outermost perimeter smoothly into opaque --intro-wall (#f7e2e8) so there is
    # zero seam against the viewport surround and zero bleed-through of <main> around the edges.
    top_blend = np.clip(yy / 22.0, 0.0, 1.0)
    side_blend = np.clip(np.minimum(xx, (w - 1) - xx) / 26.0, 0.0, 1.0)
    bot_blend = np.clip(((h - 1) - yy) / 16.0, 0.0, 1.0)
    edge_blend = top_blend * side_blend * bot_blend
    frame_rgb = WALL_RGB * (1.0 - edge_blend[..., None]) + combined_rgb * edge_blend[..., None]

    frame_rgba = np.dstack([frame_rgb, np.clip(frame_alpha * 255.0, 0, 255)]).astype(np.uint8)
    # Upscale 1.25x for crisp Retina rendering while keeping file size lightweight.
    scale = 1.25
    fw_out, fh_out = round(w * scale), round(h * scale)
    frame_im = Image.fromarray(frame_rgba, mode="RGBA").resize((fw_out, fh_out), Image.Resampling.LANCZOS)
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
