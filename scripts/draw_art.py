"""Generate procedural watercolor & luxury stationery art in assets/art.

Everything is built deterministically with seeded randomness. Painterly character
comes from multi-tier ruffled petals, translucent watercolor blooms, cut-paper
bevel highlights, and a mathematically seamless periodic cotton-paper texture.

Complex animated and botanical pieces are rasterized to high-DPI WebP via resvg
so mobile browsers animate them smoothly on the GPU without SVG re-raster stalls.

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

# Palette sampled directly from the couple's color deck and luxury stationery references:
# olive/moss green, deep rose-red / burgundy, dusty blush pink, ivory, antique champagne gold.
OLIVE = "#5f6b3a"
OLIVE_LIGHT = "#7d8856"
OLIVE_MID = "#6b7646"
OLIVE_DARK = "#455025"
OLIVE_DEEP = "#343d1b"
LATTICE = "#8b9260"
SPRIG = "#7c8551"

ROSE_RED = "#5c0e29"
ROSE_DEEP = "#3e0619"
ROSE_MID = "#781c3d"
ROSE_BRIGHT = "#9b3356"
ROSE_BLUSH = "#dfbac5"
ROSE_PETAL = "#eed5dc"
ROSE_PALE = "#f9eff2"

RIBBON = "#d3839b"
RIBBON_LIGHT = "#f0c8d4"
RIBBON_DARK = "#a15069"
RIBBON_DEEP = "#7c364d"

LEAF = "#536434"
LEAF_LIGHT = "#88965d"
LEAF_DARK = "#36441f"
GOLD = "#c7a45a"
GOLD_LIGHT = "#ecd59c"
GOLD_DARK = "#856728"

BRIDGE = "#962835"
BRIDGE_DARK = "#681622"
STONE = "#decda7"
STONE_DARK = "#bca67c"
STONE_INK = "#6a5c49"

DECIMALS = 1
PAPER = {}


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


def resample(poly_pts, step, closed):
    pts = []
    pairs = list(zip(poly_pts, poly_pts[1:] + ([poly_pts[0]] if closed else [])))
    for a, b in pairs:
        n = max(1, round(math.dist(a, b) / step))
        pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    if not closed:
        pts.append(poly_pts[-1])
    return pts


def wobble(rng, poly_pts, amp, step=5, closed=True, freq=0.05):
    pts = resample(poly_pts, step, closed)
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


def ellipse_pts(cx, cy, rx, ry, n=36, start=0.0, end=math.tau):
    return [(cx + rx * math.cos(start + (end - start) * i / n), cy + ry * math.sin(start + (end - start) * i / n)) for i in range(n + (0 if end - start >= math.tau else 1))]


def blob(rng, cx, cy, rx, ry, amp=0.18, rot=0.0):
    pts = ellipse_pts(0, 0, rx, ry, 32)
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

    def clip(self, path_d, evenodd=False):
        cid = self.uid("c")
        rule = ' clip-rule="evenodd"' if evenodd else ""
        self.defs.append(f'<clipPath id="{cid}"><path d="{path_d}"{rule}/></clipPath>')
        return f"url(#{cid})"

    def symbol(self, key, build):
        if key not in self.cache:
            sid = self.uid("s")
            self.defs.append(f'<g id="{sid}">{build()}</g>')
            self.cache[key] = sid
        return self.cache[key]

    def grain(self, tile, clip_d=None, opacity=0.85, fmt="png", evenodd=False):
        if ("paper", tile, fmt) not in self.cache:
            data = base64.b64encode(PAPER[fmt]).decode()
            pid = self.uid("p")
            self.defs.append(f'<pattern id="{pid}" width="{tile}" height="{tile}" patternUnits="userSpaceOnUse"><image href="data:image/{fmt};base64,{data}" width="{tile}" height="{tile}"/></pattern>')
            self.cache[("paper", tile, fmt)] = pid
        pid = self.cache[("paper", tile, fmt)]
        clip = f' clip-path="{self.clip(clip_d, evenodd)}"' if clip_d else ""
        self.add(f'<rect width="{self.w}" height="{self.h}" fill="url(#{pid})" opacity="{opacity}" style="mix-blend-mode:multiply"{clip}/>')

    def markup(self):
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}">'
            f'<defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>\n'
        )

    def save(self, name):
        svg = self.markup()
        (OUT / name).write_text(svg, encoding="utf-8")
        print(f"assets/art/{name}  {len(svg) // 1024} KB")

    def raster(self, name, zoom, quality=84):
        png = bytes(resvg_py.svg_to_bytes(svg_string=self.markup(), zoom=zoom))
        im = Image.open(io.BytesIO(png))
        if im.mode == "RGBA" and im.getextrema()[3][0] == 255:
            im = im.convert("RGB")
        im.save(OUT / name, "WEBP", quality=quality, method=6)
        print(f"assets/art/{name}  {im.width}x{im.height}  {(OUT / name).stat().st_size // 1024} KB")


def wash(svg, rng, shape_d, fill, blooms=(), edge=None, edge_w=1.3, edge_op=0.5, opacity=1.0):
    op_attr = f' opacity="{opacity}"' if opacity != 1 else ""
    if not blooms and edge:
        return f'<path d="{shape_d}" fill="{fill}" stroke="{edge}" stroke-width="{edge_w}" stroke-opacity="{edge_op}" stroke-linejoin="round"{op_attr}/>'
    parts = [f'<path d="{shape_d}" fill="{fill}"{op_attr}/>']
    if blooms:
        cid = svg.clip(shape_d)
        parts.append(f'<g clip-path="{cid}">')
        for cx, cy, rx, ry, color, op in blooms:
            parts.append(f'<path d="{d(blob(rng, cx, cy, rx, ry, 0.24, rng.uniform(0, 3)))}" fill="{color}" opacity="{op}"/>')
        parts.append("</g>")
    if edge:
        parts.append(f'<path d="{shape_d}" fill="none" stroke="{edge}" stroke-width="{edge_w}" stroke-opacity="{edge_op}" stroke-linejoin="round"/>')
    return "".join(parts)


def ink(pts, color=OLIVE_DARK, w=1.5, op=0.85, closed=False):
    return f'<path d="{d(pts, closed)}" fill="none" stroke="{color}" stroke-width="{w}" stroke-opacity="{op}" stroke-linecap="round" stroke-linejoin="round"/>'


def rotate(pts, ang, ox=0, oy=0):
    c, s = math.cos(ang), math.sin(ang)
    return [(ox + x * c - y * s, oy + x * s + y * c) for x, y in pts]


# ---------------------------------------------------------------- botanicals: garden roses & peonies


def leaf(svg, rng, x, y, ang, length, width, colors=(LEAF, LEAF_LIGHT, LEAF_DARK)):
    """Painterly olive / rose leaf with subtle midrib and side veins."""
    base, light, dark = colors
    variant = rng.randrange(3)

    def build():
        r = random.Random(variant * 97 + len(base))
        w = 100 * width / length
        local = [(w * math.sin(math.pi * i / 8) ** 0.78 * (1 - 0.18 * i / 8), -100 * i / 8) for i in range(9)]
        left = [(-px * r.uniform(0.84, 1.0), py) for px, py in reversed(local[1:-1])]
        grad = svg.linear([(0, light, 1), (0.6, base, 1), (1, dark, 1)], 0, 0, 1, 1)
        body = f'<path d="{d(local + left)}" fill="{grad}" stroke="{dark}" stroke-width="{f(95 / length)}" stroke-opacity="0.5"/>'
        rib = f'<path d="M0,-4 Q{f(w * 0.08)},-50 0,-93" fill="none" stroke="{light}" stroke-width="{f(85 / length)}" stroke-opacity="0.65"/>'
        return body + rib

    sid = svg.symbol(("leaf", colors, variant, round(width / length, 2)), build)
    return f'<use href="#{sid}" transform="translate({f(x)} {f(y)}) rotate({f(math.degrees(ang))}) scale({f(length / 100 + 0.004)})"/>'


def eucalyptus_branch(svg, rng, x, y, ang, length, pairs=5, colors=("#6a7948", "#98a472", "#47542b")):
    """Soft arching eucalyptus/olive sprig with paired rounded leaves."""
    out = []
    curve = rotate([(0, 0), (length * 0.06, -length * 0.45), (-length * 0.04, -length)], ang, x, y)
    out.append(ink(curve, colors[2], 1.5, 0.75))
    for i in range(1, pairs + 1):
        t = i / (pairs + 0.4)
        bx = x + (curve[2][0] - x) * t + math.sin(t * math.pi) * length * 0.04 * math.cos(ang)
        by = y + (curve[2][1] - y) * t + math.sin(t * math.pi) * length * 0.04 * math.sin(ang)
        sz = (1.05 - 0.45 * t) * length * 0.18
        for side in (-1, 1):
            la = ang + side * (0.72 + rng.uniform(-0.1, 0.1))
            out.append(leaf(svg, rng, bx, by, la, sz * 1.45, sz * 0.72, colors))
    out.append(leaf(svg, rng, curve[2][0], curve[2][1], ang, length * 0.2, length * 0.1, colors))
    return "".join(out)


def garden_rose(svg, rng, cx, cy, size, palette="burgundy", rot=0.0):
    """Multi-tiered painterly English garden rose / peony in burgundy, blush, ivory, or tonal olive."""
    palettes = {
        # (core_deep, mid_dark, mid, outer_light, rim, edge_stroke)
        "burgundy": ("#2b0310", "#4b0a20", "#6f1736", "#9a3556", "#c6738e", "#3a0617"),
        "wine": ("#3a0516", "#5c112b", "#832445", "#b25171", "#da98ae", "#4a0a20"),
        "blush": ("#9b4f67", "#c47c93", "#dfb0bf", "#efd4dc", "#fbf2f5", "#a45c73"),
        "ivory": ("#b89b72", "#d7c3a1", "#ece0ca", "#f7f1e5", "#fffdf8", "#b49f7e"),
        "olive_tonal": ("#4d572c", "#5d6838", "#6d7846", "#838e5b", "#9ca674", "#444e26"),
        "rose_tonal": ("#3a0417", "#4f0921", "#661230", "#7e1d3f", "#9c3457", "#350415"),
    }
    c_deep, c_dark, c_mid, c_light, c_rim, c_edge = palettes[palette]
    out = []

    def cupped_petal(angle, rad, p_w, p_h, g_fill, rim_op=0.45):
        # Soft heart/scallop cupped rose petal
        pts = [
            (0, 0),
            (-p_w * 0.72, -p_h * 0.28),
            (-p_w * 0.96, -p_h * 0.74),
            (-p_w * 0.42, -p_h * 1.03),
            (0, -p_h * 0.95),
            (p_w * 0.44, -p_h * 1.02),
            (p_w * 0.95, -p_h * 0.72),
            (p_w * 0.70, -p_h * 0.26),
        ]
        pts = [(px, py - rad) for px, py in wobble(rng, pts, p_h * 0.035, step=max(3, p_h / 6))]
        rpts = rotate(pts, angle, cx, cy)
        pd = d(rpts)
        res = f'<path d="{pd}" fill="{g_fill}" stroke="{c_edge}" stroke-width="{f(max(0.6, size * 0.014))}" stroke-opacity="0.38"/>'
        # Luminous ruffled highlight along outer petal lip
        lip = rotate(pts[2:7], angle, cx, cy)
        res += f'<path d="{d(lip, False)}" fill="none" stroke="{c_rim}" stroke-width="{f(max(0.8, size * 0.02))}" stroke-opacity="{rim_op}" stroke-linecap="round"/>'
        return res

    # Tier 1: Outer lush ruffled guard petals (6-7 petals)
    g1 = svg.radial([(0, c_dark, 1), (0.55, c_mid, 1), (0.88, c_light, 1), (1, c_rim, 1)], cx=0.5, cy=0.72, r=0.72)
    n1 = 7
    for k in range(n1):
        a = rot + k * math.tau / n1 + rng.uniform(-0.14, 0.14)
        out.append(cupped_petal(a, size * 0.12, size * 0.48 * rng.uniform(0.92, 1.08), size * 0.88 * rng.uniform(0.92, 1.06), g1, 0.5))

    # Tier 2: Mid overlapping petals (6 petals, rotated)
    g2 = svg.radial([(0, c_deep, 1), (0.48, c_dark, 1), (0.85, c_mid, 1), (1, c_light, 1)], cx=0.5, cy=0.72, r=0.7)
    n2 = 6
    for k in range(n2):
        a = rot + 0.48 + k * math.tau / n2 + rng.uniform(-0.15, 0.15)
        out.append(cupped_petal(a, size * 0.08, size * 0.40 * rng.uniform(0.9, 1.08), size * 0.66 * rng.uniform(0.92, 1.06), g2, 0.42))

    # Tier 3: Inner cupped petals (5 petals)
    g3 = svg.radial([(0, c_deep, 1), (0.55, c_dark, 1), (1, c_mid, 1)], cx=0.5, cy=0.7, r=0.68)
    n3 = 5
    for k in range(n3):
        a = rot + 0.95 + k * math.tau / n3 + rng.uniform(-0.16, 0.16)
        out.append(cupped_petal(a, size * 0.04, size * 0.29, size * 0.45, g3, 0.38))

    # Tight velvet rosette heart built from tiny overlapping cupped petals (no wire lines)
    g4 = svg.radial([(0, c_deep, 1), (0.62, c_dark, 1), (1, c_light, 1)], cx=0.5, cy=0.72, r=0.68)
    for k in range(4):
        a = rot + 1.4 + k * math.tau / 4 + rng.uniform(-0.14, 0.14)
        out.append(cupped_petal(a, size * 0.02, size * 0.18, size * 0.28, g4, 0.45))
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(size * 0.09)}" fill="{c_deep}" opacity="0.9"/>')
    out.append(f'<circle cx="{f(cx - size * 0.02)}" cy="{f(cy - size * 0.02)}" r="{f(size * 0.045)}" fill="{c_mid}" opacity="0.65"/>')
    return "".join(out)


def rosebud(svg, rng, x, y, ang, size, palette="burgundy"):
    """Closed garden rosebud with sepals."""
    colors = {
        "burgundy": ("#4a091f", "#7d1e3f", "#b65a78"),
        "blush": ("#b4657d", "#e3b3c2", "#f6e5ea"),
        "ivory": ("#c9b38f", "#eee3cf", "#fdfaf3"),
    }[palette]
    grad = svg.linear([(0, colors[2], 1), (0.55, colors[1], 1), (1, colors[0], 1)], 0, 0, 0, 1)
    bud = rotate([(0, 0), (-size * 0.45, -size * 0.45), (-size * 0.34, -size * 1.15), (0, -size * 1.45), (size * 0.34, -size * 1.15), (size * 0.45, -size * 0.45)], ang, x, y)
    out = [f'<path d="{d(bud)}" fill="{grad}" stroke="{colors[0]}" stroke-width="0.9" stroke-opacity="0.5"/>']
    for side in (-1, 1):
        sep = rotate([(0, 4), (side * size * 0.36, -size * 0.25), (side * size * 0.52, -size * 0.85), (side * size * 0.16, -size * 0.35)], ang, x, y)
        out.append(f'<path d="{d(sep)}" fill="{LEAF_DARK}" opacity="0.9"/>')
    return "".join(out)


def berry_sprig(svg, rng, x, y, ang, length):
    """Delicate dark-plum hypericum / scabiosa buds for garden bouquet texture."""
    tip = rotate([(0, 0), (length * 0.1, -length * 0.5), (0, -length)], ang, x, y)
    out = [ink(tip, LEAF_DARK, 1.3, 0.75)]
    for bx, by, r in [(0, -length, 5.2), (-10, -length * 0.78, 4.4), (11, -length * 0.68, 4.6), (-8, -length * 0.48, 3.8)]:
        px, py = rotate([(bx, by)], ang, x, y)[0]
        out.append(ink([tip[1], (px, py)], LEAF_DARK, 1.0, 0.65))
        out.append(f'<circle cx="{f(px)}" cy="{f(py)}" r="{f(r)}" fill="{ROSE_DEEP}"/>')
        out.append(f'<circle cx="{f(px - r * 0.28)}" cy="{f(py - r * 0.28)}" r="{f(r * 0.35)}" fill="{ROSE_BLUSH}" opacity="0.55"/>')
    return "".join(out)


def arch_lily_cluster(svg: Svg, rng: random.Random, mirror: bool) -> str:
    """A pair of rolled calla spathes and two open, recurved trumpet lilies."""
    cup = svg.linear([(0, "#ac5866", 1), (.27, "#73283d", 1), (.73, "#4e172b", 1), (1, "#9d4056", 1)], 0, 0, 1, .6)
    fold = svg.linear([(0, "#bd7580", 1), (.22, "#983b57", 1), (.63, "#701d38", 1), (1, "#4c1c30", 1)], 0, .1, .9, .8)
    calla = f'''
        <path d="M1 1 C-5 -3 -9 -12 -12 -23 C-15 -32 -23 -40 -21 -42
                 C-18 -47 -8 -44 1 -47 C11 -50 16 -61 19 -62 C16 -52 23 -43 19 -31
                 C16 -21 9 -12 7 -4 Q5 1 1 1Z" fill="{cup}" stroke="#68253d" stroke-width=".8"/>
        <path d="M-20 -42 C-13 -44 -7 -41 0 -43 C8 -45 15 -52 18 -59
                 C15 -47 16 -38 11 -31 C5 -21 -6 -19 -12 -28Z" fill="#391924" opacity=".8"/>
        <path d="M-1 -24 Q-4 -46 -1 -48 Q2 -49 3 -44 L4 -25Z" fill="#c59a60"/>
        <path d="M-1 -44 Q0 -46 1 -44" stroke="#f1d6a5" fill="none" stroke-width="1.5"/>
        <path d="M-21 -42 C-13 -30 -5 -29 3 -30 C12 -31 17 -38 18 -43
                 C19 -32 10 -24 7 -15 Q4 -7 5 0 C-4 0 -9 -12 -13 -24 Q-15 -33 -21 -42Z" fill="{fold}"/>
        <path d="M-21 -42 C-13 -31 -5 -28 3 -30 Q15 -31 18 -43 M1 -47 Q13 -52 19 -62"
              fill="none" stroke="#dfabb0" stroke-width="1.05" stroke-linecap="round" opacity=".85"/>
        <path d="M-11 -28 Q-6 -23 -4 -13 M13 -31 Q6 -24 3 -13" fill="none" stroke="#ce7b8b" opacity=".48"/>
    '''
    petal = svg.radial([(0, "#b77583", 1), (.32, "#ddaab1", 1), (.69, "#f5dedb", 1), (1, "#fff5e5", 1)], .5, .82, .76)
    # Each tepal has its own silhouette, from the foreshortened side lips to the long lower tongue.
    lily = []
    for angle, sx, sy, curl in [(134, .85, .75, 4), (-103, 1, .88, 8), (11, .83, 1, 9),
                                 (71, .86, 1.03, 6), (-46, 1.03, .95, 4), (175, .91, 1.13, 9)]:
        lily.append(f'''<g transform="rotate({angle}) scale({sx} {sy})">
            <path d="M0 2 C-2 -6 -12 -15 -10 -24 Q-10 -31 {-curl} -36
                     Q-7 -32 -1 -29 C11 -23 10 -12 4 -4Z" fill="{petal}" stroke="#c49f99" stroke-width=".75"/>
            <path d="M1 -1 Q4 -16 -4 -27 M-1 -4 Q-4 -14 -7 -18" fill="none" stroke="#bd8591" opacity=".58" stroke-width=".85"/>
            <path d="M-9 -28 Q-8 -32 {-curl} -36 Q-5 -30 -1 -29" fill="#f3e5d7"/>
        </g>''')
    for x, y in [(-7, -9), (-1, -12), (4, -10), (8, -5), (-6, -3)]:
        lily.append(f'<path d="M1 2 Q{x / 2} -2 {x} {y}" fill="none" stroke="#9b7751" stroke-width=".9"/>'
                    f'<ellipse cx="{x}" cy="{y}" rx="1.2" ry="2.1" fill="#80553c" transform="rotate(-34 {x} {y})"/>')
    sprigs = ['<path d="M41 204 Q61 167 79 135 T136 76 M57 177 Q86 116 93 79 M72 146 Q72 116 54 100" '
              'fill="none" stroke="#7b8058" stroke-width="2.3" stroke-linecap="round"/>']
    for x, y, a, length, width in [(77, 134, -.76, 63, 8), (79, 132, .45, 70, 7), (94, 111, 1.06, 49, 7),
                                    (71, 151, -1.28, 44, 8), (59, 172, -2.83, 43, 6), (64, 158, 2.82, 50, 5)]:
        sprigs.append(leaf(svg, rng, x, y, a, length, width, ("#798254", "#a9af79", "#586344")))
    sprigs.extend([
        f'<g transform="translate(93 105) rotate(16) scale(.71)">{calla}</g>',
        f'<g transform="translate(73 128) rotate(-23) scale(.89)">{calla}</g>',
        f'<g transform="translate(116 107) rotate(64) scale(.59 .49)">{"".join(lily)}</g>',
        f'<g transform="translate(72 151) rotate(-20) scale(.82 .75)">{"".join(lily)}</g>',
    ])
    transform = f'translate({svg.w} 0) scale(-1 1) rotate(3 76 129)' if mirror else 'rotate(-2 76 129)'
    return f'<g transform="{transform}">{"".join(sprigs)}</g>'


def sprig(svg, rng, x, y, length, horizontal):
    out = []
    n = int(length / 16)
    for i in range(n):
        t = i * 16 + 6
        side = 1 if i % 2 else -1
        bx, by, a = (x + t, y, math.pi / 2 - 0.88 * side) if horizontal else (x, y + t, math.pi - 0.88 * side)
        out.append(leaf(svg, rng, bx, by, a + rng.uniform(-0.1, 0.1), rng.uniform(18, 21), 7.2, (SPRIG, "#a8b080", OLIVE_DARK)))
    stem = [(x, y), (x + length, y)] if horizontal else [(x, y), (x, y + length)]
    out.append(ink(wobble(rng, stem, 0.7, 8, False), OLIVE_DARK, 1.3, 0.6))
    return "".join(out)


# ---------------------------------------------------------------- laser-cut olive lace doors + blush silk bow

FW, FH = 720, 1040
DX, DY, DW, DH = 54, 134, 612, 906
ARCH = 190
LEAF_W = DW / 2  # 306


def leaf_outline_pts(w, h, arch, mirror, inset=0.0):
    """Outer or inset arched door-leaf boundary."""
    pts = [(inset, h - inset), (inset, arch)]
    rx = w - inset
    ry = arch - inset
    pts += [(w + rx * math.cos(t), arch + ry * math.sin(t)) for t in [math.pi + (math.pi / 2) * i / 28 for i in range(1, 29)]]
    pts += [(w - inset * 0.5, h - inset)]
    return [((w - x) if mirror else x, y) for x, y in pts]


def filigree_cutout_paths(w, h, arch, mirror):
    """Build intricate symmetrical laser-cut baroque lace openwork cutouts (evenodd holes).

    Laser-cut olive gatefold filigree pattern:
    architectural stepped top-arch frame, scrolled S-volutes, quatrefoil/damask
    medallions, and delicate scalloped eyelets cut clean through the olive cardstock.
    """
    mx = (lambda x: w - x) if mirror else (lambda x: x)

    def pt(x, y):
        return f"{f(mx(x))},{f(y)}"

    def rrect(x0, y0, x1, y1, r=10):
        # Rounded rectangle path (handles mirroring cleanly)
        a, b = sorted((mx(x0), mx(x1)))
        r = min(r, (b - a) / 2, (y1 - y0) / 2)
        return (
            f"M{f(a + r)},{f(y0)}H{f(b - r)}Q{f(b)},{f(y0)} {f(b)},{f(y0 + r)}"
            f"V{f(y1 - r)}Q{f(b)},{f(y1)} {f(b - r)},{f(y1)}"
            f"H{f(a + r)}Q{f(a)},{f(y1)} {f(a)},{f(y1 - r)}"
            f"V{f(y0 + r)}Q{f(a)},{f(y0)} {f(a + r)},{f(y0)}Z"
        )

    def circle_hole(cx, cy, r):
        x = mx(cx)
        return f"M{f(x - r)},{f(cy)}a{f(r)},{f(r)} 0 1,0 {f(2 * r)},0a{f(r)},{f(r)} 0 1,0 {f(-2 * r)},0Z"

    def oval_hole(cx, cy, rx, ry, rot_deg=0):
        pts = ellipse_pts(0, 0, rx, ry, 20)
        ang = math.radians(-rot_deg if mirror else rot_deg)
        rpts = rotate(pts, ang, mx(cx), cy)
        return d(rpts, True)

    def teardrop(cx, cy, rx, ry, rot_deg=0):
        raw = [(0, -ry), (rx * 0.85, -ry * 0.15), (rx * 0.65, ry * 0.68), (0, ry), (-rx * 0.65, ry * 0.68), (-rx * 0.85, -ry * 0.15)]
        ang = math.radians(-rot_deg if mirror else rot_deg)
        return d(rotate(raw, ang, mx(cx), cy), True)

    def diamond_scallop(cx, cy, rx, ry):
        # Baroque pointed quatrefoil cutout
        pts = [
            (0, -ry),
            (rx * 0.38, -ry * 0.42),
            (rx, 0),
            (rx * 0.38, ry * 0.42),
            (0, ry),
            (-rx * 0.38, ry * 0.42),
            (-rx, 0),
            (-rx * 0.38, -ry * 0.42),
        ]
        return d([(mx(cx + x), cy + y) for x, y in pts], True)

    holes = []

    # 1. Arch crown geometric fretwork windows
    # Curved fan cutouts following the arch curve from theta=pi to 1.5*pi
    for k in range(5):
        t0 = math.pi + 0.08 + k * 0.285
        t1 = t0 + 0.215
        r_in, r_out = 0.56, 0.82
        arc_pts = []
        for i in range(7):
            t = t0 + (t1 - t0) * i / 6
            arc_pts.append((w + (w - 16) * r_out * math.cos(t), arch + (arch - 14) * r_out * math.sin(t)))
        for i in range(6, -1, -1):
            t = t0 + (t1 - t0) * i / 6
            arc_pts.append((w + (w - 16) * r_in * math.cos(t), arch + (arch - 14) * r_in * math.sin(t)))
        holes.append(d([(mx(x), y) for x, y in arc_pts], True))

    # Inner arch rose-window petal cutouts beneath the geometric fan
    for k in range(4):
        t = math.pi + 0.20 + k * 0.36
        cx = w + (w - 28) * 0.35 * math.cos(t)
        cy = arch + (arch - 22) * 0.35 * math.sin(t)
        holes.append(teardrop(cx, cy, 18, 30, math.degrees(t) + 90))
    holes.append(circle_hole(w - 30, arch - 12, 16))

    # 2. Vertical side-border lace eyelets along hinge and meeting-seam rails
    #    (skip meeting-seam cutouts near y=420..520 to leave a solid boss for the brass door handle)
    for y in range(215, 865, 42):
        holes.append(oval_hole(28, y, 7, 13))
        holes.append(circle_hole(28, y + 21, 4.2))
        if not (410 <= y <= 515):
            holes.append(oval_hole(w - 22, y, 6.5, 12))
            holes.append(circle_hole(w - 22, y + 21, 4.0))

    # 3. Five delicate stacked baroque lace scroll medallions down the leaf body
    # Fine filigree scrollwork and curved lace cartouches.
    mid_x = (46 + (w - 36)) / 2
    for row, cy in enumerate([256, 386, 516, 646, 776]):
        # Central oval lace cartouche surrounded by fine filigree scroll cutouts
        holes.append(oval_hole(mid_x, cy, 24, 30, 0))
        for sx in (-1, 1):
            # Side crescent-scroll openings embracing the central oval
            holes.append(teardrop(mid_x + sx * 48, cy, 18, 28, sx * 90))
            holes.append(oval_hole(mid_x + sx * 80, cy, 11, 20, 0))
            for sy in (-1, 1):
                # Keep a solid olive-cardstock boss behind the brass door knob (x ~ w-48, y ~ 468)
                if sx == 1 and ((row == 1 and sy == 1) or (row == 2 and sy == -1)):
                    continue
                holes.append(teardrop(mid_x + sx * 36, cy + sy * 38, 12, 22, sx * sy * 48 + (180 if sy > 0 else 0)))
                holes.append(teardrop(mid_x + sx * 72, cy + sy * 36, 11, 19, sx * sy * -35 + (180 if sy > 0 else 0)))
                holes.append(circle_hole(mid_x + sx * 94, cy + sy * 44, 6.5))
        # Vertical fleur-de-lis crown eyelets top & bottom of each cartouche
        holes.append(teardrop(mid_x, cy - 48, 10, 14, 0))
        holes.append(teardrop(mid_x, cy + 48, 10, 14, 180))
        if row < 4:
            by = cy + 65
            holes.append(diamond_scallop(mid_x, by, 18, 11))
            holes.append(oval_hole(mid_x - 42, by, 14, 7, 0))
            holes.append(oval_hole(mid_x + 42, by, 14, 7, 0))
            holes.append(circle_hole(mid_x - 74, by, 6))
            holes.append(circle_hole(mid_x + 74, by, 6))

    # 4. Bottom horizontal lace hem cutouts
    for x in range(62, int(w - 46), 34):
        holes.append(teardrop(x, h - 42, 9, 16, 180))
    return " ".join(holes)


def door_leaf(mirror, seed):
    """Olive-green laser-cut baroque filigree lace arched door leaf (transparent openwork)."""
    rng = random.Random(seed)
    w, h = LEAF_W, DH
    svg = Svg(round(w), h)

    outer_pts = leaf_outline_pts(w, h, ARCH, mirror, 0)
    outer_d = d(outer_pts, True)
    holes_d = filigree_cutout_paths(w, h, ARCH, mirror)
    lace_d = f"{outer_d} {holes_d}"

    # 1. Cut-paper thickness shadow (slight downward/inward dark-olive bevel visible inside cutouts)
    dx_sh = 2.2 if not mirror else -2.2
    svg.add(f'<g transform="translate({f(dx_sh)} 2.8)"><path d="{lace_d}" fill="{OLIVE_DEEP}" fill-rule="evenodd" opacity="0.65"/></g>')

    # 2. Main olive-moss cardstock body with rich directional lighting & mottled paper washes
    base_grad = svg.linear([(0, OLIVE_LIGHT, 1), (0.35, OLIVE_MID, 1), (0.82, OLIVE, 1), (1, OLIVE_DARK, 1)], 0 if not mirror else 1, 0, 1 if not mirror else 0, 1)
    cid = svg.clip(lace_d, evenodd=True)
    svg.add(f'<path d="{lace_d}" fill="{base_grad}" fill-rule="evenodd"/>')
    svg.add(f'<g clip-path="{cid}">')
    for _ in range(10):
        cx, cy = rng.uniform(20, w - 20), rng.uniform(80, h - 60)
        svg.add(f'<path d="{d(blob(rng, cx, cy, rng.uniform(55, 130), rng.uniform(70, 160), 0.25))}" fill="{rng.choice([OLIVE_LIGHT, OLIVE_DARK, "#76824e"])}" opacity="{rng.uniform(0.08, 0.16):.2f}"/>')
    # Subtle warm gold-embossed vertical framing rail & decorative damask stroke highlights on the solid ribs
    seam_x = w - 6 if not mirror else 6
    hinge_x = 12 if not mirror else w - 12
    svg.add(f'<line x1="{f(seam_x)}" y1="6" x2="{f(seam_x)}" y2="{h - 6}" stroke="{GOLD_LIGHT}" stroke-width="1.4" stroke-opacity="0.35"/>')
    svg.add(f'<line x1="{f(hinge_x)}" y1="{ARCH}" x2="{f(hinge_x)}" y2="{h - 6}" stroke="{OLIVE_DEEP}" stroke-width="1.5" stroke-opacity="0.45"/>')
    svg.add("</g>")

    # 3. Delicate paper-cut edge stroke around every cutout so lace reads crisply against the glowing scene
    svg.add(f'<path d="{lace_d}" fill="none" stroke="{OLIVE_DEEP}" stroke-width="1.4" stroke-opacity="0.58" fill-rule="evenodd"/>')
    svg.add(f'<path d="{outer_d}" fill="none" stroke="{GOLD_LIGHT}" stroke-width="1.1" stroke-opacity="0.38"/>')

    svg.grain(520, lace_d, opacity=0.72, fmt="png", evenodd=True)

    # 4. Sculpted antique brass backplate escutcheon, round doorknob, and hanging ring knocker
    kx = (w - 46) if not mirror else 46
    ky = 460
    # Solid olive backing medallion behind the hardware so lace never shows underneath the plate
    plate_bg = ellipse_pts(kx, ky + 14, 26, 52, 28)
    svg.add(f'<path d="{d(plate_bg)}" fill="{OLIVE}" stroke="{OLIVE_DEEP}" stroke-width="1.5"/>')
    # Ornate antique brass backplate with subtle drop shadow
    plate = ellipse_pts(kx, ky + 12, 18, 42, 28)
    plate_sh = ellipse_pts(kx + (2 if not mirror else -2), ky + 15, 18, 42, 28)
    brass_plate = svg.linear([(0, GOLD_LIGHT, 1), (0.45, GOLD, 1), (1, GOLD_DARK, 1)], 0, 0, 1, 1)
    svg.add(f'<path d="{d(plate_sh)}" fill="#1f250e" opacity="0.35"/>')
    svg.add(f'<path d="{d(plate)}" fill="{brass_plate}" stroke="#5f4717" stroke-width="1.4"/>')
    svg.add(f'<path d="{d(ellipse_pts(kx, ky + 12, 13, 35, 24))}" fill="none" stroke="#f7e8be" stroke-width="0.9" stroke-opacity="0.75"/>')
    # Hanging brass ring knocker
    svg.add(f'<circle cx="{f(kx + (1.5 if not mirror else -1.5))}" cy="{ky + 29}" r="14.5" fill="none" stroke="#1f250e" stroke-width="4.2" stroke-opacity="0.32"/>')
    svg.add(f'<circle cx="{f(kx)}" cy="{ky + 27}" r="14.5" fill="none" stroke="{GOLD_DARK}" stroke-width="4.6"/>')
    svg.add(f'<circle cx="{f(kx)}" cy="{ky + 27}" r="14.5" fill="none" stroke="{GOLD_LIGHT}" stroke-width="1.8" stroke-opacity="0.88"/>')
    # Sculpted round brass doorknob
    svg.add(f'<circle cx="{f(kx + (1.5 if not mirror else -1.5))}" cy="{ky + 3}" r="14.5" fill="#1f250e" opacity="0.32"/>')
    knob = svg.radial([(0, "#fbf0cf", 1), (0.42, GOLD_LIGHT, 1), (0.78, GOLD, 1), (1, "#6a4f1b", 1)], cx=0.38, cy=0.34, r=0.66, fx=0.32, fy=0.28)
    svg.add(f'<circle cx="{f(kx)}" cy="{ky}" r="14.5" fill="{knob}" stroke="#5c4314" stroke-width="1.5"/>')
    svg.add(f'<circle cx="{f(kx)}" cy="{ky}" r="9.5" fill="none" stroke="#fbf0cf" stroke-width="0.9" stroke-opacity="0.65"/>')

    svg.raster(f"door-{'right' if mirror else 'left'}.webp", 1.75, quality=86)


def frame():
    """Ivory architectural frame with trellis spandrels and small calla and trumpet lily corsages."""
    rng = random.Random(11)
    svg = Svg(FW, FH)
    inset = 5
    hole = [(DX + inset, FH), (DX + inset, DY + ARCH)]
    cx, rx, ry = DX + DW / 2, DW / 2 - inset, ARCH - inset
    hole += [(cx + rx * math.cos(t), DY + ARCH + ry * math.sin(t)) for t in [math.pi + math.pi * i / 48 for i in range(1, 48)]]
    hole += [(DX + DW - inset, DY + ARCH), (DX + DW - inset, FH)]
    outer = f"M0,0H{FW}V{FH}H0Z"
    hole_path = f"M{f(hole[0][0])},{f(hole[0][1])}" + "".join(f"L{f(x)},{f(y)}" for x, y in hole[1:]) + "Z"
    svg.add(f'<path d="{outer} {hole_path}" fill="#faf6ee" fill-rule="evenodd"/>')

    # Soft blush-warm trellis spandrels above the arch
    inner = (50, 66, FW - 50, FH)
    lat_clip = svg.clip(f"M{inner[0]},{inner[1]}H{inner[2]}V{FH}H{inner[0]}Z {hole_path}", evenodd=True)
    svg.add(f'<g clip-path="{lat_clip}">')
    svg.add(f'<path d="{d(blob(rng, FW / 2, DY + 36, 300, 150, 0.12))}" fill="#f2dde2" opacity="0.8"/>')
    for k in range(-14, 30):
        off = k * 46
        for sign in (1, -1):
            a = (off, 0) if sign == 1 else (FW - off, 0)
            b = (off + 520, 520) if sign == 1 else (FW - off - 520, 520)
            seg = poly([a, b], False)
            svg.add(f'<path d="{seg}" stroke="{LATTICE}" stroke-width="3.6" stroke-opacity="0.72"/><path d="{seg}" stroke="#faf6ee" stroke-width="1.0" stroke-opacity="0.85"/>')
    svg.add("</g>")

    # Champagne-gold double hairline arch molding
    arch_line = [(cx + (DW / 2 + 5) * math.cos(t), DY + ARCH + (ARCH + 5) * math.sin(t)) for t in [math.pi + math.pi * i / 48 for i in range(49)]]
    svg.add(f'<path d="{d(arch_line, False)}" fill="none" stroke="#f0d9df" stroke-width="9" stroke-opacity="0.85"/>')
    svg.add(ink(arch_line, GOLD, 1.8, 0.85))
    svg.add(ink([(inner[0], FH), (inner[0], inner[1]), (inner[2], inner[1]), (inner[2], FH)], GOLD, 1.3, 0.55))
    svg.add(ink([(6, FH), (6, 6), (FW - 6, 6), (FW - 6, FH)], "#c7be9e", 1.3, 0.65))

    # Subtle olive leaf border garlands
    for x in range(74, FW - 140, 154):
        svg.add(sprig(svg, rng, x, 35, 118, True))
    for y in range(66, FH - 60, 146):
        svg.add(sprig(svg, rng, 26, y, 112, False))
        svg.add(sprig(svg, rng, FW - 26, y + 28, 112, False))

    svg.grain(520, f"{outer} {hole_path}", 0.72, fmt="png", evenodd=True)
    svg.add(arch_lily_cluster(svg, rng, False))
    svg.add(arch_lily_cluster(svg, rng, True))
    svg.raster("frame.webp", 1.65, quality=85)


# ---------------------------------------------------------------- Hanoi golden-hour watercolor scene


def turtle_tower(svg, rng, cx, base_y, s=1.0):
    out = []
    tiers = [(112, 70, 3, 34, 18), (82, 40, 3, 22, 13), (54, 30, 1, 16, 11)]
    y = base_y
    wall = svg.linear([(0, STONE, 1), (0.7, STONE, 1), (1, STONE_DARK, 1)], 0, 0, 1, 0)
    for w, h, holes, hh, hw in tiers:
        w, h, hh, hw = w * s, h * s, hh * s, hw * s
        top = y - h
        body = [(cx - w / 2, y), (cx - w / 2, top), (cx + w / 2, top), (cx + w / 2, y)]
        moss = [(cx + rng.uniform(-w / 2, w / 2), y - rng.uniform(0, h * 0.4), w * 0.25, h * 0.2, "#879256", 0.35) for _ in range(3)]
        out.append(wash(svg, rng, d(wobble(rng, body, 0.6 * s, 4)), wall, moss, STONE_INK, 1.0, 0.6))
        cornice = [(cx - w / 2 - 5 * s, top + 3 * s), (cx - w / 2 - 5 * s, top - 4 * s), (cx + w / 2 + 5 * s, top - 4 * s), (cx + w / 2 + 5 * s, top + 3 * s)]
        out.append(wash(svg, rng, d(wobble(rng, cornice, 0.4 * s, 4)), STONE_DARK, edge=STONE_INK, edge_w=0.9, edge_op=0.6))
        for i in range(holes):
            hx = cx + (i - (holes - 1) / 2) * w / holes
            tall = hh * (1.15 if (holes == 3 and i == 1) else 1)
            b = y - 4 * s
            arch_pts = [(hx - hw / 2, b), (hx - hw / 2, b - tall + hw / 2)]
            arch_pts += [(hx + hw / 2 * math.cos(t), b - tall + hw / 2 + hw / 2 * math.sin(t)) for t in [math.pi + math.pi * k / 10 for k in range(1, 10)]]
            arch_pts += [(hx + hw / 2, b - tall + hw / 2), (hx + hw / 2, b)]
            out.append(f'<path d="{d(arch_pts)}" fill="#685745" opacity="0.85"/>')
        y = top - 4 * s
    roof = [(cx - 40 * s, y + 2 * s), (cx - 30 * s, y - 6 * s), (cx - 12 * s, y - 16 * s), (cx, y - 20 * s), (cx + 12 * s, y - 16 * s), (cx + 30 * s, y - 6 * s), (cx + 40 * s, y + 2 * s), (cx + 26 * s, y - 1 * s), (cx - 26 * s, y - 1 * s)]
    out.append(wash(svg, rng, d(roof), "#98866a", edge=STONE_INK, edge_w=1.0, edge_op=0.7))
    out.append(ink([(cx, y - 20 * s), (cx, y - 32 * s)], STONE_INK, 2 * s, 0.8))
    out.append(f'<circle cx="{f(cx)}" cy="{f(y - 33 * s)}" r="{f(3 * s)}" fill="{STONE_INK}" opacity="0.8"/>')
    return "".join(out)


def tree(svg, rng, x, y, r, colors=(LEAF, "#687846", OLIVE_DARK, "#7e8a52")):
    out = [ink([(x, y), (x + rng.uniform(-3, 3), y - r * 1.1)], "#65553f", r * 0.12, 0.9)]
    for _ in range(7):
        out.append(f'<path d="{d(blob(rng, x + rng.uniform(-r * 0.7, r * 0.7), y - r * 1.4 + rng.uniform(-r * 0.6, r * 0.5), r * rng.uniform(0.45, 0.7), r * rng.uniform(0.4, 0.6), 0.2))}" fill="{rng.choice(colors)}" opacity="{rng.uniform(0.55, 0.85):.2f}"/>')
    return "".join(out)


def willow(svg, rng, x0, x1, top, mirror, n=26):
    out = []
    for _ in range(8):
        out.append(f'<path d="{d(blob(rng, rng.uniform(x0, x1), top + rng.uniform(0, 50), rng.uniform(40, 80), rng.uniform(22, 40), 0.3))}" fill="{rng.choice(["#737e49", "#869054", "#5c6a3a"])}" opacity="{rng.uniform(0.45, 0.72):.2f}"/>')
    for i in range(n):
        ox = rng.uniform(x0, x1)
        oy = top + rng.uniform(-30, 40)
        length = rng.uniform(280, 520)
        drift = rng.uniform(8, 38) * (-1 if mirror else 1)
        pts = [(ox + drift * (t ** 1.6) + 6 * math.sin(t * 5 + i), oy + length * t) for t in [k / 10 for k in range(11)]]
        color = rng.choice(["#747f4b", "#8a9259", "#606e3e", "#9ea770"])
        out.append(ink(pts, "#576034", 0.9, 0.42))
        out.append(f'<path d="{d(pts, False)}" fill="none" stroke="{color}" stroke-width="{rng.uniform(3.0, 4.4):.1f}" stroke-linecap="round" stroke-dasharray="{rng.randint(9, 13)} {rng.randint(2, 4)}" stroke-dashoffset="{rng.randint(0, 12)}" opacity="{rng.uniform(0.5, 0.75):.2f}"/>')
    return "".join(out)


def lotus_pad(svg, rng, cx, cy, rx, ry):
    grad = svg.radial([(0, "#9ea46f", 1), (1, "#62703d", 1)], fx=0.45, fy=0.4)
    notch = rng.uniform(0, math.tau)
    pts = [p for i, p in enumerate(blob(rng, cx, cy, rx, ry, 0.06)) if abs(((i / 36) * math.tau - notch + math.pi) % math.tau - math.pi) > 0.12]
    pts.insert(0, (cx, cy))
    out = wash(svg, rng, d(pts), grad, [(cx, cy, rx * 0.5, ry * 0.5, "#bec28e", 0.28)], "#4b552c", 1.0, 0.55)
    for k in range(9):
        a = k * math.tau / 9
        out += ink([(cx, cy), (cx + rx * 0.85 * math.cos(a), cy + ry * 0.85 * math.sin(a))], "#556034", 0.7, 0.32)
    return out


def lotus_flower(svg, rng, cx, cy, s):
    grad = svg.linear([(0, "#cc7990", 1), (0.5, "#ecc3cf", 1), (1, "#faf0f3", 1)])
    out = [ink([(cx, cy + 6 * s), (cx + 4 * s, cy + 60 * s)], LEAF, 2.4 * s, 0.9)]
    for ang, sc in [(-1.15, 0.8), (1.15, 0.8), (-0.7, 0.95), (0.7, 0.95), (-0.25, 1.05), (0.25, 1.05), (0, 1.1)]:
        petal = [(0, 0), (-9 * s, -14 * s), (-7 * s, -30 * s), (0, -40 * s), (7 * s, -30 * s), (9 * s, -14 * s)]
        pts = rotate([(x * sc, y * sc) for x, y in wobble(rng, petal, 0.4 * s, 3)], ang, cx, cy + 8 * s)
        out.append(wash(svg, rng, d(pts), grad, edge="#9f4e67", edge_w=0.9, edge_op=0.5))
    return "".join(out)


def bridge(svg, rng):
    W = svg.w
    def top(x):
        return 905 - 78 * math.sin(math.pi * (x + 30) / (W + 60))
    xs = [x for x in range(-30, W + 31, 12)]
    deck = [(x, top(x)) for x in xs] + [(x, top(x) + 17) for x in reversed(xs)]
    out = []
    for x in range(-10, W + 20, 84):
        y = top(x) + 15
        out.append(f'<rect x="{x - 4}" y="{f(y)}" width="8" height="58" fill="#5e1b26" opacity="0.85"/>')
        out.append(f'<rect x="{x - 4}" y="{f(y + 60)}" width="8" height="46" fill="#5e1b26" opacity="0.16"/>')
    out.append(wash(svg, rng, d(deck), BRIDGE, [(W / 2, top(W / 2) + 10, 260, 12, "#bc4957", 0.35)], BRIDGE_DARK, 1.4, 0.8))
    out.append(ink([(x, top(x) + 16) for x in xs], BRIDGE_DARK, 4, 0.7))
    for x in range(-30, W + 31, 22):
        post = (x + 30) % 132 == 0
        h = 54 if post else 46
        out.append(f'<path d="{poly([(x, top(x) + 1), (x, top(x) - h)], False)}" stroke="{BRIDGE_DARK if post else BRIDGE}" stroke-width="{6 if post else 2.4}" stroke-opacity="0.92"/>')
    out.append(ink([(x, top(x) - 46) for x in xs], BRIDGE, 6, 0.95))
    out.append(ink([(x, top(x) - 47.5) for x in xs], "#ce6c79", 1.5, 0.65))
    out.append(ink([(x, top(x) - 24) for x in xs], BRIDGE, 2.2, 0.85))
    return "".join(out)


def hanoi():
    global DECIMALS
    DECIMALS = 0
    rng = random.Random(23)
    W, H = 720, 1080
    svg = Svg(W, H)
    horizon = 650
    sky = svg.linear([(0, "#eedce1", 1), (0.48, "#f7ece6", 1), (1, "#f7f1db", 1)])
    svg.add(f'<rect width="{W}" height="{horizon + 20}" fill="{sky}"/>')
    for cx, cy, rx, ry, col, op in [
        (70, 80, 260, 170, "#e3cad3", 0.45), (660, 50, 230, 150, "#e3cad3", 0.4),
        (360, 20, 260, 90, "#ead4dc", 0.32), (380, 330, 240, 70, "#fffbf5", 0.65),
        (150, 450, 190, 48, "#fffbf5", 0.58), (590, 420, 190, 50, "#fffbf5", 0.58),
        (330, 550, 280, 45, "#f9f1d5", 0.72),
    ]:
        svg.add(f'<path d="{d(blob(rng, cx, cy, rx, ry, 0.22))}" fill="{col}" opacity="{op}"/>')
    for bx, by, s in [(520, 250, 1.0), (552, 270, 0.7), (190, 300, 0.8)]:
        svg.add(ink([(bx - 9 * s, by - 3 * s), (bx - 4 * s, by - 5 * s), (bx, by), (bx + 4 * s, by - 6 * s), (bx + 10 * s, by - 4 * s)], "#786269", 1.4, 0.65))
    for x, w, h, col in [(380, 40, 62, "#ede0c7"), (424, 34, 48, "#e8d5b3"), (470, 46, 70, "#f0e3cc"), (560, 38, 54, "#e9d8b8"), (604, 52, 64, "#ede0c7"), (90, 44, 52, "#eadbc0")]:
        y = horizon - h
        svg.add(f'<path d="{d(wobble(rng, [(x, horizon), (x, y), (x + w, y), (x + w, horizon)], 0.6, 5))}" fill="{col}" opacity="0.72"/>')
        svg.add(f'<path d="M{x - 4},{y + 2} L{x + w / 2},{y - 14} L{x + w + 4},{y + 2}Z" fill="#b06a67" opacity="0.55"/>')
        for wx in range(x + 7, x + w - 6, 12):
            svg.add(f'<rect x="{wx}" y="{y + 12}" width="5" height="9" fill="#828a52" opacity="0.45"/>')
    line = [(-10, horizon + 10)]
    x = -10
    while x < W + 10:
        x += rng.uniform(16, 34)
        line.append((x, horizon - rng.uniform(14, 44)))
    line += [(W + 10, horizon + 10)]
    svg.add(wash(svg, rng, d(line), "#a4a77f", [(rng.uniform(0, W), horizon - 20, 80, 20, "#878c5d", 0.45) for _ in range(6)], opacity=0.9))
    water = svg.linear([(0, "#cfd2ad", 1), (0.4, "#aeb489", 1), (1, "#8d9669", 1)])
    svg.add(f'<rect y="{horizon}" width="{W}" height="{H - horizon}" fill="{water}"/>')
    for _ in range(44):
        y = rng.uniform(horizon + 6, H - 20)
        x = rng.uniform(-40, W)
        L = rng.uniform(40, 220)
        svg.add(ink(wobble(rng, [(x, y), (x + L, y)], 0.8, 28, False), "#f8f3df", rng.uniform(1, 2.5), rng.uniform(0.32, 0.6)))
    tx, ty = 236, 750
    refl = svg.clip(f"M0,{ty}H{W}V{H}H0Z")
    svg.add(f'<g clip-path="{refl}" opacity="0.2" transform="translate(0 {ty * 2 - 10}) scale(1 -1)">{turtle_tower(svg, random.Random(5), tx, ty, 1.0)}</g>')
    islet = [(118, ty + 4), (140, ty - 10), (196, ty - 16), (266, ty - 14), (330, ty - 8), (352, ty + 4), (300, ty + 10), (170, ty + 10)]
    svg.add(wash(svg, rng, d(wobble(rng, islet, 1.5, 6)), "#89945a", [(240, ty - 6, 90, 10, "#667442", 0.4)], "#4f5a33", 1.0, 0.55))
    svg.add(tree(svg, rng, 156, ty - 8, 22))
    svg.add(turtle_tower(svg, rng, tx, ty - 8, 1.0))
    svg.add(tree(svg, rng, 318, ty - 6, 34))
    svg.add(bridge(svg, rng))
    for cx, cy, rx, ry in [(70, 1012, 86, 24), (196, 1054, 74, 20), (24, 1066, 60, 16), (650, 1018, 84, 23), (548, 1060, 70, 19), (712, 1070, 64, 18), (360, 1074, 60, 12)]:
        svg.add(lotus_pad(svg, rng, cx, cy, rx, ry))
    svg.add(lotus_flower(svg, rng, 118, 976, 1.0))
    svg.add(lotus_flower(svg, rng, 610, 984, 1.05))
    svg.add(lotus_flower(svg, rng, 236, 1004, 0.62))
    svg.add(willow(svg, rng, -40, 150, -20, False))
    svg.add(willow(svg, rng, 570, 760, -20, True))
    svg.grain(520, fmt="png")
    svg.raster("hanoi.webp", 2.0, 80)
    DECIMALS = 1


# ---------------------------------------------------------------- envelope: olive green outside, deep rose-red botanical liner inside


def lace_edge(svg, rng, a, b, color, outward, d_sc=22):
    ax, ay = a
    bx, by = b
    L = math.dist(a, b)
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = (-uy, ux) if outward > 0 else (uy, -ux)
    n = int(L / d_sc)
    step = L / n
    out = []
    band = [(ax - nx * 3, ay - ny * 3), (bx - nx * 3, by - ny * 3), (bx + nx * 8, by + ny * 8), (ax + nx * 8, ay + ny * 8)]
    out.append(f'<path d="{poly(band)}" fill="{color}"/>')
    for i in range(n):
        cx, cy = ax + ux * step * (i + 0.5) + nx * 7, ay + uy * step * (i + 0.5) + ny * 7
        ang = math.atan2(ny, nx)
        arc = [(cx + step / 2 * math.cos(ang - math.pi / 2 + math.pi * k / 12), cy + step / 2 * math.sin(ang - math.pi / 2 + math.pi * k / 12)) for k in range(13)]
        out.append(f'<path d="{d(wobble(rng, arc, 0.45, 2, False), False)}Z" fill="{color}"/>')
        hx, hy = cx + nx * step * 0.18, cy + ny * step * 0.18
        out.append(f'<circle cx="{f(hx)}" cy="{f(hy)}" r="{f(step * 0.14)}" fill="none" stroke="#ffffff" stroke-opacity="0.3" stroke-width="1.5"/>')
    return "".join(out)


def rose_red_botanical_liner(svg, rng, W, H, clip_d):
    """Deep rose-red painterly peony and rose botanical liner."""
    bg = svg.linear([(0, "#671230", 1), (0.55, "#510a23", 1), (1, "#3c0618", 1)], 0, 0, 0.4, 1)
    cid = svg.clip(clip_d)
    svg.add(f'<g clip-path="{cid}">')
    svg.add(f'<rect width="{W}" height="{H}" fill="{bg}"/>')
    # Tonal rose-red foliage & lush garden peonies across the liner
    for x, y, a, L in [
        (120, H * 0.85, -0.6, 170), (W - 110, H * 0.82, 0.55, 165),
        (W * 0.45, H * 0.95, 0.15, 150), (W * 0.72, H * 0.55, -0.9, 130),
        (W * 0.28, H * 0.48, 0.85, 130),
    ]:
        svg.add(eucalyptus_branch(svg, rng, x, y, a, L, pairs=4, colors=("#6a1533", "#8b2749", "#3c0618")))
    for cx, cy, sz, rot in [
        (W * 0.50, H * 0.36, 98, 0.2),
        (W * 0.22, H * 0.68, 86, -0.5),
        (W * 0.78, H * 0.70, 90, 0.7),
        (W * 0.34, H * 0.16, 62, 1.1),
        (W * 0.68, H * 0.18, 66, -0.9),
        (W * 0.52, H * 0.84, 72, 0.4),
    ]:
        svg.add(garden_rose(svg, rng, cx, cy, sz, "rose_tonal", rot))
    # Soft dark velvet vignette at the bottom crease
    vig = svg.linear([(0, "#24020d", 0), (0.7, "#24020d", 0.15), (1, "#1e020a", 0.52)], 0, 0, 0, 1)
    svg.add(f'<rect width="{W}" height="{H}" fill="{vig}"/>')
    svg.add("</g>")


def envelope():
    """Olive-green textured envelope outside; sumptuous deep rose-red botanical liner inside."""
    rng = random.Random(31)
    W, H, tip = 640, 440, 250

    # 1. Outer olive-green envelope pocket
    body = Svg(W, H)
    paper = body.linear([(0, "#757d50", 1), (0.5, "#6b7347", 1), (1, "#5d653c", 1)], 0, 0, 0.35, 1)
    rect = [(0, 0), (W, 0), (W, H), (0, H)]
    blooms = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(60, 170), rng.uniform(45, 120), rng.choice(["#838b5d", "#555d35"]), rng.uniform(0.12, 0.24)) for _ in range(9)]
    body.add(wash(body, rng, poly(rect), paper, blooms))
    # Crisp side-flap crease highlights & shadows
    body.add(ink([(0, H), (W / 2 - 26, tip + 4)], "#9ba275", 2.2, 0.5))
    body.add(ink([(W, H), (W / 2 + 26, tip + 4)], "#9ba275", 2.2, 0.5))
    body.add(ink([(2, H - 2), (W / 2 - 24, tip + 7)], "#3f4624", 1.4, 0.42))
    body.add(ink([(W - 2, H - 2), (W / 2 + 24, tip + 7)], "#3f4624", 1.4, 0.42))
    body.add(ink([(0, 1), (W / 2, tip), (W, 1)], "#48502b", 1.8, 0.4))
    body.grain(420, fmt="png")
    body.raster("envelope-body.webp", 1.5, quality=86)

    # 2. Outer olive-green flap with tonal olive lace trim
    flap = Svg(W, tip + 40)
    tri = [(0, 0), (W, 0), (W / 2, tip)]
    flap.add(f'<path d="M0,7 L{W / 2},{tip + 22} L{W},7Z" fill="#232812" opacity="0.26"/>')
    flap.add(lace_edge(flap, rng, (0, 0), (W / 2, tip), "#555e34", 1))
    flap.add(lace_edge(flap, rng, (W / 2, tip), (W, 0), "#555e34", 1))
    grad = flap.linear([(0, "#6f774b", 1), (0.6, "#788053", 1), (1, "#666e43", 1)])
    flap.add(wash(flap, rng, poly(tri), grad, [(W / 2, 60, 210, 60, "#868e61", 0.25), (W / 2, tip - 40, 70, 42, "#575f37", 0.22)], "#4a522c", 1.2, 0.5))
    # Subtle blind-debossed inner hairline chevron on olive flap
    flap.add(ink([(28, 12), (W / 2, tip - 24), (W - 28, 12)], "#98a074", 1.2, 0.45))
    flap.grain(420, poly(tri), fmt="png")
    flap.raster("envelope-flap-front.webp", 1.5, quality=86)

    # 3. Inner flap liner: deep rose-red botanical peonies (drawn base-at-bottom so
    # double rotateX(180deg) places the base flush on the top hinge and the tip pointing UP).
    H_flap = tip + 40
    liner = Svg(W, H_flap)
    tri_up = [(0, H_flap), (W, H_flap), (W / 2, H_flap - tip)]
    tri_up_d = poly(tri_up)
    liner.add(f'<path d="{tri_up_d}" fill="#676f45"/>')
    inner_tri = [(18, H_flap - 8), (W - 18, H_flap - 8), (W / 2, H_flap - tip + 16)]
    rose_red_botanical_liner(liner, random.Random(37), W, H_flap, poly(inner_tri))
    liner.add(f'<path d="{poly(inner_tri, True)}" fill="none" stroke="{GOLD}" stroke-width="1.3" stroke-opacity="0.55"/>')
    liner.grain(420, tri_up_d, opacity=0.65, fmt="png")
    liner.raster("envelope-flap-liner.webp", 1.5, quality=86)

    # 4. Deep rose-red envelope interior backing
    inside = Svg(W, H)
    rose_red_botanical_liner(inside, random.Random(39), W, H, poly(rect))
    inside.grain(420, opacity=0.65, fmt="png")
    inside.raster("envelope-inside.webp", 1.4, quality=84)


def seal():
    """Antique champagne-bronze wax seal."""
    rng = random.Random(41)
    svg = Svg(200, 200)
    wax = svg.radial([(0, "#e6d2a4", 1), (0.55, "#b5955a", 1), (0.88, "#886a35", 1), (1, "#6a4f22", 1)], cx=0.42, cy=0.38, fx=0.36, fy=0.32)
    svg.add(f'<path d="{d(blob(rng, 102, 106, 90, 88, 0.055))}" fill="#241608" opacity="0.28"/>')
    svg.add(wash(svg, rng, d(blob(rng, 100, 100, 90, 88, 0.055)), wax, edge="#6b5023", edge_w=1.6, edge_op=0.85))
    svg.add('<circle cx="100" cy="100" r="65" fill="none" stroke="#7c5f2d" stroke-width="7.5"/>')
    svg.add('<circle cx="99" cy="99" r="65" fill="none" stroke="#f5e6bf" stroke-width="2.2" opacity="0.88"/>')
    for k in range(30):
        a = k * math.tau / 30
        svg.add(f'<circle cx="{f(100 + 76 * math.cos(a))}" cy="{f(100 + 76 * math.sin(a))}" r="2.4" fill="#7c5f2d"/>')
        svg.add(f'<circle cx="{f(99.3 + 76 * math.cos(a))}" cy="{f(99.3 + 76 * math.sin(a))}" r="1.2" fill="#f8ecd0" opacity="0.9"/>')
    svg.save("seal.svg")


# ---------------------------------------------------------------- garden rose bouquets


def floral_bouquet():
    """Lush garden-romance bouquet: burgundy & blush garden roses, ivory bloom, olive eucalyptus."""
    rng = random.Random(83)
    W, H = 460, 460
    svg = Svg(W, H)
    cx, cy = 230, 240
    # Radiating olive & eucalyptus foliage
    for ang, L in [(-1.35, 195), (-0.75, 205), (-0.15, 190), (0.45, 200), (1.1, 185), (1.7, 160), (-2.0, 155)]:
        svg.add(eucalyptus_branch(svg, rng, cx, cy, ang, L, pairs=5))
    for ang, L, w in [(-1.6, 100, 24), (-0.95, 110, 26), (0.15, 105, 25), (0.85, 108, 25), (1.5, 95, 22), (-2.3, 88, 20)]:
        svg.add(leaf(svg, rng, cx, cy, ang, L, w))
    svg.add(berry_sprig(svg, rng, cx - 25, cy - 20, -1.1, 130))
    svg.add(berry_sprig(svg, rng, cx + 30, cy - 10, 0.9, 135))
    svg.add(rosebud(svg, rng, cx - 105, cy - 115, -0.95, 28, "burgundy"))
    svg.add(rosebud(svg, rng, cx + 115, cy - 95, 0.82, 26, "blush"))
    svg.add(rosebud(svg, rng, cx + 12, cy - 148, 0.08, 25, "ivory"))
    # Layered roses: ivory & blush outer, deep burgundy & wine focal roses
    svg.add(garden_rose(svg, rng, cx - 86, cy - 28, 66, "ivory", 0.3))
    svg.add(garden_rose(svg, rng, cx + 82, cy - 34, 68, "blush", -0.4))
    svg.add(garden_rose(svg, rng, cx + 18, cy - 88, 56, "blush", 0.9))
    svg.add(garden_rose(svg, rng, cx - 32, cy + 54, 58, "wine", -0.7))
    svg.add(garden_rose(svg, rng, cx + 62, cy + 48, 52, "ivory", 0.5))
    svg.add(garden_rose(svg, rng, cx - 6, cy - 4, 78, "burgundy", 0.15))
    svg.raster("bouquet.webp", 1.4, quality=88)


def floral_garland():
    """Graceful horizontal garden-rose & olive-leaf garland for footer & headings."""
    rng = random.Random(89)
    W, H = 680, 240
    svg = Svg(W, H)
    cx, cy = 340, 128
    # Sweeping horizontal olive branches left & right
    svg.add(eucalyptus_branch(svg, rng, cx, cy, -1.42, 275, pairs=6))
    svg.add(eucalyptus_branch(svg, rng, cx, cy, 1.42, 275, pairs=6))
    svg.add(eucalyptus_branch(svg, rng, cx, cy, -1.78, 220, pairs=5))
    svg.add(eucalyptus_branch(svg, rng, cx, cy, 1.78, 220, pairs=5))
    svg.add(berry_sprig(svg, rng, cx - 80, cy, -1.25, 125))
    svg.add(berry_sprig(svg, rng, cx + 80, cy, 1.25, 125))
    svg.add(rosebud(svg, rng, cx - 220, cy - 10, -1.45, 24, "burgundy"))
    svg.add(rosebud(svg, rng, cx + 220, cy - 10, 1.45, 24, "burgundy"))
    svg.add(rosebud(svg, rng, cx - 175, cy + 28, -1.85, 22, "blush"))
    svg.add(rosebud(svg, rng, cx + 175, cy + 28, 1.85, 22, "blush"))
    # Central cluster of burgundy, blush, and ivory garden roses
    svg.add(garden_rose(svg, rng, cx - 122, cy + 6, 46, "ivory", 0.4))
    svg.add(garden_rose(svg, rng, cx + 122, cy + 6, 46, "ivory", -0.4))
    svg.add(garden_rose(svg, rng, cx - 68, cy - 14, 54, "blush", -0.2))
    svg.add(garden_rose(svg, rng, cx + 68, cy - 14, 54, "blush", 0.2))
    svg.add(garden_rose(svg, rng, cx - 42, cy + 26, 42, "wine", 0.8))
    svg.add(garden_rose(svg, rng, cx + 42, cy + 26, 42, "wine", -0.8))
    svg.add(garden_rose(svg, rng, cx, cy - 2, 66, "burgundy", 0.1))
    svg.raster("garland.webp", 1.5, quality=88)


def lace_frame():
    """9-slice delicate ivory crochet lace border for CSS border-image (slice 48)."""
    S, B = 144, 48
    svg = Svg(S, S)
    color = "#f9f5ec"
    shade = "#cabfa6"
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


def paper_texture():
    """Mathematically seamless toroidal cotton-paper texture (zero tiling seams)."""
    rng = random.Random(71)
    size = 320

    def periodic_layer(small_n, sigma, blur):
        # Generate small tile, tile 3x3 BEFORE resizing and blurring, then crop center -> 100% periodic.
        base = Image.effect_noise((small_n, small_n), sigma)
        big3 = Image.new("L", (small_n * 3, small_n * 3))
        for i in range(3):
            for j in range(3):
                big3.paste(base, (i * small_n, j * small_n))
        up = big3.resize((size * 3, size * 3), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur))
        return up.crop((size, size, size * 2, size * 2))

    fine = periodic_layer(size, 18, 0.55)
    mid = periodic_layer(40, 24, 3.5)
    soft = periodic_layer(10, 26, 12.0)
    tile = Image.blend(Image.blend(fine, mid, 0.35), soft, 0.25)

    # Toroidally wrapped fine cotton fibers
    px = tile.load()
    for _ in range(130):
        x, y = rng.randrange(size), rng.randrange(size)
        a = rng.uniform(0, math.pi)
        for t in range(rng.randint(5, 14)):
            xx, yy = int(x + t * math.cos(a)) % size, int(y + t * math.sin(a)) % size
            px[xx, yy] = max(0, px[xx, yy] - 11)

    lo, hi = tile.getextrema()
    # Keep paper subtly textured without harsh contrast so tiled surfaces stay velvety
    out = tile.point(lambda v: round(235 + (v - lo) * 20 / max(1, hi - lo)))
    rgb = Image.merge("RGB", (out, out.point(lambda v: max(0, v - 2)), out.point(lambda v: max(0, v - 6))))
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
    floral_bouquet()
    floral_garland()
    lace_frame()
    stamp()
