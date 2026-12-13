"""Shared SVG toolkit for the profile assets.

Standard library only, so the GitHub Actions runner needs no installs.

The display face ("Route") is drawn here as monoline geometry: uniform stroke,
squared rounds, flat terminals. Glyphs live in a 100-unit cap-height box and are
clipped to that band, which gives every letter identical cap height and
baseline on any OS (no font files, no licensing questions).
"""

from __future__ import annotations

from math import acos, hypot, tan
from xml.sax.saxutils import escape

PALETTE = {
    "night": "#0D1117",
    "graphite": "#161B22",
    "violet": "#8957E5",
    "lilac": "#A371F7",
    "paper": "#F0F6FC",
    "steel": "#8B949E",
}

SANS = ("Inter, 'Segoe UI Variable Text', 'Segoe UI', -apple-system, "
        "BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif")
MONO = ("'JetBrains Mono', 'Cascadia Mono', 'SF Mono', ui-monospace, Menlo, "
        "Consolas, 'Liberation Mono', monospace")

H = 100.0            # cap height in glyph units
STROKE = 10.0        # default stroke, glyph units
R = 18.0             # corner radius of squared rounds (centerline)


def esc(text: str) -> str:
    return escape(str(text), {'"': "&quot;"})


def f(v: float) -> str:
    """Compact number formatting for path data."""
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


# ---------------------------------------------------------------- geometry ---

def poly(points, closed: bool = False) -> str:
    """Polyline to path data. A point is (x, y) or (x, y, r) for a rounded corner.

    Endpoints of open paths are never rounded. Closed paths must start on a
    sharp corner.
    """
    n = len(points)
    parts: list[str] = []
    for i, p in enumerate(points):
        x, y = p[0], p[1]
        r = p[2] if len(p) > 2 else 0
        is_end = not closed and i in (0, n - 1)
        cmd = "M" if i == 0 else "L"
        if not r or is_end:
            parts.append(f"{cmd}{f(x)} {f(y)}")
            continue
        px, py = points[(i - 1) % n][:2]
        nx, ny = points[(i + 1) % n][:2]
        v1 = (px - x, py - y)
        v2 = (nx - x, ny - y)
        l1, l2 = hypot(*v1), hypot(*v2)
        u1 = (v1[0] / l1, v1[1] / l1)
        u2 = (v2[0] / l2, v2[1] / l2)
        cos_t = max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))
        theta = acos(cos_t)
        d = r / tan(theta / 2)
        a = (x + u1[0] * d, y + u1[1] * d)
        b = (x + u2[0] * d, y + u2[1] * d)
        cross = (x - px) * (ny - y) - (y - py) * (nx - x)
        sweep = 1 if cross > 0 else 0
        parts.append(f"{cmd}{f(a[0])} {f(a[1])}A{f(r)} {f(r)} 0 0 {sweep} {f(b[0])} {f(b[1])}")
    if closed:
        parts.append("Z")
    return "".join(parts)


def extend(p1, p2, e: float):
    """Point beyond p2 on the line p1->p2, at distance e from p2."""
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length = hypot(dx, dy)
    return (p2[0] + dx / length * e, p2[1] + dy / length * e)


def rrect(x0: float, y0: float, x1: float, y1: float, r: float) -> str:
    """Closed rounded rectangle on centerlines, starting mid top edge."""
    return poly([((x0 + x1) / 2, y0), (x1, y0, r), (x1, y1, r), (x0, y1, r), (x0, y0, r)], closed=True)


def _lerp(p1, p2, t: float):
    return (p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t)


# ----------------------------------------------------------- display face ---

def _glyphs(w: float) -> dict[str, tuple[float, list[str]]]:
    """Glyph table for stroke width w. Value: (advance, [path data, ...])."""
    h = w / 2
    T, B = h, H - h
    E = w * 3                      # overshoot, removed by the cap-band clip
    top, bot = -E, H + E
    g: dict[str, tuple[float, list[str]]] = {}

    def add(ch, width, *paths):
        g[ch] = (width, list(paths))

    def box(width):
        return h, width - h        # left / right centerlines

    W = 68; L, Rr = box(W); M = 52
    add("A", W, poly([(L, bot), (L, T, R), (Rr, T, R), (Rr, bot)]), poly([(L, M), (Rr, M)]))

    W = 68; L, Rr = box(W); Mb = 47
    add("B", W,
        poly([(L, T), (Rr - 6, T, R), (Rr - 6, Mb, R), (L, Mb)], closed=True),
        poly([(L, Mb), (Rr, Mb, R), (Rr, B, R), (L, B)], closed=True))

    W = 66; L, Rr = box(W)
    add("C", W, poly([(W, T), (L, T, R), (L, B, R), (W, B)]))

    W = 68; L, Rr = box(W)
    add("D", W, poly([(L, T), (Rr, T, R * 1.3), (Rr, B, R * 1.3), (L, B)], closed=True))

    W = 62; L, Rr = box(W); M = 50
    add("E", W, poly([(W, T), (L, T), (L, B), (W, B)]), poly([(L, M), (W - 8, M)]))

    W = 60; L, Rr = box(W); M = 52
    add("F", W, poly([(W, T), (L, T), (L, bot)]), poly([(L, M), (W - 10, M)]))

    W = 68; L, Rr = box(W); M = 54
    add("G", W, poly([(W, T), (L, T, R), (L, B, R), (Rr, B, R), (Rr, M)]), poly([(W, M), (W * 0.48, M)]))

    W = 68; L, Rr = box(W); M = 50
    add("H", W, poly([(L, top), (L, bot)]), poly([(Rr, top), (Rr, bot)]), poly([(L, M), (Rr, M)]))

    add("I", w, poly([(h, top), (h, bot)]))

    W = 60; L, Rr = box(W)
    add("J", W, poly([(Rr, top), (Rr, B, R), (L, B, R), (L, B - 26)]))

    W = 66; L, Rr = box(W)
    arm_a, arm_b = (L, 62), (W - 2, 0)
    leg_a = _lerp(arm_a, arm_b, 0.38)
    add("K", W, poly([(L, top), (L, bot)]),
        poly([arm_a, extend(arm_a, arm_b, E)]),
        poly([leg_a, extend(leg_a, (W - 2, H), E)]))

    W = 58; L, Rr = box(W)
    add("L", W, poly([(L, top), (L, B), (W, B)]))

    W = 86; L, Rr = box(W)
    add("M", W, poly([(L, bot), (L, T), (W / 2, 64), (Rr, T), (Rr, bot)]))

    W = 70; L, Rr = box(W)
    add("N", W, poly([(L, bot), (L, T), (Rr, B), (Rr, top)]))

    W = 70; L, Rr = box(W)
    add("O", W, rrect(L, T, Rr, B, R))

    W = 66; L, Rr = box(W); M = 54
    add("P", W, poly([(L, T), (Rr, T, R), (Rr, M, R), (L, M)], closed=True), poly([(L, T), (L, bot)]))

    W = 70; L, Rr = box(W)
    add("Q", W, g["O"][1][0], poly([(W * 0.56, H * 0.62), extend((W * 0.56, H * 0.62), (W, H), E)]))

    W = 68; L, Rr = box(W); M = 54
    add("R", W, poly([(L, T), (Rr, T, R), (Rr, M, R), (L, M)], closed=True), poly([(L, T), (L, bot)]),
        poly([(W * 0.42, M), extend((W * 0.42, M), (W - 1, H), E)]))

    W = 66; L, Rr = box(W); M = 50
    add("S", W, poly([(W, T), (L, T, R), (L, M, R), (Rr, M, R), (Rr, B, R), (0, B)]))

    W = 66; L, Rr = box(W)
    add("T", W, poly([(0, T), (W, T)]), poly([(W / 2, T), (W / 2, bot)]))

    W = 68; L, Rr = box(W)
    add("U", W, poly([(L, top), (L, B, R), (Rr, B, R), (Rr, top)]))

    W = 70; L, Rr = box(W)
    add("V", W, poly([extend((W / 2, B + 2), (L, 0), E), (W / 2, B + 2), extend((W / 2, B + 2), (Rr, 0), E)]))

    W = 98; L, Rr = box(W)
    add("W", W, poly([(L, top), (W * 0.28, B + 2), (W / 2, T + 6), (W * 0.72, B + 2), (Rr, top)]))

    W = 68; L, Rr = box(W)
    add("X", W, poly([extend((Rr, H), (L, 0), E), extend((L, 0), (Rr, H), E)]),
        poly([extend((L, H), (Rr, 0), E), extend((Rr, 0), (L, H), E)]))

    W = 68; L, Rr = box(W); M = 50
    add("Y", W, poly([extend((W / 2, M), (L, 0), E), (W / 2, M), extend((W / 2, M), (Rr, 0), E)]),
        poly([(W / 2, M), (W / 2, bot)]))

    W = 64; L, Rr = box(W)
    add("Z", W, poly([(0, T), (W, T)]), poly([(0, B), (W, B)]), poly([(Rr - 1, T), (L + 1, B)]))

    # digits
    W = 64; L, Rr = box(W)
    add("0", W, rrect(L, T, Rr, B, R))
    W = 42; L, Rr = box(W)
    add("1", W, poly([(0, 24), (Rr, T), (Rr, bot)]))
    W = 64; L, Rr = box(W); M = 51
    add("2", W, poly([(0, T), (Rr, T, R), (Rr, M, R), (L, M, R), (L, B), (W, B)]))
    add("3", W, poly([(0, T), (Rr, T, R), (Rr, B, R), (0, B)]), poly([(W * 0.3, M), (W, M)]))
    add("4", W, poly([(L, top), (L, 60), (W, 60)]), poly([(W - 18, 38), (W - 18, bot)]))
    add("5", W, poly([(W, T), (L, T), (L, M), (Rr, M, R), (Rr, B, R), (0, B)]))
    add("6", W, poly([(W, T), (L, T, R), (L, B, R), (Rr, B, R), (Rr, M, R), (L, M)]))
    add("7", W, poly([(0, T), (Rr, T, R), (Rr, bot)]))
    add("8", W, rrect(L + 3, T, Rr - 3, M, R * 0.8), rrect(L, M, Rr, B, R))
    add("9", W, poly([(0, B), (Rr, B, R), (Rr, T, R), (L, T, R), (L, M, R), (Rr, M)]))

    # punctuation
    add(".", w, poly([(h, H - w), (h, bot)]))
    add("-", 40, poly([(0, 52), (40, 52)]))
    add("+", 56, poly([(0, 52), (56, 52)]), poly([(28, 24), (28, 80)]))
    add("/", 44, poly([extend((44, 0), (0, H), E), extend((0, H), (44, 0), E)]))
    add("#", 72,
        poly([extend((30, H), (40, 0), E), extend((40, 0), (30, H), E)]),
        poly([extend((52, H), (62, 0), E), extend((62, 0), (52, H), E)]),
        poly([(14, 36), (72, 36)]), poly([(4, 68), (62, 68)]))
    add(" ", 42)
    return g


_CACHE: dict[float, dict] = {}


def glyphs(w: float = STROKE) -> dict[str, tuple[float, list[str]]]:
    if w not in _CACHE:
        _CACHE[w] = _glyphs(w)
    return _CACHE[w]


def display_width(text: str, cap: float, tracking: float = 0.18, w: float = STROKE) -> float:
    """Rendered width in px. tracking is a fraction of cap height."""
    table = glyphs(w)
    s = cap / H
    adv = [table.get(ch, table[" "])[0] for ch in text.upper()]
    return sum(adv) * s + max(0, len(adv) - 1) * tracking * cap


class Doc:
    """Collects <defs> and hands out unique ids for one SVG document."""

    def __init__(self, prefix: str = "x"):
        self.prefix = prefix
        self.defs: list[str] = []
        self._n = 0

    def uid(self, name: str) -> str:
        self._n += 1
        return f"{self.prefix}-{name}-{self._n}"

    def display(self, text: str, x: float, y: float, cap: float, color: str,
                tracking: float = 0.18, w: float = STROKE, anchor: str = "start",
                extra: str = "") -> str:
        """Display-face text. (x, y) is the top-left of the cap band."""
        table = glyphs(w)
        s = cap / H
        width = display_width(text, cap, tracking, w)
        if anchor == "middle":
            x -= width / 2
        elif anchor == "end":
            x -= width
        clip = self.uid("band")
        self.defs.append(f'<clipPath id="{clip}"><rect x="-400" y="0" width="99999" height="{f(H)}"/></clipPath>')
        cursor = 0.0
        body = []
        for ch in text.upper():
            adv, paths = table.get(ch, table[" "])
            for d in paths:
                body.append(f'<path transform="translate({f(cursor)} 0)" d="{d}"/>')
            cursor += adv + tracking * cap / s
        return (f'<g transform="translate({f(x)} {f(y)}) scale({f(s)})" {extra}>'
                f'<g clip-path="url(#{clip})" fill="none" stroke="{color}" stroke-width="{f(w)}" '
                f'stroke-linecap="butt" stroke-linejoin="miter" stroke-miterlimit="10">'
                + "".join(body) + "</g></g>")


def svg_doc(width: float, height: float, body: str, title: str, defs: list[str] | None = None,
            style: str = "") -> str:
    defs_xml = "".join(defs or [])
    style_xml = f"<style>{style}</style>" if style else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{f(width)}" height="{f(height)}" '
            f'viewBox="0 0 {f(width)} {f(height)}" role="img" aria-labelledby="title">'
            f'<title id="title">{esc(title)}</title>{style_xml}<defs>{defs_xml}</defs>{body}</svg>\n')


def text(x: float, y: float, content: str, size: float, color: str, family: str = SANS,
         weight: int = 400, anchor: str = "start", extra: str = "") -> str:
    return (f'<text x="{f(x)}" y="{f(y)}" font-family="{family}" font-size="{f(size)}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}" {extra}>{esc(content)}</text>')
