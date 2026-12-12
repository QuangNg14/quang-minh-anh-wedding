"""Build the full-bleed 3-door watercolor villa facade from the supplied painting.

Reads _private/originals/heic-design.png (converted from the user's HEIC painting),
trims the outer pale-blue sky margins on left and right, seamlessly extends the
rusticated cream-stone side piers so wide screens show a true full-bleed 3-door
facade with zero left/right margins, replaces only the interior A & B letters
inside the hand-painted oval floral crest with intertwined Q & A in matching
burgundy watercolor ink, and exports:
  - assets/art/frame.webp       (full-bleed 3-door facade with open center doorway & fanlight glass)
  - assets/art/door-left.webp   (left swinging wrought-iron & paneled olive door leaf)
  - assets/art/door-right.webp  (right swinging wrought-iron & paneled olive door leaf)
  - assets/art/wall-bg.webp     (matching sky-to-stone watercolor fallback surround)

Usage: python scripts/build_facade_doors.py
"""
from pathlib import Path
import io
import math

import numpy as np
import resvg_py
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_private" / "originals" / "heic-design.png"
PAPER = ROOT / "assets" / "art" / "paper.webp"
OUT = ROOT / "assets" / "art"

# Source crop of heic-design.png (1454x970): removes outer sky margins (x=0..159 and x=1312..1453)
# and trims excess top sky (y=0..31) while centering the center door seam (orig x=736) at exact 50%.
SRC_X0, SRC_X1 = 160, 1312  # width = 1152
SRC_Y0, SRC_Y1 = 32, 970    # height = 938
EXT = 260                   # seamless rusticated stone wing extension on each side
FW = (SRC_X1 - SRC_X0) + 2 * EXT  # 1672 (aspect 1.7825 -> full-bleed 16:9 desktop with zero L/R margin)
FH = SRC_Y1 - SRC_Y0              # 938

# Center doorway bounds in final 1672x938 canvas coordinates.
DOOR_L = (598 - SRC_X0) + EXT   # 698  (41.746%)
SEAM_X = (736 - SRC_X0) + EXT   # 836  (50.000% exact)
DOOR_R = (869 - SRC_X0) + EXT   # 969  (57.955%)
ARCH_TOP = 344 - SRC_Y0         # 312  (33.262%)
LEAF_TOP = 461 - SRC_Y0         # 429  (45.736%)
DOOR_BOT = 856 - SRC_Y0         # 824  (87.846%)
KICK_TOP = 730 - SRC_Y0         # 698

# Exact inner cream oval of the hand-painted floral medallion (orig cx=728, cy=204, rx=36.5, ry=42.5).
OVAL_CX = (728 - SRC_X0) + EXT  # 828
OVAL_CY = 204 - SRC_Y0          # 172
OVAL_RX = 36.5
OVAL_RY = 42.5


def transom_y(x: np.ndarray) -> np.ndarray:
    """Curved transom bar separating the fixed semicircular fanlight from the swinging double doors."""
    cx = (DOOR_L + DOOR_R) / 2.0
    half = (DOOR_R - DOOR_L) / 2.0
    t = np.clip((x - cx) / half, -1.0, 1.0)
    return (463.0 - SRC_Y0) + 28.0 * (t * t)


def arch_top_y(x: np.ndarray) -> np.ndarray:
    """Semicircular arch crown of the center doorway."""
    cx = (DOOR_L + DOOR_R) / 2.0
    rx = (DOOR_R - DOOR_L) / 2.0
    ry = 136.0
    t = np.clip((x - cx) / rx, -1.0, 1.0)
    return (ARCH_TOP + ry) - ry * np.sqrt(np.maximum(0.0, 1.0 - t * t))


def tile_paper(h: int, w: int) -> np.ndarray:
    tile = np.asarray(Image.open(PAPER).convert("RGB"), dtype=np.float32) / 255.0
    th, tw, _ = tile.shape
    tiled = np.tile(tile, (math.ceil(h / th), math.ceil(w / tw), 1))[:h, :w, :]
    return 0.96 + 0.04 * ((tiled - tiled.min()) / max(1e-5, tiled.max() - tiled.min()))


def extend_stone_wing(strip: np.ndarray, target_w: int, side: str) -> np.ndarray:
    """Seamlessly extend the outer rusticated cream-stone pier, cornice, and steps by mirroring with soft crossfade."""
    h, sw, _ = strip.shape
    out = np.zeros((h, target_w, 3), dtype=np.float32)
    # Build mirrored tiles starting from the inner seam outward.
    blend = 14
    cur = strip[:, ::-1, :] if side == "left" else strip[:, ::-1, :]
    if side == "left":
        # Fill right-to-left from x=target_w down to 0.
        pos = target_w
        flip = True
        while pos > 0:
            tile = strip[:, ::-1, :] if flip else strip
            take = min(sw, pos)
            seg = tile[:, sw - take :, :]
            if pos < target_w and take >= blend:
                t = np.linspace(0.0, 1.0, blend, dtype=np.float32)[None, :, None]
                # Crossfade seam at pos
                out[:, pos - blend : pos, :] = out[:, pos - blend : pos, :] * t + seg[:, -blend:, :] * (1.0 - t)
                if take > blend:
                    out[:, pos - take : pos - blend, :] = seg[:, :-blend, :]
            else:
                out[:, pos - take : pos, :] = seg
            pos -= take - (blend if pos > take else 0)
            flip = not flip
    else:
        pos = 0
        flip = True
        while pos < target_w:
            tile = strip[:, ::-1, :] if flip else strip
            take = min(sw, target_w - pos)
            seg = tile[:, :take, :]
            if pos > 0 and take >= blend:
                t = np.linspace(0.0, 1.0, blend, dtype=np.float32)[None, :, None]
                out[:, pos : pos + blend, :] = out[:, pos : pos + blend, :] * (1.0 - t) + seg[:, :blend, :] * t
                if take > blend:
                    out[:, pos + blend : pos + take, :] = seg[:, blend:, :]
            else:
                out[:, pos : pos + take, :] = seg
            pos += take - (blend if pos + take < target_w else 0)
            flip = not flip
    return out


def render_qa_monogram(w: int, h: int) -> Image.Image:
    """Render unmistakably legible, intertwined burgundy Q & A monogram matching the painting's ink (#7a332b)."""
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="120" height="140" viewBox="-60 -70 120 140">
      <defs>
        <linearGradient id="burg" x1="0.1" y1="0" x2="0.9" y2="1">
          <stop offset="0%" stop-color="#8b3b34"/>
          <stop offset="50%" stop-color="#6d2727"/>
          <stop offset="100%" stop-color="#511920"/>
        </linearGradient>
      </defs>
      <!-- Stately serif Q positioned slightly upper-left with clear round bowl & classic tail -->
      <g transform="translate(-7 -5)">
        <path fill="url(#burg)" fill-rule="evenodd" stroke="#4c171d" stroke-width="0.6"
              d="M0,-28 C16,-28 27,-16 27,0 C27,16 16,28 0,28 C-16,28 -27,16 -27,0 C-27,-16 -16,-28 0,-28Z
                 M0,-23.5 C-10,-23.5 -16.5,-13 -16.5,0 C-16.5,13 -10,23.5 0,23.5 C10,23.5 16.5,13 16.5,0 C16.5,-13 10,-23.5 0,-23.5Z"/>
        <path d="M-2,17 C5,17 11,23 17,30 C22,35 29,35 33,31"
              fill="none" stroke="url(#burg)" stroke-width="4.2" stroke-linecap="round"/>
      </g>
      <!-- Crisp classical serif/calligraphic A interlocked lower-right with subtle cream weave halo -->
      <g transform="translate(9 8)">
        <path d="M-22,28 L2,-28 L24,28 M-13,9 L15,9"
              fill="none" stroke="#f7f3f0" stroke-width="7.2" stroke-linecap="round" stroke-linejoin="round" opacity="0.65"/>
        <!-- Thin ascending left leg -->
        <path d="M-22,28 L2,-28" fill="none" stroke="url(#burg)" stroke-width="2.7" stroke-linecap="round"/>
        <!-- Bold shaded right leg -->
        <path d="M2,-28 L24,28" fill="none" stroke="url(#burg)" stroke-width="5.2" stroke-linecap="round"/>
        <!-- Crisp horizontal crossbar & classic serif feet -->
        <path d="M-14,10 L16,10 M-28,28 L-15,28 M16,28 L31,28"
              fill="none" stroke="url(#burg)" stroke-width="2.4" stroke-linecap="round"/>
      </g>
    </svg>'''
    png = resvg_py.svg_to_bytes(svg, zoom=2.4)
    return Image.open(io.BytesIO(png)).convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)


def build() -> None:
    raw = np.asarray(Image.open(SRC).convert("RGB"), dtype=np.float32)
    assert raw.shape[:2] == (970, 1454), f"Expected (970, 1454) source painting, got {raw.shape[:2]}"

    core = raw[SRC_Y0:SRC_Y1, SRC_X0:SRC_X1, :]  # 938 x 1152
    # Seamlessly extend left & right rusticated cream stone piers to full 16:9 width (zero sky margins!).
    left_strip = core[:, :130, :]
    right_strip = core[:, -130:, :]
    left_wing = extend_stone_wing(left_strip, EXT, "left")
    right_wing = extend_stone_wing(right_strip, EXT, "right")
    canvas = np.concatenate([left_wing, core, right_wing], axis=1)  # 938 x 1672
    h, w, _ = canvas.shape
    assert (h, w) == (FH, FW)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # 1. Cleanly paint over only the A & B letters inside the green oval medallion, preserving the artist's flowers & ring.
    oval_dist = np.hypot((xx - OVAL_CX) / OVAL_RX, (yy - OVAL_CY) / OVAL_RY)
    oval_mask = np.clip((1.0 - oval_dist) / 0.09, 0.0, 1.0)
    cream_fill = np.array([247.0, 243.0, 240.0], dtype=np.float32) * tile_paper(h, w)
    canvas = canvas * (1.0 - oval_mask[..., None]) + cream_fill * oval_mask[..., None]

    # Composite intertwined burgundy Q & A right inside the hand-painted oval medallion.
    canvas_im = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).convert("RGBA")
    mono_w, mono_h = 68, 78
    mono_im = render_qa_monogram(mono_w, mono_h)
    canvas_im.alpha_composite(mono_im, (round(OVAL_CX - mono_w / 2), round(OVAL_CY - mono_h / 2)))
    combined_rgb = np.asarray(canvas_im.convert("RGB"), dtype=np.float32)

    # 2. Compute exact glass transparency inside the center doorway & fanlight (keeping olive ironwork & kick panels solid).
    r, g, b = combined_rgb[..., 0], combined_rgb[..., 1], combined_rgb[..., 2]
    gray = 0.299 * r + 0.587 * g + 0.114 * b
    # Olive ironwork & dark contours have either strong olive chroma (g - b > 10) or darker luminance (gray < 185).
    olive_chroma = np.clip((g - b - 7.0) / 16.0, 0.0, 1.0)
    dark_iron = np.clip((206.0 - gray) / 48.0, 0.0, 1.0)
    iron_alpha = np.clip(np.maximum(olive_chroma, dark_iron), 0.0, 1.0)
    # Keep lower solid olive kick-panels (y >= KICK_TOP) 100% opaque.
    iron_alpha = np.where(yy >= KICK_TOP, 1.0, iron_alpha)

    ty = transom_y(xx)
    ay = arch_top_y(xx)
    in_center_x = (xx >= DOOR_L) & (xx < DOOR_R)
    in_swing_hole = in_center_x & (yy >= ty) & (yy < DOOR_BOT)
    in_fanlight = in_center_x & (yy >= ay + 5.0) & (yy < ty - 2.0)

    # --- Export frame.webp ---
    frame_alpha = np.ones((h, w), dtype=np.float32)
    frame_alpha = np.where(in_swing_hole, 0.0, frame_alpha)
    frame_alpha = np.where(in_fanlight, iron_alpha, frame_alpha)

    frame_rgba = np.dstack([combined_rgb, np.clip(frame_alpha * 255.0, 0, 255)]).astype(np.uint8)
    Image.fromarray(frame_rgba, mode="RGBA").save(OUT / "frame.webp", "WEBP", quality=88, method=6)

    # --- Export door-left.webp and door-right.webp ---
    for name, x0, x1 in [
        ("door-left.webp", DOOR_L, SEAM_X),
        ("door-right.webp", SEAM_X, DOOR_R),
    ]:
        sub_rgb = combined_rgb[LEAF_TOP:DOOR_BOT, x0:x1, :]
        sub_xx = xx[LEAF_TOP:DOOR_BOT, x0:x1]
        sub_yy = yy[LEAF_TOP:DOOR_BOT, x0:x1]
        sub_ty = transom_y(sub_xx)
        top_mask = np.clip((sub_yy - (sub_ty - 1.0)) / 1.5, 0.0, 1.0)
        leaf_a = iron_alpha[LEAF_TOP:DOOR_BOT, x0:x1] * top_mask
        # Keep outer hinge stiles, center meeting rails, and bottom threshold rail 100% solid.
        lw = x1 - x0
        lx = np.arange(lw)[None, :]
        frame_rail = (lx < 11) | (lx >= lw - 11) | (sub_yy >= DOOR_BOT - 8)
        leaf_a = np.where(frame_rail & (top_mask > 0.5), 1.0, leaf_a)

        leaf_rgba = np.dstack([sub_rgb, np.clip(leaf_a * 255.0, 0, 255)]).astype(np.uint8)
        Image.fromarray(leaf_rgba, mode="RGBA").save(OUT / name, "WEBP", quality=88, method=6)

    # --- Export wall-bg.webp (matching pale sky top -> warm stone bottom fallback for extreme aspect ratios) ---
    wh, ww = 960, 1440
    ny = np.linspace(0.0, 1.0, wh, dtype=np.float32)[:, None, None]
    sky = np.array([225.0, 234.0, 246.0], dtype=np.float32)
    mid = np.array([239.0, 233.0, 218.0], dtype=np.float32)
    bot = np.array([218.0, 205.0, 198.0], dtype=np.float32)
    wall = np.where(ny < 0.45, sky * (1 - ny / 0.45) + mid * (ny / 0.45), mid * (1 - (ny - 0.45) / 0.55) + bot * ((ny - 0.45) / 0.55))
    wall = np.broadcast_to(wall, (wh, ww, 3)) * tile_paper(wh, ww)
    Image.fromarray(np.clip(wall, 0, 255).astype(np.uint8), mode="RGB").save(OUT / "wall-bg.webp", "WEBP", quality=84, method=6)

    for fname in ("frame.webp", "door-left.webp", "door-right.webp", "wall-bg.webp"):
        p = OUT / fname
        im = Image.open(p)
        print(f"assets/art/{fname}  {im.width}x{im.height}  {p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    build()
