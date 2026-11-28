"""Generate the hand-painted look SVG art in assets/art from code.

Everything is drawn procedurally with seeded randomness, so the output is
stable between runs. Watercolor character comes from wobbly edges, layered
translucent washes and pigment-pooled ink lines baked into the geometry.
Paper grain is multiplied inside each piece.

The animated pieces (door leaves, frame, Hà Nội scene) are rendered to WebP
bitmaps with resvg: phones scale a bitmap on the GPU cheaply, but re-rasterize
complex SVG at every new zoom level, which stalls the door animation. Small
static stationery pieces ship as SVG.

Usage: pip install pillow resvg_py && python scripts/draw_art.py
"""
import base64
import io
import math
import random
from pathlib import Path

import resvg_py
from PIL import Image, ImageFilter

OUT = Path(__file__).resolve().parent.parent / "assets" / "art"

# Palette from the couple's color deck: main olive, main plum, Fleur de Lis /
# Gold Coast golds, bridesmaid pinks and the "new olive" leaf greens.
DOOR = "#9a9d61"
DOOR_LIGHT = "#b9bb83"
DOOR_DARK = "#7e8149"
INK = "#4f5230"
LATTICE = "#8f9354"
SPRIG = "#8a8f55"
FLOWER = "#a3196f"
FLOWER_LIGHT = "#de86b0"
FLOWER_DARK = "#6e1048"
POLLEN = "#f2d36b"
LEAF = "#587341"
LEAF_LIGHT = "#93ab66"
LEAF_DARK = "#3e5d31"
ORANGE = "#e39f2e"
ORANGE_LIGHT = "#f6cf73"
ORANGE_DARK = "#c07a12"
BRIDGE = "#a52a2f"
BRIDGE_DARK = "#7a1e25"
STONE = "#dccaa2"
STONE_DARK = "#bba57a"
STONE_INK = "#6f604c"


DECIMALS = 1  # large scenes round to whole units to keep files small
PAPER = {}  # paper texture bytes by format, filled by paper_texture()


def f(v):
    if DECIMALS == 0:
        return str(round(v))
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


class Smooth:
    """Coherent 1-D noise from a few random sines, roughly in [-1, 1]."""

    def __init__(self, rng, freq, octaves=3):
        self.terms = [(freq * 2**i * rng.uniform(0.7, 1.3), rng.uniform(0, math.tau), 0.5**i) for i in range(octaves)]
        self.norm = sum(t[2] for t in self.terms)

    def __call__(self, x):
        return sum(a * math.sin(fr * x + ph) for fr, ph, a in self.terms) / self.norm


def resample(poly, step, closed):
    pts = []
    pairs = list(zip(poly, poly[1:] + ([poly[0]] if closed else [])))
    for a, b in pairs:
        n = max(1, round(math.dist(a, b) / step))
        pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    if not closed:
        pts.append(poly[-1])
    return pts


def wobble(rng, poly, amp, step=5, closed=True, freq=0.05):
    """Push points along their normals by smooth noise: a hand-drawn edge."""
    pts = resample(poly, step, closed)
    nz = Smooth(rng, freq)
    out, s, n = [], 0.0, len(pts)
    for i, p in enumerate(pts):
        a = pts[(i - 1) % n] if (closed or i > 0) else p
        b = pts[(i + 1) % n] if (closed or i < n - 1) else p
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy) or 1
        if i:
            s += math.dist(pts[i - 1], p)
        k = amp * nz(s)
        out.append((p[0] - dy / length * k, p[1] + dx / length * k))
    return out


def d(pts, closed=True):
    """Catmull-Rom spline through points, as an SVG path."""
    n = len(pts)
    if n < 3:
        return "M" + " L".join(f"{f(x)},{f(y)}" for x, y in pts)
    out = [f"M{f(pts[0][0])},{f(pts[0][1])}"]
    last = n if closed else n - 1
    for i in range(last):
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[i]
        p1, p2 = pts[i], pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out.append(f"C{f(c1[0])},{f(c1[1])} {f(c2[0])},{f(c2[1])} {f(p2[0])},{f(p2[1])}")
    return "".join(out) + ("Z" if closed else "")


def poly(pts, closed=True):
    return "M" + " L".join(f"{f(x)},{f(y)}" for x, y in pts) + ("Z" if closed else "")


def ellipse_pts(cx, cy, rx, ry, n=40, start=0.0, end=math.tau):
    return [(cx + rx * math.cos(start + (end - start) * i / n), cy + ry * math.sin(start + (end - start) * i / n)) for i in range(n + (0 if end - start >= math.tau else 1))]


def blob(rng, cx, cy, rx, ry, amp=0.18, rot=0.0):
    pts = ellipse_pts(0, 0, rx, ry, 36)
    nz = Smooth(rng, 1.6)
    c, s = math.cos(rot), math.sin(rot)
    out = []
    for i, (x, y) in enumerate(pts):
        k = 1 + amp * nz(i / len(pts) * math.tau)
        x, y = x * k, y * k
        out.append((cx + x * c - y * s, cy + x * s + y * c))
    return out


class Svg:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.defs, self.body, self.n = [], [], 0
        self.cache = {}

    def uid(self, prefix):
        self.n += 1
        return f"{prefix}{self.n}"

    def add(self, s):
        self.body.append(s)

    def linear(self, stops, x1=0, y1=0, x2=0, y2=1):
        key = ("l", tuple(stops), x1, y1, x2, y2)
        if key in self.cache:
            return self.cache[key]
        gid = self.uid("g")
        st = "".join(f'<stop offset="{o}" stop-color="{c}"{"" if a == 1 else f" stop-opacity={chr(34)}{a}{chr(34)}"}/>' for o, c, a in stops)
        self.defs.append(f'<linearGradient id="{gid}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{st}</linearGradient>')
        self.cache[key] = f"url(#{gid})"
        return self.cache[key]

    def radial(self, stops, cx=0.5, cy=0.5, r=0.5, fx=None, fy=None):
        key = ("r", tuple(stops), cx, cy, r, fx, fy)
        if key in self.cache:
            return self.cache[key]
        gid = self.uid("r")
        st = "".join(f'<stop offset="{o}" stop-color="{c}"{"" if a == 1 else f" stop-opacity={chr(34)}{a}{chr(34)}"}/>' for o, c, a in stops)
        foc = f' fx="{fx}" fy="{fy}"' if fx is not None else ""
        self.defs.append(f'<radialGradient id="{gid}" cx="{cx}" cy="{cy}" r="{r}"{foc}>{st}</radialGradient>')
        self.cache[key] = f"url(#{gid})"
        return self.cache[key]

    def symbol(self, key, build):
        """Define reusable art once in <defs>; returns its id."""
        if key not in self.cache:
            sid = self.uid("s")
            self.defs.append(f'<g id="{sid}">{build()}</g>')
            self.cache[key] = sid
        return self.cache[key]

    def clip(self, path_d, evenodd=False):
        cid = self.uid("c")
        rule = ' clip-rule="evenodd"' if evenodd else ""
        self.defs.append(f'<clipPath id="{cid}"><path d="{path_d}"{rule}/></clipPath>')
        return f"url(#{cid})"

    def grain(self, tile, clip_d=None, opacity=0.9, fmt="webp", evenodd=False):
        """Multiply the paper texture over the art drawn so far (optionally clipped)."""
        if "paper" not in self.cache:
            data = base64.b64encode(PAPER[fmt]).decode()
            self.defs.append(f'<pattern id="paper" width="{tile}" height="{tile}" patternUnits="userSpaceOnUse"><image href="data:image/{fmt};base64,{data}" width="{tile}" height="{tile}"/></pattern>')
            self.cache["paper"] = True
        clip = f' clip-path="{self.clip(clip_d, evenodd)}"' if clip_d else ""
        self.add(f'<rect width="{self.w}" height="{self.h}" fill="url(#paper)" opacity="{opacity}" style="mix-blend-mode:multiply"{clip}/>')

    def markup(self):
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}">'
            f'<defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>\n'
        )

    def save(self, name):
        svg = self.markup()
        (OUT / name).write_text(svg, encoding="utf-8")
        print(f"assets/art/{name}  {len(svg) // 1024} KB")

    def raster(self, name, zoom, quality=80):
        png = bytes(resvg_py.svg_to_bytes(svg_string=self.markup(), zoom=zoom))
        im = Image.open(io.BytesIO(png))
        if im.mode == "RGBA" and im.getextrema()[3][0] == 255:
            im = im.convert("RGB")
        im.save(OUT / name, "WEBP", quality=quality, method=6)
        print(f"assets/art/{name}  {im.width}x{im.height}  {(OUT / name).stat().st_size // 1024} KB")


def wash(svg, rng, shape_d, fill, blooms=(), edge=None, edge_w=1.4, edge_op=0.5, opacity=1.0):
    """A watercolor fill: base wash, clipped pigment blooms, pooled edge."""
    op_attr = f' opacity="{opacity}"' if opacity != 1 else ""
    if not blooms and edge:
        return f'<path d="{shape_d}" fill="{fill}" stroke="{edge}" stroke-width="{edge_w}" stroke-opacity="{edge_op}" stroke-linejoin="round"{op_attr}/>'
    parts = [f'<path d="{shape_d}" fill="{fill}"{op_attr}/>']
    if blooms:
        cid = svg.clip(shape_d)
        parts.append(f'<g clip-path="{cid}">')
        for cx, cy, rx, ry, color, op in blooms:
            parts.append(f'<path d="{d(blob(rng, cx, cy, rx, ry, 0.25, rng.uniform(0, 3)))}" fill="{color}" opacity="{op}"/>')
        parts.append("</g>")
    if edge:
        parts.append(f'<path d="{shape_d}" fill="none" stroke="{edge}" stroke-width="{edge_w}" stroke-opacity="{edge_op}" stroke-linejoin="round"/>')
    return "".join(parts)


def ink(pts, color=INK, w=1.6, op=0.85, closed=False):
    return f'<path d="{d(pts, closed)}" fill="none" stroke="{color}" stroke-width="{w}" stroke-opacity="{op}" stroke-linecap="round" stroke-linejoin="round"/>'


def rotate(pts, ang, ox=0, oy=0):
    c, s = math.cos(ang), math.sin(ang)
    return [(ox + x * c - y * s, oy + x * s + y * c) for x, y in pts]


# ---------------------------------------------------------------- botanicals


def leaf(svg, rng, x, y, ang, length, width, colors=(LEAF, LEAF_LIGHT, LEAF_DARK)):
    """Lanceolate leaf from base (x, y) pointing at angle ang (radians, 0 = up).

    Drawn once per (palette, variant) at length 100 and placed with <use>.
    """
    base, light, dark = colors
    variant = rng.randrange(3)

    def build():
        r = random.Random(variant * 97 + len(base))
        w = 100 * width / length
        local = [(w * math.sin(math.pi * i / 8) ** 0.8 * (1 - 0.25 * i / 8), -100 * i / 8) for i in range(9)]
        left = [(-px * r.uniform(0.82, 1.0), py) for px, py in reversed(local[1:-1])]
        grad = svg.linear([(0, light, 1), (1, base, 1)], 0, 0, 1, 1)
        body = f'<path d="{d(local + left)}" fill="{grad}" stroke="{dark}" stroke-width="{f(100 / length)}" stroke-opacity="0.55"/>'
        rib = f'<path d="M0,-5 Q{f(w * 0.1)},-50 0,-92" fill="none" stroke="{light}" stroke-width="{f(90 / length)}" stroke-opacity="0.7"/>'
        return body + rib

    sid = svg.symbol(("leaf", colors, variant, round(width / length, 2)), build)
    return f'<use href="#{sid}" transform="translate({f(x)} {f(y)}) rotate({f(math.degrees(ang))}) scale({f(length / 100 + 0.004)})"/>'.replace(" scale(", " scale(")


def flower(svg, rng, cx, cy, size, rot):
    """Five pointed, slightly pinwheeled petals (mandevilla / bougainvillea feel)."""
    grad = svg.radial([(0, FLOWER_LIGHT, 1), (0.45, FLOWER, 1), (1, FLOWER_DARK, 1)], fx=0.5, fy=0.5)
    parts = []
    for k in range(5):
        a = rot + k * math.tau / 5 + rng.uniform(-0.08, 0.08)
        s = size * rng.uniform(0.9, 1.08)
        petal = [(0, 0), (-0.34 * s, -0.3 * s), (-0.38 * s, -0.7 * s), (-0.05 * s, -1.0 * s), (0.2 * s, -0.78 * s), (0.22 * s, -0.36 * s)]
        pts = rotate(wobble(rng, petal, s * 0.025, step=3), a, cx, cy)
        parts.append(wash(svg, rng, d(pts), grad, edge=FLOWER_DARK, edge_w=0.9, edge_op=0.5))
        vein = rotate([(0, -0.12 * s), (-0.07 * s, -0.55 * s)], a, cx, cy)
        parts.append(ink(vein, FLOWER_DARK, 0.8, 0.35))
    parts.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(size * 0.2)}" fill="{FLOWER_DARK}" opacity="0.55"/>')
    parts.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(size * 0.11)}" fill="{POLLEN}"/>')
    return "".join(parts)


def orange(svg, rng, cx, cy, r):
    grad = svg.radial([(0, ORANGE_LIGHT, 1), (0.55, ORANGE, 1), (1, ORANGE_DARK, 1)], cx=0.42, cy=0.38, r=0.62, fx=0.35, fy=0.3)
    body = d(blob(rng, cx, cy, r, r * 0.96, 0.05))
    out = wash(svg, rng, body, grad, blooms=[(cx + r * 0.4, cy + r * 0.4, r * 0.5, r * 0.4, ORANGE_DARK, 0.25)], edge=ORANGE_DARK, edge_w=1.1, edge_op=0.6)
    calyx = [(cx + math.cos(a) * r * 0.16, cy - r * 0.82 + math.sin(a) * r * 0.1) for a in [i * math.tau / 5 for i in range(5)]]
    out += f'<path d="{d(calyx)}" fill="{LEAF_DARK}" opacity="0.85"/>'
    return out


def flower_cluster(svg, rng, mirror):
    """Top-corner cluster plus the orange sprig on one side of the frame."""
    W = svg.w
    mx = (lambda x: W - x) if mirror else (lambda x: x)
    ma = (lambda a: -a) if mirror else (lambda a: a)
    out = []
    for x, y, a, L in [(118, 120, -2.4, 62), (120, 118, -1.6, 58), (124, 112, -0.9, 60), (110, 126, 2.5, 54), (130, 122, 1.2, 50), (96, 140, -2.0, 52), (150, 100, 0.4, 48), (70, 160, 3.0, 44)]:
        out.append(leaf(svg, rng, mx(x), y, ma(a + rng.uniform(-0.15, 0.15)), L, 9))
    for x, y, s, rot in [(84, 118, 27, 0.2), (150, 104, 30, -0.3), (114, 162, 22, 0.6)]:
        out.append(flower(svg, rng, mx(x), y, s, ma(rot)))
    for x, y, a, L in [(56, 232, -1.0, 34), (56, 232, 1.9, 30)]:
        out.append(leaf(svg, rng, mx(x), y, ma(a), L, 7))
    out.append(flower(svg, rng, mx(56), 232, 19, ma(0.9)))
    for x, y, a, L in [(62, 352, -0.7, 50), (58, 356, 0.9, 46), (66, 350, -2.2, 44), (60, 360, 2.4, 48), (70, 352, 0.1, 40), (40, 340, -1.5, 42)]:
        out.append(leaf(svg, rng, mx(x), y, ma(a), L, 8))
    for x, y, r in [(26, 352, 21), (64, 330, 18), (52, 398, 23)]:
        out.append(orange(svg, rng, mx(x), y, r))
    out.append(flower(svg, rng, mx(96), 372, 17, ma(-0.4)))
    return "".join(out)


def sprig(svg, rng, x, y, length, horizontal):
    """Garland sprig of paired leaves along a straight stem (the frame border motif)."""
    out = []
    n = int(length / 15)
    for i in range(n):
        t = i * 15 + 6
        side = 1 if i % 2 else -1
        if horizontal:
            bx, by, a = x + t, y, (math.pi / 2 - 0.9 * side)
        else:
            bx, by, a = x, y + t, (math.pi - 0.9 * side)
        out.append(leaf(svg, rng, bx, by, a + rng.uniform(-0.12, 0.12), rng.uniform(19, 22), 7.6, (SPRIG, "#b9bd8c", "#6c7040")))
    stem = [(x, y), (x + length, y)] if horizontal else [(x, y), (x, y + length)]
    out.append(ink(wobble(rng, stem, 0.8, 6, False), "#6c7040", 1.4, 0.7))
    return "".join(out)


# ---------------------------------------------------------------- door + frame

# Shared geometry (frame units). The doorway is the transparent hole in the
# frame; the CSS positions the door leaves over it using these numbers.
FW, FH = 720, 1040
DX, DY, DW, DH = 54, 134, 612, 906  # doorway box
ARCH = 190  # arch rise
LEAF_W = DW / 2


def leaf_outline(w, h, arch, mirror):
    pts = [(0, h), (0, arch)]
    pts += [(w + w * math.cos(t), arch + arch * math.sin(t)) for t in [math.pi + (math.pi / 2) * i / 24 for i in range(1, 25)]]
    pts += [(w, h)]
    return [((w - x) if mirror else x, y) for x, y in pts]


def door_leaf(mirror, seed):
    rng = random.Random(seed)
    w, h = LEAF_W, DH
    svg = Svg(round(w), h)
    outline = resample(leaf_outline(w, h, ARCH, mirror), 10, True)
    base = svg.linear([(0, DOOR_LIGHT, 1), (0.35, DOOR, 1), (1, DOOR_DARK, 1)])
    blooms = [(rng.uniform(40, w - 40), rng.uniform(150, h - 120), rng.uniform(50, 120), rng.uniform(70, 160), rng.choice([DOOR_LIGHT, DOOR_DARK, "#a9a96a"]), rng.uniform(0.07, 0.17)) for _ in range(9)]
    ex = (w - 40) if not mirror else 40
    blooms += [(w / 2, 520, 70, 170, "#8f9258", 0.14), (ex, h / 2, 30, h / 2, DOOR_DARK, 0.14)]
    svg.add(wash(svg, rng, d(outline), base, blooms))
    svg.add(ink(wobble(rng, outline, 0.7, 10, True), INK, 2.2, 0.8, True))
    seam = w - 3 if not mirror else 3
    svg.add(ink([(seam, 2), (seam, h - 2)], INK, 1.2, 0.45))
    # recessed lower panel
    px0, px1, py0, py1 = (46, w - 44, 704, 826) if not mirror else (44, w - 46, 704, 826)
    panel = svg.linear([(0, "#787b45", 1), (1, "#959860", 1)], 0, 0, 1, 1)
    rect = [(px0 + 7, py0 + 7), (px1 - 7, py0 + 7), (px1 - 7, py1 - 7), (px0 + 7, py1 - 7)]
    svg.add(wash(svg, rng, d(wobble(rng, rect, 0.5, 6)), panel, [(px0 + 60, py0 + 40, 80, 40, "#6f723f", 0.25)]))
    svg.add(ink(wobble(rng, [(px0, py0), (px1, py0), (px1, py1), (px0, py1)], 0.6, 6), INK, 1.4, 0.7, True))
    svg.add(ink(wobble(rng, rect, 0.5, 6), INK, 1.2, 0.65, True))
    svg.add(f'<path d="{poly([(px0 + 7, py1 - 7), (px1 - 7, py1 - 7), (px1 - 7, py0 + 7)], False)}" fill="none" stroke="#d9dab0" stroke-width="1.4" stroke-opacity="0.7"/>')
    # knob and hanging ring knocker
    kx, ky = (w - 50, 452) if not mirror else (50, 452)
    svg.add(f'<circle cx="{f(kx)}" cy="{ky + 24}" r="13" fill="none" stroke="#9a7420" stroke-width="3" stroke-opacity="0.95"/>')
    knob = svg.radial([(0, "#f0d27a", 1), (0.6, "#b8892a", 1), (1, "#7d5a14", 1)], cx=0.4, cy=0.35, fx=0.35, fy=0.3)
    svg.add(wash(svg, rng, d(blob(rng, kx, ky, 15, 15, 0.03)), knob, edge="#6b4c10", edge_w=1.6, edge_op=0.9))
    svg.grain(560, d(outline), fmt="png")
    svg.raster(f"door-{'right' if mirror else 'left'}.webp", 1.6)


def frame():
    rng = random.Random(11)
    svg = Svg(FW, FH)
    inset = 6  # hole is smaller than the leaves so wobble never shows a gap
    hole = [(DX + inset, FH), (DX + inset, DY + ARCH)]
    cx, rx, ry = DX + DW / 2, DW / 2 - inset, ARCH - inset
    hole += [(cx + rx * math.cos(t), DY + ARCH + ry * math.sin(t)) for t in [math.pi + math.pi * i / 48 for i in range(1, 48)]]
    hole += [(DX + DW - inset, DY + ARCH), (DX + DW - inset, FH)]
    outer = f"M0,0H{FW}V{FH}H0Z"
    svg.add(f'<path d="{outer} M{f(hole[0][0])},{f(hole[0][1])}' + "".join(f"L{f(x)},{f(y)}" for x, y in hole[1:]) + f'Z" fill="#fbfaf5" fill-rule="evenodd"/>')
    # sky glow behind the lattice, then the lattice itself
    inner = (50, 66, FW - 50, FH)
    hole_path = f"M{f(hole[0][0])},{f(hole[0][1])}" + "".join(f"L{f(x)},{f(y)}" for x, y in hole[1:]) + "Z"
    # Even-odd clip = rect XOR hole, so the rect must fully contain the hole to subtract it.
    lat_clip = svg.clip(f"M{inner[0]},{inner[1]}H{inner[2]}V{FH}H{inner[0]}Z {hole_path}", evenodd=True)
    svg.add(f'<g clip-path="{lat_clip}">')
    svg.add(f'<path d="{d(blob(rng, FW / 2, DY + 40, 300, 150, 0.12))}" fill="#f4dcdc" opacity="0.75"/>')
    for k in range(-14, 30):
        off = k * 46
        for sign in (1, -1):
            a = (off, 0) if sign == 1 else (FW - off, 0)
            b = (off + 520, 520) if sign == 1 else (FW - off - 520, 520)
            seg = poly([a, b], False)
            svg.add(f'<path d="{seg}" stroke="{LATTICE}" stroke-width="4.2"/><path d="{seg}" stroke="#f1f0dc" stroke-width="1.1" stroke-opacity="0.8"/>')
    svg.add("</g>")
    # repaint the doorway hole edge so the lattice doesn't bleed into it
    svg.add(f'<path d="M{f(hole[0][0])},{f(hole[0][1])}' + "".join(f"L{f(x)},{f(y)}" for x, y in hole[1:]) + 'Z" fill="none" stroke="#fbfaf5" stroke-width="2"/>')
    arch_line = [(cx + (DW / 2 + 6) * math.cos(t), DY + ARCH + (ARCH + 6) * math.sin(t)) for t in [math.pi + math.pi * i / 48 for i in range(49)]]
    svg.add(f'<path d="{d(arch_line, False)}" fill="none" stroke="#f1d9d6" stroke-width="10" stroke-opacity="0.8"/>')
    svg.add(ink(wobble(rng, arch_line, 0.6, 6, False), "#8f988a", 1.3, 0.8))
    svg.add(ink(wobble(rng, [(inner[0], FH), (inner[0], inner[1]), (inner[2], inner[1]), (inner[2], FH)], 0.6, 8, False), "#8f988a", 1.3, 0.75))
    svg.add(ink(wobble(rng, [(4, FH), (4, 4), (FW - 4, 4), (FW - 4, FH)], 0.5, 8, False), "#a9ad9d", 1.4, 0.8))
    for x in range(70, FW - 140, 152):
        svg.add(sprig(svg, rng, x, 35, 122, True))
    for y in range(62, FH - 60, 142):
        svg.add(sprig(svg, rng, 27, y, 118, False))
        svg.add(sprig(svg, rng, FW - 27, y + 30, 118, False))
    svg.grain(560, f"{outer} {hole_path}", 0.75, fmt="png", evenodd=True)
    svg.add(flower_cluster(svg, rng, False))
    svg.add(flower_cluster(svg, rng, True))
    svg.raster("frame.webp", 1.6)


# ---------------------------------------------------------------- Hà Nội scene


def turtle_tower(svg, rng, cx, base_y, s=1.0):
    """Tháp Rùa: three stacked tiers with arched openings and a small roof."""
    out = []
    tiers = [(112, 70, 3, 34, 18), (82, 40, 3, 22, 13), (54, 30, 1, 16, 11)]
    y = base_y
    wall = svg.linear([(0, STONE, 1), (0.7, STONE, 1), (1, STONE_DARK, 1)], 0, 0, 1, 0)
    for w, h, holes, hh, hw in tiers:
        w, h, hh, hw = w * s, h * s, hh * s, hw * s
        top = y - h
        body = [(cx - w / 2, y), (cx - w / 2, top), (cx + w / 2, top), (cx + w / 2, y)]
        moss = [(cx + rng.uniform(-w / 2, w / 2), y - rng.uniform(0, h * 0.4), w * 0.25, h * 0.2, "#8f9a5a", 0.35) for _ in range(3)]
        out.append(wash(svg, rng, d(wobble(rng, body, 0.6 * s, 4)), wall, moss, STONE_INK, 1.0, 0.6))
        cornice = [(cx - w / 2 - 5 * s, top + 3 * s), (cx - w / 2 - 5 * s, top - 4 * s), (cx + w / 2 + 5 * s, top - 4 * s), (cx + w / 2 + 5 * s, top + 3 * s)]
        out.append(wash(svg, rng, d(wobble(rng, cornice, 0.4 * s, 4)), STONE_DARK, edge=STONE_INK, edge_w=0.9, edge_op=0.6))
        for i in range(holes):
            hx = cx + (i - (holes - 1) / 2) * w / holes
            tall = hh * (1.15 if (holes == 3 and i == 1) else 1)
            b = y - 4 * s
            arch = [(hx - hw / 2, b), (hx - hw / 2, b - tall + hw / 2)]
            arch += [(hx + hw / 2 * math.cos(t), b - tall + hw / 2 + hw / 2 * math.sin(t)) for t in [math.pi + math.pi * k / 10 for k in range(1, 10)]]
            arch += [(hx + hw / 2, b - tall + hw / 2), (hx + hw / 2, b)]
            out.append(f'<path d="{d(arch)}" fill="#6d5c49" opacity="0.85"/>')
        y = top - 4 * s
    roof = [(cx - 40 * s, y + 2 * s), (cx - 30 * s, y - 6 * s), (cx - 12 * s, y - 16 * s), (cx, y - 20 * s), (cx + 12 * s, y - 16 * s), (cx + 30 * s, y - 6 * s), (cx + 40 * s, y + 2 * s), (cx + 26 * s, y - 1 * s), (cx - 26 * s, y - 1 * s)]
    out.append(wash(svg, rng, d(roof), "#9c8a6e", edge=STONE_INK, edge_w=1.0, edge_op=0.7))
    out.append(ink([(cx, y - 20 * s), (cx, y - 32 * s)], STONE_INK, 2 * s, 0.8))
    out.append(f'<circle cx="{f(cx)}" cy="{f(y - 33 * s)}" r="{f(3 * s)}" fill="{STONE_INK}" opacity="0.8"/>')
    return "".join(out)


def tree(svg, rng, x, y, r, colors=("#587341", "#637c4c", "#47692f", "#78814e")):
    out = [ink([(x, y), (x + rng.uniform(-3, 3), y - r * 1.1)], "#6b5a43", r * 0.12, 0.9)]
    for _ in range(7):
        out.append(f'<path d="{d(blob(rng, x + rng.uniform(-r * 0.7, r * 0.7), y - r * 1.4 + rng.uniform(-r * 0.6, r * 0.5), r * rng.uniform(0.45, 0.7), r * rng.uniform(0.4, 0.6), 0.2))}" fill="{rng.choice(colors)}" opacity="{rng.uniform(0.55, 0.85):.2f}"/>')
    return "".join(out)


def willow(svg, rng, x0, x1, top, mirror, n=28):
    out = []
    for _ in range(9):
        out.append(f'<path d="{d(blob(rng, rng.uniform(x0, x1), top + rng.uniform(0, 50), rng.uniform(40, 80), rng.uniform(22, 40), 0.3))}" fill="{rng.choice(["#78814e", "#8c933f", "#637c4c"])}" opacity="{rng.uniform(0.5, 0.8):.2f}"/>')
    for i in range(n):
        ox = rng.uniform(x0, x1)
        oy = top + rng.uniform(-30, 40)
        length = rng.uniform(300, 560)
        drift = rng.uniform(8, 40) * (-1 if mirror else 1)
        pts = [(ox + drift * (t ** 1.6) + 6 * math.sin(t * 5 + i), oy + length * t) for t in [k / 10 for k in range(11)]]
        color = rng.choice(["#78814e", "#8c933f", "#637c4c", "#a3a86a"])
        out.append(ink(pts, "#5c6338", 0.9, 0.45))
        out.append(f'<path d="{d(pts, False)}" fill="none" stroke="{color}" stroke-width="{rng.uniform(3.2, 4.6):.1f}" stroke-linecap="round" stroke-dasharray="{rng.randint(9, 13)} {rng.randint(2, 4)}" stroke-dashoffset="{rng.randint(0, 12)}" opacity="{rng.uniform(0.55, 0.8):.2f}"/>')
    return "".join(out)


def lotus_pad(svg, rng, cx, cy, rx, ry):
    grad = svg.radial([(0, "#a9ad74", 1), (1, "#6b7a44", 1)], fx=0.45, fy=0.4)
    notch = rng.uniform(0, math.tau)
    pts = [p for i, p in enumerate(blob(rng, cx, cy, rx, ry, 0.06)) if abs(((i / 36) * math.tau - notch + math.pi) % math.tau - math.pi) > 0.12]
    pts.insert(0, (cx, cy))
    out = wash(svg, rng, d(pts), grad, [(cx, cy, rx * 0.5, ry * 0.5, "#c9c995", 0.3)], "#4f5a30", 1.0, 0.6)
    for k in range(9):
        a = k * math.tau / 9
        out += ink([(cx, cy), (cx + rx * 0.85 * math.cos(a), cy + ry * 0.85 * math.sin(a))], "#5c6338", 0.7, 0.35)
    return out


def lotus_flower(svg, rng, cx, cy, s):
    grad = svg.linear([(0, "#dc8592", 1), (0.5, "#f6bdc6", 1), (1, "#fbe6ea", 1)])
    out = [ink([(cx, cy + 6 * s), (cx + 4 * s, cy + 60 * s)], "#587341", 2.4 * s, 0.9)]
    for ang, sc in [(-1.15, 0.8), (1.15, 0.8), (-0.7, 0.95), (0.7, 0.95), (-0.25, 1.05), (0.25, 1.05), (0, 1.1)]:
        petal = [(0, 0), (-9 * s, -14 * s), (-7 * s, -30 * s), (0, -40 * s), (7 * s, -30 * s), (9 * s, -14 * s)]
        pts = rotate([(x * sc, y * sc) for x, y in wobble(rng, petal, 0.4 * s, 3)], ang, cx, cy + 8 * s)
        out.append(wash(svg, rng, d(pts), grad, edge="#b85a74", edge_w=0.9, edge_op=0.55))
    return "".join(out)


def bridge(svg, rng):
    """Thê Húc bridge: red arched deck with rails and posts, spanning the lake."""
    W = svg.w
    def top(x):
        return 905 - 78 * math.sin(math.pi * (x + 30) / (W + 60))
    xs = [x for x in range(-30, W + 31, 12)]
    deck = [(x, top(x)) for x in xs] + [(x, top(x) + 17) for x in reversed(xs)]
    out = []
    # piles and their reflections first
    for x in range(-10, W + 20, 84):
        y = top(x) + 15
        out.append(f'<rect x="{x - 4}" y="{f(y)}" width="8" height="58" fill="#6e2a28" opacity="0.85"/>')
        out.append(f'<rect x="{x - 4}" y="{f(y + 60)}" width="8" height="46" fill="#6e2a28" opacity="0.18"/>')
    out.append(wash(svg, rng, d(deck), BRIDGE, [(W / 2, top(W / 2) + 10, 260, 12, "#c9545a", 0.35)], BRIDGE_DARK, 1.4, 0.8))
    out.append(ink([(x, top(x) + 16) for x in xs], BRIDGE_DARK, 4, 0.7))
    for x in range(-30, W + 31, 22):
        post = (x + 30) % 132 == 0
        h = 54 if post else 46
        out.append(f'<path d="{poly([(x, top(x) + 1), (x, top(x) - h)], False)}" stroke="{BRIDGE_DARK if post else BRIDGE}" stroke-width="{6 if post else 2.4}" stroke-opacity="0.92"/>')
    out.append(ink([(x, top(x) - 46) for x in xs], BRIDGE, 6, 0.95))
    out.append(ink([(x, top(x) - 47.5) for x in xs], "#d9767a", 1.5, 0.7))
    out.append(ink([(x, top(x) - 24) for x in xs], BRIDGE, 2.2, 0.85))
    return "".join(out)


def hanoi():
    global DECIMALS
    DECIMALS = 0
    rng = random.Random(23)
    W, H = 720, 1080
    svg = Svg(W, H)
    horizon = 640
    sky = svg.linear([(0, "#ecd3d8", 1), (0.45, "#f6e6dd", 1), (1, "#f6efcb", 1)])
    svg.add(f'<rect width="{W}" height="{horizon + 20}" fill="{sky}"/>')
    for cx, cy, rx, ry, col, op in [(70, 80, 260, 170, "#dfc0cf", 0.5), (660, 50, 230, 150, "#dfc0cf", 0.45), (360, 20, 260, 90, "#e7cbd5", 0.35), (380, 330, 220, 60, "#fffaf0", 0.6), (150, 450, 180, 44, "#fffaf0", 0.55), (590, 420, 190, 50, "#fffaf0", 0.55), (330, 540, 260, 40, "#f8edc4", 0.7)]:
        svg.add(f'<path d="{d(blob(rng, cx, cy, rx, ry, 0.22))}" fill="{col}" opacity="{op}"/>')
    for bx, by, s in [(520, 250, 1.0), (552, 270, 0.7), (190, 300, 0.8)]:
        svg.add(ink([(bx - 9 * s, by - 3 * s), (bx - 4 * s, by - 5 * s), (bx, by), (bx + 4 * s, by - 6 * s), (bx + 10 * s, by - 4 * s)], "#6b5a5f", 1.4, 0.7))
    # distant old-quarter rooftops, then the far tree line
    for x, w, h, col in [(380, 40, 62, "#ecdcbc"), (424, 34, 48, "#e7d1a8"), (470, 46, 70, "#efe0c4"), (560, 38, 54, "#e8d3ad"), (604, 52, 64, "#ecdcbc"), (90, 44, 52, "#e9d7b4")]:
        y = horizon - h
        svg.add(f'<path d="{d(wobble(rng, [(x, horizon), (x, y), (x + w, y), (x + w, horizon)], 0.6, 5))}" fill="{col}" opacity="0.75"/>')
        svg.add(f'<path d="M{x - 4},{y + 2} L{x + w / 2},{y - 14} L{x + w + 4},{y + 2}Z" fill="#b7735e" opacity="0.6"/>')
        for wx in range(x + 7, x + w - 6, 12):
            svg.add(f'<rect x="{wx}" y="{y + 12}" width="5" height="9" fill="#8c933f" opacity="0.5"/>')
    line = [(-10, horizon + 10)]
    x = -10
    while x < W + 10:
        x += rng.uniform(16, 34)
        line.append((x, horizon - rng.uniform(14, 46)))
    line += [(W + 10, horizon + 10)]
    svg.add(wash(svg, rng, d(line), "#a6a77c", [(rng.uniform(0, W), horizon - 20, 80, 20, "#8a8f5e", 0.5) for _ in range(6)], opacity=0.92))
    # lake
    water = svg.linear([(0, "#cdd0a6", 1), (0.4, "#a9b083", 1), (1, "#8a9566", 1)])
    svg.add(f'<rect y="{horizon}" width="{W}" height="{H - horizon}" fill="{water}"/>')
    for _ in range(46):
        y = rng.uniform(horizon + 6, H - 20)
        x = rng.uniform(-40, W)
        L = rng.uniform(40, 220)
        svg.add(ink(wobble(rng, [(x, y), (x + L, y)], 0.8, 28, False), "#f6f1d8", rng.uniform(1, 2.6), rng.uniform(0.35, 0.65)))
    # Tháp Rùa on its islet, with a soft reflection
    tx, ty = 236, 744
    refl = svg.clip(f"M0,{ty}H{W}V{H}H0Z")
    svg.add(f'<g clip-path="{refl}" opacity="0.22" transform="translate(0 {ty * 2 - 10}) scale(1 -1)">{turtle_tower(svg, random.Random(5), tx, ty, 1.0)}</g>')
    islet = [(118, ty + 4), (140, ty - 10), (196, ty - 16), (266, ty - 14), (330, ty - 8), (352, ty + 4), (300, ty + 10), (170, ty + 10)]
    svg.add(wash(svg, rng, d(wobble(rng, islet, 1.5, 6)), "#8f9a5a", [(240, ty - 6, 90, 10, "#6b7a44", 0.4)], "#55603a", 1.0, 0.6))
    svg.add(tree(svg, rng, 156, ty - 8, 22))
    svg.add(turtle_tower(svg, rng, tx, ty - 8, 1.0))
    svg.add(tree(svg, rng, 318, ty - 6, 34))
    svg.add(bridge(svg, rng))
    # foreground lotus, then willows framing the top corners
    for cx, cy, rx, ry in [(70, 1012, 86, 24), (196, 1054, 74, 20), (24, 1066, 60, 16), (650, 1018, 84, 23), (548, 1060, 70, 19), (712, 1070, 64, 18), (360, 1074, 60, 12)]:
        svg.add(lotus_pad(svg, rng, cx, cy, rx, ry))
    svg.add(lotus_flower(svg, rng, 118, 976, 1.0))
    svg.add(lotus_flower(svg, rng, 610, 984, 1.05))
    svg.add(lotus_flower(svg, rng, 236, 1004, 0.62))
    svg.add(willow(svg, rng, -40, 150, -20, False))
    svg.add(willow(svg, rng, 570, 760, -20, True))
    svg.grain(520, fmt="png")
    svg.raster("hanoi.webp", 2.0, 78)
    DECIMALS = 1


# ---------------------------------------------------------------- stationery


def lace_edge(svg, rng, a, b, color, outward, d_sc=22):
    """Scalloped crochet edge along a->b, scallops bulging toward `outward` side."""
    ax, ay = a
    bx, by = b
    L = math.dist(a, b)
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = (-uy, ux) if outward > 0 else (uy, -ux)
    n = int(L / d_sc)
    step = L / n
    out = []
    band = [(ax - nx * 3, ay - ny * 3), (bx - nx * 3, by - ny * 3), (bx + nx * 9, by + ny * 9), (ax + nx * 9, ay + ny * 9)]
    out.append(f'<path d="{poly(band)}" fill="{color}"/>')
    for i in range(n):
        cx, cy = ax + ux * step * (i + 0.5) + nx * 8, ay + uy * step * (i + 0.5) + ny * 8
        ang = math.atan2(ny, nx)
        arc = [(cx + step / 2 * math.cos(ang - math.pi / 2 + math.pi * k / 12), cy + step / 2 * math.sin(ang - math.pi / 2 + math.pi * k / 12)) for k in range(13)]
        out.append(f'<path d="{d(wobble(rng, arc, 0.5, 2, False), False)}Z" fill="{color}"/>')
        hx, hy = cx + nx * step * 0.18, cy + ny * step * 0.18
        out.append(f'<circle cx="{f(hx)}" cy="{f(hy)}" r="{f(step * 0.14)}" fill="none" stroke="#ffffff" stroke-opacity="0.35" stroke-width="1.6"/>')
        for k in (-1, 0, 1):
            px, py = cx + nx * step * 0.38 + ux * k * step * 0.2, cy + ny * step * 0.38 + uy * k * step * 0.2
            out.append(f'<circle cx="{f(px)}" cy="{f(py)}" r="1.4" fill="#ffffff" opacity="0.3"/>')
        out.append(f'<circle cx="{f(ax + ux * step * i)}" cy="{f(ay + uy * step * i)}" r="1.6" fill="#ffffff" opacity="0.28"/>')
    return "".join(out)


def envelope():
    rng = random.Random(31)
    W, H, tip = 640, 440, 250
    body = Svg(W, H)
    paper = body.linear([(0, "#7b2f53", 1), (1, "#672747", 1)], 0, 0, 0.3, 1)
    rect = [(0, 0), (W, 0), (W, H), (0, H)]
    blooms = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(60, 160), rng.uniform(40, 110), rng.choice(["#8a3c61", "#5c2140"]), rng.uniform(0.15, 0.3)) for _ in range(8)]
    body.add(wash(body, rng, poly(rect), paper, blooms))
    body.add(ink([(0, H), (W / 2 - 30, tip + 4)], "#a5587b", 2.2, 0.55))
    body.add(ink([(W, H), (W / 2 + 30, tip + 4)], "#a5587b", 2.2, 0.55))
    body.add(ink([(2, H - 2), (W / 2 - 28, tip + 6)], "#3f1529", 1.2, 0.35))
    body.add(ink([(W - 2, H - 2), (W / 2 + 28, tip + 6)], "#3f1529", 1.2, 0.35))
    body.grain(420)
    body.save("envelope.svg")

    flap = Svg(W, tip + 40)
    tri = [(0, 0), (W, 0), (W / 2, tip)]
    flap.add(f'<path d="M0,6 L{W / 2},{tip + 22} L{W},6Z" fill="#2a0c1b" opacity="0.25"/>')
    flap.add(lace_edge(flap, rng, (0, 0), (W / 2, tip), "#55193a", 1))
    flap.add(lace_edge(flap, rng, (W / 2, tip), (W, 0), "#55193a", 1))
    grad = flap.linear([(0, "#80345a", 1), (1, "#8d3e64", 1)])
    flap.add(wash(flap, rng, poly(tri), grad, [(W / 2, 60, 200, 60, "#9a4a70", 0.3), (W / 2, tip - 40, 60, 40, "#6a2747", 0.25)], "#4f1834", 1.2, 0.5))
    flap.grain(420, poly(tri))
    flap.save("envelope-flap.svg")


def seal():
    rng = random.Random(41)
    svg = Svg(200, 200)
    wax = svg.radial([(0, "#fbf6ea", 1), (0.7, "#efe5cf", 1), (1, "#dccdae", 1)], cx=0.45, cy=0.42, fx=0.4, fy=0.35)
    svg.add(f'<path d="{d(blob(rng, 102, 106, 90, 88, 0.05))}" fill="#3c4a2c" opacity="0.18"/>')
    svg.add(wash(svg, rng, d(blob(rng, 100, 100, 90, 88, 0.05)), wax, edge="#cbbb98", edge_w=1.5, edge_op=0.8))
    svg.add('<circle cx="100" cy="100" r="64" fill="none" stroke="#d6c7a6" stroke-width="7"/>')
    svg.add('<circle cx="99" cy="99" r="64" fill="none" stroke="#fffaf0" stroke-width="2" opacity="0.9"/>')
    for k in range(28):
        a = k * math.tau / 28
        svg.add(f'<circle cx="{f(100 + 75 * math.cos(a))}" cy="{f(100 + 75 * math.sin(a))}" r="2.6" fill="#dccdae"/>')
        svg.add(f'<circle cx="{f(99.4 + 75 * math.cos(a))}" cy="{f(99.4 + 75 * math.sin(a))}" r="1.3" fill="#fffaf0" opacity="0.9"/>')
    svg.save("seal.svg")


def lace_frame():
    """9-slice lace border for CSS border-image (slice 48)."""
    rng = random.Random(51)
    S, B = 144, 48
    svg = Svg(S, S)
    color = "#f6f1e5"
    shade = "#cfc4ad"
    for side in range(4):
        g = []
        for i in range(S // 16):
            x = i * 16 + 8
            g.append(f'<path d="M{x - 8},14 A8,8 0 0 1 {x + 8},14 Z" fill="{color}" stroke="{shade}" stroke-width="0.8"/>')
            g.append(f'<circle cx="{x}" cy="10" r="2" fill="none" stroke="{shade}" stroke-width="0.8"/>')
        g.append(f'<rect x="0" y="14" width="{S}" height="{B - 14}" fill="{color}"/>')
        for i in range(S // 12):
            g.append(f'<circle cx="{i * 12 + 6}" cy="24" r="2.4" fill="none" stroke="{shade}" stroke-width="0.9"/>')
            g.append(f'<path d="M{i * 12},34 q3,-5 6,0 t6,0" fill="none" stroke="{shade}" stroke-width="0.8"/>')
        g.append(f'<line x1="0" y1="{B - 4}" x2="{S}" y2="{B - 4}" stroke="{shade}" stroke-width="0.8" stroke-dasharray="2 3"/>')
        svg.add(f'<g transform="rotate({side * 90} {S / 2} {S / 2})">{"".join(g)}</g>')
    for cx, cy in [(B / 2 + 4, B / 2 + 4), (S - B / 2 - 4, B / 2 + 4), (B / 2 + 4, S - B / 2 - 4), (S - B / 2 - 4, S - B / 2 - 4)]:
        svg.add(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="15" fill="{color}" stroke="{shade}" stroke-width="0.9"/>')
        for k in range(8):
            a = k * math.tau / 8
            svg.add(f'<circle cx="{f(cx + 9 * math.cos(a))}" cy="{f(cy + 9 * math.sin(a))}" r="2.6" fill="none" stroke="{shade}" stroke-width="0.8"/>')
        svg.add(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="3" fill="{shade}"/>')
    svg.save("lace-frame.svg")


def stamp():
    rng = random.Random(61)
    W, H = 132, 160
    svg = Svg(W, H)
    edge = f"M0,0H{W}V{H}H0Z"
    holes = "".join(f"M{f(x)},{f(y)}m-4,0a4,4 0 1,0 8,0a4,4 0 1,0 -8,0" for x in range(0, W + 1, 12) for y in (0, H)) + "".join(f"M{f(x)},{f(y)}m-4,0a4,4 0 1,0 8,0a4,4 0 1,0 -8,0" for y in range(12, H, 12) for x in (0, W))
    svg.add(f'<path d="{edge}{holes}" fill="#fbf8f0" fill-rule="evenodd"/>')
    inner = [(12, 12), (W - 12, 12), (W - 12, H - 12), (12, H - 12)]
    sky = svg.linear([(0, "#ecd3d8", 1), (0.6, "#f6e6dd", 1), (1, "#f6efcb", 1)])
    svg.add(f'<rect x="12" y="12" width="{W - 24}" height="{H - 24}" fill="{sky}"/>')
    svg.add(f'<rect x="12" y="104" width="{W - 24}" height="{H - 116}" fill="#a9b083"/>')
    svg.add(ink([(22, 120), (60, 120)], "#f6f1d8", 1.5, 0.6) + ink([(70, 132), (112, 132)], "#f6f1d8", 1.5, 0.6))
    svg.add(turtle_tower(svg, rng, 66, 106, 0.6))
    svg.add(tree(svg, rng, 104, 106, 14))
    svg.add(ink(wobble(rng, inner, 0.4, 6), "#9a8f78", 1.0, 0.8, True))
    svg.save("stamp.svg")


def calla():
    """White calla lily on a long stem: the couple's flower, used as an ornament."""
    rng = random.Random(81)
    W, H = 120, 420
    svg = Svg(W, H)
    stem = [(62, 120), (60, 220), (58, 320), (60, 418)]
    svg.add(ink(stem, LEAF_DARK, 7, 0.95))
    svg.add(ink(stem, LEAF_LIGHT, 2, 0.6))
    svg.add(leaf(svg, rng, 59, 300, -0.55, 120, 16))
    spathe = [(64, 128), (40, 112), (24, 82), (20, 52), (30, 26), (52, 10), (80, 6), (104, 14), (112, 28), (96, 40), (84, 62), (82, 92), (74, 116)]
    white = svg.linear([(0, "#fffdf6", 1), (0.6, "#f4f0e2", 1), (1, "#ddd8bf", 1)], 0, 0, 1, 1)
    svg.add(wash(svg, rng, d(wobble(rng, spathe, 0.8, 4)), white, [(70, 60, 26, 40, "#e9e3cc", 0.5), (40, 70, 14, 30, "#ffffff", 0.6)], "#b9b394", 1.2, 0.8))
    throat = [(66, 120), (52, 96), (50, 60), (62, 34), (84, 26), (78, 48), (72, 80), (72, 110)]
    svg.add(f'<path d="{d(throat)}" fill="#cfd1a8" opacity="0.55"/>')
    svg.add(ink([(64, 114), (62, 80), (66, 52)], "#e0b64a", 7, 0.95))
    svg.add(ink([(36, 100), (32, 70), (40, 40)], "#c9c3a6", 1, 0.7))
    svg.save("calla.svg")


def paper_texture():
    """Tileable warm paper grain; multiplied over art and sections in CSS."""
    rng = random.Random(71)
    size = 320
    noise = Image.effect_noise((size, size), 22).filter(ImageFilter.GaussianBlur(0.6))
    mottle = Image.effect_noise((size // 16, size // 16), 40).resize((size, size), Image.BICUBIC).filter(ImageFilter.GaussianBlur(10))
    tile = Image.new("L", (size * 3, size * 3))
    for i in range(3):
        for j in range(3):
            tile.paste(Image.blend(noise, mottle, 0.4), (i * size, j * size))
    tile = tile.filter(ImageFilter.GaussianBlur(0.5)).crop((size, size, size * 2, size * 2))
    px = tile.load()
    for _ in range(140):
        x, y = rng.randrange(size), rng.randrange(size)
        a = rng.uniform(0, math.pi)
        for t in range(rng.randint(6, 18)):
            xx, yy = int(x + t * math.cos(a)) % size, int(y + t * math.sin(a)) % size
            px[xx, yy] = max(0, px[xx, yy] - 18)
    lo, hi = tile.getextrema()
    out = tile.point(lambda v: round(222 + (v - lo) * 33 / max(1, hi - lo)))
    rgb = Image.merge("RGB", (out, out.point(lambda v: v - 2), out.point(lambda v: v - 7)))
    rgb.save(OUT / "paper.webp", "WEBP", quality=92)
    png = io.BytesIO()
    rgb.save(png, "PNG")
    PAPER["webp"] = (OUT / "paper.webp").read_bytes()
    PAPER["png"] = png.getvalue()
    print(f"assets/art/paper.webp  {(OUT / 'paper.webp').stat().st_size // 1024} KB")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    paper_texture()
    door_leaf(False, 101)
    door_leaf(True, 202)
    frame()
    hanoi()
    envelope()
    seal()
    lace_frame()
    stamp()
    calla()
