"""Build the static SVG assets of the profile README.

Run from the repository root:  python scripts/build_assets.py
Writes assets/header.svg, assets/footer.svg, assets/projects.svg,
assets/expertise.svg, assets/focus.svg, assets/icons/*.svg and
assets/buttons/*.svg, and rewrites the Tech Stack block of README.md between
its <!-- stack:start --> and <!-- stack:end --> markers. Standard library only.

Technology logos are read from assets/logos/ (vendored by fetch_logos.py), so
this script never needs the network. Concepts without an official logo are
drawn below as line icons in the profile's own style.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from math import cos, hypot, pi, sin
from pathlib import Path
from typing import Callable, NamedTuple

from svgkit import MONO, PALETTE as P, SANS, Doc, esc, f, svg_doc, text

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
LOGOS = ASSETS / "logos"
README = ROOT / "README.md"

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", XLINK_NS)

PHRASES = [
    "Building intelligent solutions.",
    "Turning complexity into simplicity.",
    "Engineering the future.",
    "Automating what matters.",
]

HAIR = 'stroke="#F0F6FC" stroke-opacity="0.08"'


# -------------------------------------------------------------- tech stack ---

class Logo(NamedTuple):
    """A vendored logo from assets/logos/. size is the optical size in px."""
    file: str
    size: float = 44
    color: str | None = None        # monochrome marks are recolored for the dark card
    plate: bool = False             # black-to-white marks sit on a light disc, as they do on paper


class Icon(NamedTuple):
    """A line icon drawn in this file, for concepts without an official logo."""
    name: str
    size: float = 44


class Tech(NamedTuple):
    slug: str
    label: str                      # "|" breaks the label in two lines
    mark: Logo | Icon | str         # str: a custom composite (see COMPOSITES)
    learning: bool = False


def use(slug: str, label: str, mark) -> Tech:
    return Tech(slug, label, mark, False)


def learn(slug: str, label: str, mark) -> Tech:
    return Tech(slug, label, mark, True)


STACK: list[tuple[str, list[Tech]]] = [
    ("Languages & Development", [
        use("python", "Python", Logo("python")),
        use("javascript", "JavaScript", Logo("javascript", 40)),
        use("html5", "HTML5", Logo("html5")),
        use("css3", "CSS3", Logo("css3")),
        use("nodejs", "Node.js", Logo("nodejs", 46)),
        learn("csharp", "C#", Logo("csharp", 46)),
        learn("dotnet", ".NET", Logo("dotnet", 40)),
    ]),
    ("Data & Business Intelligence", [
        use("powerbi", "Power BI", Logo("powerbi", 42)),
        use("excel", "Excel", Logo("excel", 46)),
        use("power-query", "Power Query", Icon("power-query")),
        use("dax", "DAX", Icon("dax")),
        use("sql", "SQL", Icon("sql")),
        use("mariadb", "MariaDB", Logo("mariadb", 48)),
        use("heidisql", "HeidiSQL", Icon("heidisql")),
    ]),
    ("Automation & Integration", [
        use("playwright", "Playwright", Logo("playwright", 46)),
        use("seleniumbase", "SeleniumBase", Icon("seleniumbase")),
        use("rest-api", "REST APIs", Icon("rest-api")),
        use("json", "JSON", Logo("json", 42, plate=True)),
        use("cloudflare-workers", "Cloudflare|Workers", Logo("cloudflare-workers", 42)),
    ]),
    ("Infrastructure & DevOps", [
        use("windows-server", "Windows|Server", Logo("windows", 38)),
        use("linux", "Linux", Logo("linux", 44)),
        use("iis", "IIS", Icon("iis")),
        use("cloudflare", "Cloudflare", Logo("cloudflare", 50)),
        use("git", "Git", Logo("git", 42)),
        use("github", "GitHub", Logo("github", 42, P["paper"])),
        use("github-actions", "GitHub|Actions", Logo("github-actions", 42)),
        use("dns", "DNS", Icon("dns")),
    ]),
    ("Mobile Development", [
        learn("react-native", "React Native", Logo("react", 46)),
        learn("expo", "Expo", Logo("expo", 40, P["paper"])),
    ]),
    ("Artificial Intelligence", [
        use("claude", "Claude", Logo("claude", 42)),
        use("chatgpt", "ChatGPT", Logo("openai", 42, P["paper"])),
        use("codex", "Codex", Logo("codex", 40)),
        use("ai-agents", "AI Agents", Icon("ai-agents")),
        learn("multi-agent", "Multi-Agent|Systems", Icon("multi-agent")),
    ]),
    ("Tools & Management", [
        use("vscode", "VS Code", Logo("vscode", 42)),
        use("github-desktop", "GitHub|Desktop", "github-desktop"),
        use("jira", "Jira", Logo("jira", 46)),
        use("obsidian", "Obsidian", Logo("obsidian", 44)),
        use("scrum", "Scrum", Icon("scrum")),
    ]),
]

EXPERTISE = [   # (hub, [two areas]) in the order the work flows
    ("Operations", ["Logistics & Transportation", "Operational Planning"]),
    ("Data", ["Business Intelligence", "KPI Management"]),
    ("Automation", ["Process Optimization", "Systems Integration"]),
    ("Delivery", ["Project Management", "Digital Transformation"]),
]

FOCUS = [       # (icon, title, one factual line)
    ("swe", "Software Engineering", "Bachelor's at UNINTER"),
    ("architecture", "Systems Architecture", "Designing systems that scale"),
    ("ai", "Artificial Intelligence", "Agents and multi-agent systems"),
    ("security", "Cybersecurity", "Security fundamentals"),
]

PROJECTS = [
    ("OPS", "Operational management systems", "Tasks, capacity and performance in one source of truth.", "Private"),
    ("TRK", "Logistics tracking platforms", "End-to-end visibility of operational flows, from planning to execution.", "Private"),
    ("DSH", "Business intelligence dashboards", "Data models and DAX measures that turn operations data into decisions.", "Private"),
    ("AUT", "Process automation", "Scripts and data pipelines that replace repetitive manual work.", "Private"),
    ("API", "API integrations", "Systems connected through APIs, so data moves without manual handoffs.", "Private"),
    ("LAB", "Personal software projects", "Engineering, architecture and AI builds. Public repositories land here first.", "Upcoming"),
]


def write(rel: str, content: str) -> None:
    path = ASSETS / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


# ------------------------------------------------------------ shared bits ---

def backdrop(doc: Doc, w: float, h: float, focus: tuple[float, float], glow_r: float) -> tuple[str, str]:
    """Card background with masked map grid and glow. Returns (body, clip_id)."""
    clip, grid, mask, fade, glow, glow2 = (doc.uid(n) for n in ("card", "grid", "mask", "fade", "glow", "glow2"))
    fx, fy = focus
    doc.defs += [
        f'<clipPath id="{clip}"><rect width="{f(w)}" height="{f(h)}" rx="18"/></clipPath>',
        f'<pattern id="{grid}" width="32" height="32" patternUnits="userSpaceOnUse">'
        f'<path d="M32 0H0V32" fill="none" stroke="#F0F6FC" stroke-opacity="0.06"/></pattern>',
        f'<radialGradient id="{fade}" cx="{f(fx)}" cy="{f(fy)}" r="{f(glow_r * 1.35)}" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/></radialGradient>',
        f'<mask id="{mask}"><rect width="{f(w)}" height="{f(h)}" fill="url(#{fade})"/></mask>',
        f'<radialGradient id="{glow}" cx="{f(fx)}" cy="{f(fy)}" r="{f(glow_r)}" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{P["violet"]}" stop-opacity="0.24"/>'
        f'<stop offset="1" stop-color="{P["violet"]}" stop-opacity="0"/></radialGradient>',
        f'<radialGradient id="{glow2}" cx="0" cy="{f(h)}" r="{f(h * 1.1)}" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{P["lilac"]}" stop-opacity="0.07"/>'
        f'<stop offset="1" stop-color="{P["lilac"]}" stop-opacity="0"/></radialGradient>',
    ]
    body = (f'<rect width="{f(w)}" height="{f(h)}" fill="{P["night"]}"/>'
            f'<rect width="{f(w)}" height="{f(h)}" fill="url(#{grid})" mask="url(#{mask})"/>'
            f'<rect width="{f(w)}" height="{f(h)}" fill="url(#{glow})"/>'
            f'<rect width="{f(w)}" height="{f(h)}" fill="url(#{glow2})"/>')
    return body, clip


def frame(w: float, h: float) -> str:
    return f'<rect x="0.5" y="0.5" width="{f(w - 1)}" height="{f(h - 1)}" rx="17.5" fill="none" {HAIR}/>'


def hairline(doc: Doc, w: float, y: float) -> str:
    gid = doc.uid("hair")
    doc.defs.append(
        f'<linearGradient id="{gid}" x1="0" x2="1"><stop offset="0" stop-color="{P["violet"]}" stop-opacity="0"/>'
        f'<stop offset="0.45" stop-color="{P["violet"]}"/><stop offset="0.7" stop-color="{P["lilac"]}"/>'
        f'<stop offset="1" stop-color="{P["lilac"]}" stop-opacity="0"/></linearGradient>')
    return f'<rect x="0" y="{f(y)}" width="{f(w)}" height="1.5" fill="url(#{gid})" opacity="0.7"/>'


def station(x: float, y: float, r: float = 5, hub: bool = False) -> str:
    if hub:
        return (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{P["night"]}" stroke="{P["lilac"]}" stroke-width="3"/>'
                f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r * 0.35)}" fill="{P["lilac"]}"/>')
    return f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{P["night"]}" stroke="{P["violet"]}" stroke-width="2"/>'


def route(d: str, color: str, opacity: float, width: float = 2.5, extra: str = "") -> str:
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-opacity="{opacity}" stroke-width="{f(width)}" '
            f'stroke-linejoin="round" stroke-linecap="round"{" " + extra if extra else ""}/>')


def packet(d: str, dur: float, begin: float, r: float = 3.2) -> str:
    timing = f'dur="{f(dur)}s" begin="{f(begin)}s" repeatCount="indefinite"'
    return (f'<circle r="{f(r)}" fill="{P["lilac"]}" opacity="0">'
            f'<animateMotion path="{d}" {timing} calcMode="linear"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.08;0.88;1" {timing}/></circle>')


def particles(points: list[tuple[float, float, float, float]]) -> str:
    out = []
    for i, (x, y, r, o) in enumerate(points):
        anim = ""
        if i % 4 == 0:
            anim = (f'<animate attributeName="opacity" values="{o};{o * 0.25};{o}" dur="{5 + i % 3}s" '
                    f'begin="{i * 0.7:.1f}s" repeatCount="indefinite"/>')
        out.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{P["paper"]}" opacity="{o}">{anim}</circle>')
    return "".join(out)


def flag(x: float, y: float) -> str:
    """Brazil flag, 24 x 17."""
    return (f'<g transform="translate({f(x)} {f(y)})" aria-hidden="true">'
            f'<rect width="24" height="17" rx="2.5" fill="#009C3B"/>'
            f'<path d="M12 2.2L21.8 8.5L12 14.8L2.2 8.5Z" fill="#FFDF00"/>'
            f'<circle cx="12" cy="8.5" r="3.9" fill="#002776"/>'
            f'<path d="M8.3 7.6Q12 6.6 15.6 9.2" fill="none" stroke="#fff" stroke-width="0.8"/></g>')


# ----------------------------------------------------------------- header ---

def typing(doc: Doc, x: float, y_base: float, size: float) -> str:
    """Typed phrases with a block cursor. SMIL only, discrete steps."""
    pitch = size * 0.6
    type_s, hold_s, del_s, gap_s = 0.065, 2.0, 0.028, 0.45
    events: list[tuple[float, int]] = []          # (time, chars visible)
    windows: list[tuple[float, float]] = []
    t = 0.0
    for phrase in PHRASES:
        start = t
        events.append((t, 0))
        for k in range(1, len(phrase) + 1):
            t += type_s
            events.append((t, k))
        t += hold_s
        for k in range(len(phrase) - 1, -1, -1):
            t += del_s
            events.append((t, k))
        t += gap_s
        windows.append((start, t))
    total = t
    key_times = ";".join(f"{e[0] / total:.5f}" for e in events)
    widths = ";".join(f(e[1] * pitch) for e in events)
    cursor_x = ";".join(f(x + e[1] * pitch + 1) for e in events)
    clip = doc.uid("type")
    timing = f'dur="{f(total)}s" repeatCount="indefinite" calcMode="discrete"'
    doc.defs.append(
        f'<clipPath id="{clip}"><rect x="{f(x)}" y="{f(y_base - size)}" height="{f(size * 1.6)}" '
        f'width="{f(len(PHRASES[0]) * pitch)}"><animate attributeName="width" values="{widths}" '
        f'keyTimes="{key_times}" {timing}/></rect></clipPath>')
    lines = []
    for i, phrase in enumerate(PHRASES):
        start, end = windows[i]
        xs = " ".join(f(x + j * pitch) for j in range(len(phrase)))
        if i == 0:
            vis = f'<animate attributeName="opacity" values="1;0" keyTimes="0;{end / total:.5f}" {timing}/>'
            initial = 1
        else:
            vis = (f'<animate attributeName="opacity" values="0;1;0" '
                   f'keyTimes="0;{start / total:.5f};{min(end / total, 0.99999):.5f}" {timing}/>')
            initial = 0
        lines.append(f'<text x="{xs}" y="{f(y_base)}" font-family="{MONO}" font-size="{f(size)}" '
                     f'fill="{P["paper"]}" opacity="{initial}">{esc(phrase)}{vis}</text>')
    cursor = (f'<rect x="{f(x + len(PHRASES[0]) * pitch + 1)}" y="{f(y_base - size * 0.82)}" width="{f(pitch * 0.92)}" '
              f'height="{f(size * 1.08)}" rx="1.5" fill="{P["lilac"]}">'
              f'<animate attributeName="x" values="{cursor_x}" keyTimes="{key_times}" {timing}/>'
              f'<animate attributeName="opacity" values="1;0.15" dur="1.06s" repeatCount="indefinite" calcMode="discrete"/>'
              f'</rect>')
    return f'<g clip-path="url(#{clip})">{"".join(lines)}</g>{cursor}'


def header() -> str:
    W, H = 1200, 440
    doc = Doc("hd")
    hub = (960, 216)
    bg, clip = backdrop(doc, W, H, hub, 380)

    r1 = "M1056 -20V120L960 216H744"          # from the top, through the hub, to the terminus
    r1_twin = "M1068 -20V125L977 216"
    r2 = "M1220 312H1104L1008 216H960"        # from the right edge
    r3 = "M912 460V312L960 264V216"           # from the bottom edge
    r4 = "M1220 120H1152L1104 72V-20"         # a branch that never reaches the hub
    routes = (route(r4, P["violet"], 0.28, 2) + route(r1_twin, P["violet"], 0.22, 1.5) +
              route(r3, P["violet"], 0.55) + route(r2, P["violet"], 0.7) + route(r1, P["lilac"], 0.85))
    terminus = f'<rect x="740" y="206" width="8" height="20" rx="2" fill="{P["lilac"]}"/>'
    stations = (station(1056, 120) + station(1104, 312) + station(912, 312) + station(1152, 120, 4) +
                station(*hub, r=12, hub=True))
    packets = (packet(r1, 11, 0) + packet(r2, 8, 2.5) + packet(r3, 9, 5) + packet(r1, 11, 5.5))
    dust = particles([(812, 64, 1.4, .35), (880, 118, 1, .25), (1160, 40, 1.2, .3), (1010, 380, 1.3, .3),
                      (1172, 392, 1, .22), (760, 330, 1.1, .2), (1128, 236, 1.5, .35), (848, 400, 1, .2),
                      (690, 52, 1, .18), (1196, 210, 1, .25), (1000, 70, 1.2, .3), (780, 140, 1, .22)])

    name = doc.display("BRUNO RAMOS", 80, 120, 58, P["paper"], tracking=0.3)
    origin = (flag(80, 74) +
              text(114, 88, "Based in Brazil", 15, P["steel"]))
    bullet = f'<tspan fill="{P["violet"]}">  •  </tspan>'
    subtitle = (f'<text x="80" y="236" font-family="{SANS}" font-size="20" fill="{P["steel"]}" '
                f'xml:space="preserve">Software Engineering{bullet}Data Intelligence{bullet}Automation</text>')
    console = (f'<rect x="80.5" y="286.5" width="600" height="58" rx="12" fill="{P["graphite"]}" {HAIR}/>'
               f'<path d="M104 307l8 8.5-8 8.5" fill="none" stroke="{P["lilac"]}" stroke-width="2.4" '
               f'stroke-linecap="round" stroke-linejoin="round"/>' + typing(doc, 130, 322, 18))
    body = (f'<g clip-path="url(#{clip})">{bg}{dust}{routes}{packets}{terminus}{stations}'
            f'{hairline(doc, W, H - 1.5)}</g>{frame(W, H)}{origin}{name}{subtitle}{console}')
    return svg_doc(W, H, body, "Bruno Ramos — Software Engineering, Data Intelligence, Automation", doc.defs)


# ----------------------------------------------------------------- footer ---

def footer() -> str:
    W, H = 1200, 250
    doc = Doc("ft")
    dest = (300, 124)
    bg, clip = backdrop(doc, W, H, dest, 330)
    r1 = "M-20 56H184L252 124H300"
    r2 = "M-20 196H220L292 124"
    r3 = "M1220 40H1120L1072 -8"
    routes = route(r3, P["violet"], 0.25, 2) + route(r2, P["violet"], 0.6) + route(r1, P["lilac"], 0.85)
    packets = packet(r1, 7, 0) + packet(r2, 8, 3)
    dust = particles([(1100, 120, 1.3, .3), (1160, 200, 1, .22), (980, 60, 1, .2), (640, 210, 1.1, .18),
                      (420, 40, 1, .2), (1040, 214, 1.2, .25), (1180, 90, 1, .25)])
    quote = (f'<text x="344" y="122" font-family="{SANS}" font-size="31" font-weight="500" fill="{P["paper"]}">'
             f'Driven by ambition. Built through discipline.</text>')
    sign = doc.display("BRUNO RAMOS", 345, 150, 13, P["steel"], tracking=0.32)
    body = (f'<g clip-path="url(#{clip})">{bg}{dust}{routes}{packets}{station(*dest, r=12, hub=True)}'
            f'{hairline(doc, W, 0)}</g>{frame(W, H)}{quote}{sign}')
    return svg_doc(W, H, body, "Driven by ambition. Built through discipline.", doc.defs)


# ------------------------------------------------------------------ logos ---

def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def embed_logo(file: str, x: float, y: float, size: float, prefix: str, color: str | None = None) -> str:
    """A vendored logo as a nested <svg>, ids namespaced, optionally recolored."""
    root = ET.fromstring((LOGOS / f"{file}.svg").read_text(encoding="utf-8"))
    ids = {el.get("id") for el in root.iter() if el.get("id")}

    def ref(m: re.Match) -> str:
        return f"url(#{prefix}-{m.group(1)})" if m.group(1) in ids else m.group(0)

    for el in root.iter():
        if el.get("id"):
            el.set("id", f"{prefix}-{el.get('id')}")
        for k, v in list(el.attrib.items()):
            if _local(k) == "href" and v.startswith("#") and v[1:] in ids:
                el.set(k, f"#{prefix}-{v[1:]}")
            elif "url(" in v:
                el.set(k, re.sub(r"url\(\s*['\"]?#([^)'\"\s]+)['\"]?\s*\)", ref, v))
        if _local(el.tag) == "style" and el.text:
            el.text = re.sub(r"url\(\s*['\"]?#([^)'\"\s]+)['\"]?\s*\)", ref, el.text)
            el.text = re.sub(r"#([A-Za-z_][\w\-]*)", lambda m: f"#{prefix}-{m.group(1)}" if m.group(1) in ids
                             else m.group(0), el.text)

    if color:
        def paint(el: ET.Element) -> None:
            if _local(el.tag) in ("mask", "clipPath", "defs", "linearGradient", "radialGradient"):
                return
            if el.get("fill") not in (None, "none"):
                el.set("fill", color)
            if "fill" in (el.get("style") or ""):
                el.set("style", re.sub(r"fill\s*:\s*(?!none)[^;]+", f"fill:{color}", el.get("style")))
            for child in el:
                paint(child)
        paint(root)
        if root.get("fill") != "none":
            root.set("fill", color)

    root.attrib.update({"x": f(x), "y": f(y), "width": f(size), "height": f(size),
                        "preserveAspectRatio": "xMidYMid meet", "aria-hidden": "true"})
    return ET.tostring(root, encoding="unicode")


def github_desktop(doc: Doc, x: float, y: float, size: float) -> str:
    """GitHub Desktop app icon, from desktop/desktop icon.json: purple gradient tile + white Octocat."""
    gid = doc.uid("ghd")
    doc.defs.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="0.7">'
                    f'<stop offset="0" stop-color="#9C3CC9"/><stop offset="1" stop-color="#5A1087"/></linearGradient>')
    return (f'<rect x="{f(x)}" y="{f(y)}" width="{f(size)}" height="{f(size)}" rx="{f(size * 0.225)}" fill="url(#{gid})"/>'
            + embed_logo("github-desktop-octocat", x, y, size, doc.uid("gho"), "#FFFFFF"))


COMPOSITES: dict[str, Callable[[Doc, float, float, float], str]] = {"github-desktop": github_desktop}


# ------------------------------------------------------------ line icons ---
# Drawn on a 48-unit grid: lilac strokes, violet tint for the solid areas.

def line(width: float) -> str:
    return (f'fill="none" stroke="{P["lilac"]}" stroke-width="{f(width)}" '
            'stroke-linecap="round" stroke-linejoin="round"')


LINE = line(2.6)
TINT = f'fill="{P["violet"]}" fill-opacity="0.24"'
DOT = f'fill="{P["lilac"]}"'


def _towards(p, q, r):
    """Point on segment p->q at distance r from p."""
    d = hypot(q[0] - p[0], q[1] - p[1])
    return (p[0] + (q[0] - p[0]) * r / d, p[1] + (q[1] - p[1]) * r / d)


def _arc_arrow(cx, cy, r, start_deg, sweep_deg, head=5.5):
    a0, a1 = start_deg * pi / 180, (start_deg + sweep_deg) * pi / 180
    p0 = (cx + r * cos(a0), cy + r * sin(a0))
    p1 = (cx + r * cos(a1), cy + r * sin(a1))
    large = 1 if abs(sweep_deg) > 180 else 0
    arc = f"M{f(p0[0])} {f(p0[1])}A{f(r)} {f(r)} 0 {large} 1 {f(p1[0])} {f(p1[1])}"
    t = (-sin(a1), cos(a1))                     # tangent, clockwise
    n = (cos(a1), sin(a1))                      # outward normal
    back = (p1[0] - t[0] * head, p1[1] - t[1] * head)
    w1 = (back[0] + n[0] * head * 0.8, back[1] + n[1] * head * 0.8)
    w2 = (back[0] - n[0] * head * 0.8, back[1] - n[1] * head * 0.8)
    tip = f"M{f(w1[0])} {f(w1[1])}L{f(p1[0])} {f(p1[1])}L{f(w2[0])} {f(w2[1])}"
    return arc, tip


def _window(dots: bool = True) -> str:
    return (f'<rect x="5" y="8" width="38" height="32" rx="5" {LINE}/>'
            f'<path d="M5 15.5H43" {LINE}/>'
            f'<path d="M9.5 8.5h29a4.5 4.5 0 0 1 4.5 4.5v2.5H5V13a4.5 4.5 0 0 1 4.5-4.5Z" {TINT}/>'
            + (f'<circle cx="10.5" cy="12" r="1.4" {DOT}/><circle cx="15" cy="12" r="1.4" {DOT}/>' if dots else ""))


def icon_body(name: str) -> str:
    if name == "power-query":       # a table being transformed into a result
        arc = "M17 30.5V35a5 5 0 0 0 5 5h9"
        return (f'<rect x="5" y="6" width="24" height="21" rx="4" {TINT}/>'
                f'<rect x="5" y="6" width="24" height="21" rx="4" {LINE}/>'
                f'<path d="M5 13H29M13 13V27" {LINE}/>'
                f'<path d="{arc}M27.5 36.5L31 40L27.5 43.5" {LINE}/>'
                f'<rect x="34" y="33" width="10" height="10" rx="3" fill="{P["lilac"]}"/>')
    if name == "dax":               # a measure: sigma over a small bar series
        return (f'<path d="M35 8H13L24.5 24L13 40H35" {line(3)}/>'
                f'<path d="M38.5 40V33M43 40V28" {LINE}/>')
    if name == "sql":               # database cylinder
        return (f'<ellipse cx="24" cy="11" rx="14" ry="5" {TINT}/>'
                f'<ellipse cx="24" cy="11" rx="14" ry="5" {LINE}/>'
                f'<path d="M10 11V37c0 2.8 6.3 5 14 5s14-2.2 14-5V11" {LINE}/>'
                f'<path d="M10 24c0 2.8 6.3 5 14 5s14-2.2 14-5" {LINE}/>')
    if name == "heidisql":          # a database client: window with a result grid
        return (_window() + f'<path d="M11 23H37M11 29.5H37M11 36H29M20 21V38" {line(2.2)}/>')
    if name == "seleniumbase":      # browser automation: window with a passed check
        return _window() + f'<path d="M16 28.5l5.5 5.5L33 22.5" {line(3)}/>'
    if name == "rest-api":          # braces with request and response
        return (f'<path d="M13 8c-4 0-5.5 2-5.5 5.5V19c0 3-1.2 5-4 5 2.8 0 4 2 4 5v5.5C7.5 38 9 40 13 40" {LINE}/>'
                f'<path d="M35 8c4 0 5.5 2 5.5 5.5V19c0 3 1.2 5 4 5-2.8 0-4 2-4 5v5.5c0 3.5-1.5 5.5-5.5 5.5" {LINE}/>'
                f'<path d="M17 19.5H31M27.5 16L31 19.5L27.5 23" {LINE}/>'
                f'<path d="M31 28.5H17M20.5 25L17 28.5L20.5 32" {LINE}/>')
    if name == "iis":               # web server: rack units and a globe
        return (f'<rect x="4" y="7" width="26" height="11" rx="3" {LINE}/>'
                f'<rect x="4" y="21" width="22" height="11" rx="3" {LINE}/>'
                f'<circle cx="9.5" cy="12.5" r="1.5" {DOT}/><circle cx="9.5" cy="26.5" r="1.5" {DOT}/>'
                f'<path d="M15 12.5H24" {LINE}/>'
                f'<circle cx="35" cy="34" r="9" {TINT}/><circle cx="35" cy="34" r="9" {LINE}/>'
                f'<path d="M26 34H44M35 25c-3.6 3-3.6 15 0 18M35 25c3.6 3 3.6 15 0 18" {line(2)}/>')
    if name == "dns":               # globe with a resolved node
        return (f'<circle cx="22" cy="26" r="16" {TINT}/><circle cx="22" cy="26" r="16" {LINE}/>'
                f'<path d="M6 26H38M22 10c-5.5 4.5-5.5 27.5 0 32M22 10c5.5 4.5 5.5 27.5 0 32" {line(2.2)}/>'
                f'<path d="M9 17.5H35M9 34.5H35" {line(2)}/>'
                f'<circle cx="39" cy="9" r="5" fill="{P["lilac"]}"/>'
                f'<path d="M35.5 12.5L32.5 15.5" {line(2.2)}/>')
    if name == "ai-agents":         # an agent: head, sensors, antenna
        return (f'<rect x="9" y="15" width="30" height="24" rx="8" {TINT}/>'
                f'<rect x="9" y="15" width="30" height="24" rx="8" {LINE}/>'
                f'<path d="M24 15V9.5M4.5 24v7M43.5 24v7M19.5 33h9" {LINE}/>'
                f'<circle cx="24" cy="7" r="2.8" {DOT}/>'
                f'<circle cx="18.5" cy="26" r="2.8" {DOT}/><circle cx="29.5" cy="26" r="2.8" {DOT}/>')
    if name == "multi-agent":       # three agents that talk to each other
        nodes = [(24, 9.5), (9.5, 36), (38.5, 36)]
        r = 6
        edges = "".join(
            f'<path d="M{f(a[0])} {f(a[1])}L{f(b[0])} {f(b[1])}" {LINE}/>'
            for p, q in ((0, 1), (1, 2), (2, 0))
            for a, b in [(_towards(nodes[p], nodes[q], r + 2.5), _towards(nodes[q], nodes[p], r + 2.5))])
        circles = "".join(f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" {TINT}/><circle cx="{f(x)}" cy="{f(y)}" r="{r}" {LINE}/>'
                          for x, y in nodes)
        return edges + circles + f'<circle cx="24" cy="9.5" r="2.2" {DOT}/>'
    if name == "scrum":             # the sprint loop around an increment
        arc, tip = _arc_arrow(24, 24, 16, -70, 300)
        return (f'<path d="{arc}" {LINE}/><path d="{tip}" {LINE}/>'
                f'<rect x="18" y="18" width="12" height="12" rx="3.5" fill="{P["lilac"]}"/>')
    # ------- Current Focus marks
    if name == "swe":
        return f'<path d="M15.5 14L5.5 24L15.5 34M32.5 14L42.5 24L32.5 34M27.5 9L20.5 39" {line(3)}/>'
    if name == "architecture":
        return (f'<rect x="16" y="5" width="16" height="11" rx="3" {TINT}/><rect x="16" y="5" width="16" height="11" rx="3" {LINE}/>'
                f'<rect x="4" y="32" width="16" height="11" rx="3" {LINE}/><rect x="28" y="32" width="16" height="11" rx="3" {LINE}/>'
                f'<path d="M24 16V24M12 32V24H36V32" {LINE}/>')
    if name == "ai":
        star = "M22 5C23.6 16 28 20.4 39 22C28 23.6 23.6 28 22 39C20.4 28 16 23.6 5 22C16 20.4 20.4 16 22 5Z"
        small = "M38 31C38.7 35.2 40 36.4 44 37C40 37.6 38.7 38.8 38 43C37.3 38.8 36 37.6 32 37C36 36.4 37.3 35.2 38 31Z"
        return f'<path d="{star}" {TINT}/><path d="{star}" {LINE}/><path d="{small}" fill="{P["lilac"]}"/>'
    if name == "security":
        shield = "M24 4.5L39 10V22.5C39 32 32.5 39.5 24 43.5C15.5 39.5 9 32 9 22.5V10Z"
        return (f'<path d="{shield}" {TINT}/><path d="{shield}" {LINE}/>'
                f'<circle cx="24" cy="21" r="4.2" {LINE}/><path d="M24 25.2V31" {LINE}/>')
    raise KeyError(name)


def line_icon(name: str, x: float, y: float, size: float) -> str:
    return (f'<svg x="{f(x)}" y="{f(y)}" width="{f(size)}" height="{f(size)}" viewBox="0 0 48 48" '
            f'aria-hidden="true">{icon_body(name)}</svg>')


# ------------------------------------------------------------------ tiles ---

TILE_W, TILE_H, MARK_CY = 96, 104, 38


def mark(doc: Doc, m, cx: float, cy: float) -> str:
    if isinstance(m, Logo):
        plate = (f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(m.size * 0.5)}" fill="{P["paper"]}"/>' if m.plate else "")
        return plate + embed_logo(m.file, cx - m.size / 2, cy - m.size / 2, m.size, doc.uid("lg"), m.color)
    if isinstance(m, Icon):
        return line_icon(m.name, cx - m.size / 2, cy - m.size / 2, m.size)
    size = 42
    return COMPOSITES[m](doc, cx - size / 2, cy - size / 2, size)


def tile(t: Tech) -> str:
    W, H = TILE_W, TILE_H
    doc = Doc("tl")
    if t.learning:
        shell = (f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="{P["night"]}" '
                 f'stroke="{P["violet"]}" stroke-opacity="0.85" stroke-width="1.3" stroke-dasharray="4 3"/>'
                 f'<circle cx="13" cy="13" r="3" fill="none" stroke="{P["lilac"]}" stroke-width="1.4"/>')
        color = P["lilac"]
    else:
        shell = (f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{P["graphite"]}" '
                 f'stroke="#F0F6FC" stroke-opacity="0.1"/>'
                 f'<circle cx="13" cy="13" r="3" fill="{P["lilac"]}"/>')
        color = P["paper"]
    lines = t.label.split("|")
    label_y = [80, 94] if len(lines) == 2 else [86]
    labels = "".join(text(W / 2, y, ln, 12, color, weight=500, anchor="middle") for ln, y in zip(lines, label_y))
    state = "currently learning" if t.learning else "in use"
    return svg_doc(W, H, shell + mark(doc, t.mark, W / 2, MARK_CY) + labels,
                   f"{t.label.replace('|', ' ')} — {state}", doc.defs)


def stack_markdown() -> str:
    """The Tech Stack block of README.md, generated from STACK."""
    out = ["<sub>Solid cards are tools I use in practice. Dashed cards are what I'm currently learning.</sub>", ""]
    for group, techs in STACK:
        out += [f"#### {group}", "", "<p>"]
        for t in techs:
            alt = t.label.replace("|", " ") + (" (learning)" if t.learning else "")
            out.append(f'  <img src="assets/icons/{t.slug}.svg" width="{TILE_W}" height="{TILE_H}" alt="{esc(alt)}">')
        out += ["</p>", ""]
    return "\n".join(out).rstrip() + "\n"


def sync_readme() -> None:
    """Rewrite the Tech Stack block, if the README currently shows one."""
    md = README.read_text(encoding="utf-8")
    new, n = re.subn(r"(<!-- stack:start -->\n).*?(<!-- stack:end -->)",
                     lambda m: m.group(1) + "\n" + stack_markdown() + "\n" + m.group(2), md, flags=re.S)
    if n > 1:
        raise SystemExit("README.md has more than one <!-- stack:start --> ... <!-- stack:end --> block")
    if new != md:
        README.write_text(new, encoding="utf-8", newline="\n")


# -------------------------------------------------------------- expertise ---

def expertise() -> str:
    """Route map: four hubs on one line, two areas of expertise branching from each."""
    W, H = 900, 282
    doc = Doc("ex")
    line_y, top_y, bot_y = 118, 46, 190
    x0, pitch = 44, 220
    main = f"M24 {line_y}H{W - 36}"
    out = [f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="{P["night"]}" {HAIR}/>']
    spurs, stations, labels = [], [], []
    for i, (hub, (up, down)) in enumerate(EXPERTISE):
        x = x0 + i * pitch
        spurs.append(route(f"M{x} {top_y}V{bot_y}", P["violet"], 0.5, 2))
        stations += [station(x, top_y, 6), station(x, bot_y, 6), station(x, line_y, 10, hub=True)]
        labels += [text(x + 18, top_y + 5, up, 14.5, P["paper"], weight=500),
                   text(x + 18, bot_y + 5, down, 14.5, P["paper"], weight=500),
                   text(x + 20, line_y - 14, hub, 13, P["lilac"], weight=600)]
    out.append(route(main, P["lilac"], 0.85, 3))
    out += spurs
    out.append(f'<path d="M{W - 44} {line_y - 7}L{W - 33} {line_y}L{W - 44} {line_y + 7}" fill="none" '
               f'stroke="{P["lilac"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
    out.append(packet(main, 9, 0) + packet(main, 9, 4.5))
    out += stations + labels
    out.append(f'<rect x="24" y="{H - 50}" width="{W - 48}" height="1" fill="#F0F6FC" fill-opacity="0.06"/>')
    out.append(text(24, H - 20, "Operations create the data, data drives automation, and automation delivers "
                    "the change.", 13.5, P["steel"]))
    title = ("Professional expertise: " + "; ".join(f"{hub}: {a} and {b}" for hub, (a, b) in EXPERTISE))
    return svg_doc(W, H, "".join(out), title, doc.defs)


# ------------------------------------------------------------------ focus ---

def focus() -> str:
    """Current Focus: four stops on a dashed route, still being built."""
    W, H = 900, 168
    doc = Doc("fc")
    cy, x0, pitch, r = 50, 48, 218, 26
    out = [f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="{P["night"]}" {HAIR}/>',
           route(f"M{x0} {cy}H{W - 40}", P["violet"], 0.75, 2, 'stroke-dasharray="2 7"'),
           f'<path d="M{W - 46} {cy - 6}L{W - 37} {cy}L{W - 46} {cy + 6}" fill="none" stroke="{P["violet"]}" '
           f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>']
    for i, (icon, title, note) in enumerate(FOCUS):
        x = x0 + i * pitch
        out.append(f'<circle cx="{x}" cy="{cy}" r="{r}" fill="{P["night"]}" stroke="{P["violet"]}" '
                   f'stroke-width="1.5" stroke-dasharray="4 3"/>')
        out.append(line_icon(icon, x - 15, cy - 15, 30))
        out.append(text(x - r, 112, title, 16, P["paper"], weight=600))
        out.append(text(x - r, 136, note, 13, P["steel"]))
    return svg_doc(W, H, "".join(out), "Current focus: " + ", ".join(t for _, t, _ in FOCUS), doc.defs)


# --------------------------------------------------------------- projects ---

def projects() -> str:
    W, row_h, top = 900, 76, 64
    H = top + row_h * len(PROJECTS) + 18
    doc = Doc("pj")
    out = [f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="{P["night"]}" {HAIR}/>',
           text(64, 40, "Track", 13, P["steel"]), text(150, 40, "Scope", 13, P["steel"]),
           text(W - 32, 40, "Status", 13, P["steel"], anchor="end"),
           f'<rect x="24" y="{top - 0.5}" width="{W - 48}" height="1" fill="#F0F6FC" fill-opacity="0.08"/>']
    line_x = 38
    first_y, last_y = top + row_h / 2, top + row_h * (len(PROJECTS) - 0.5)
    out.append(f'<path d="M{line_x} {f(first_y)}V{f(last_y)}" stroke="{P["violet"]}" stroke-opacity="0.6" '
               f'stroke-width="2.5" stroke-linecap="round"/>')
    for i, (code, title, scope, status) in enumerate(PROJECTS):
        y0 = top + i * row_h
        cy = y0 + row_h / 2
        upcoming = status != "Private"
        if i:
            out.append(f'<rect x="64" y="{f(y0 - 0.5)}" width="{W - 88}" height="1" fill="#F0F6FC" fill-opacity="0.05"/>')
        out.append(station(line_x, cy, 6) if upcoming else
                   f'<circle cx="{line_x}" cy="{f(cy)}" r="6" fill="{P["lilac"]}"/>')
        out.append(doc.display(code, 64, cy - 8, 16, P["lilac"], tracking=0.16))
        out.append(text(150, cy - 4, title, 17, P["paper"], weight=600))
        out.append(text(150, cy + 18, scope, 14, P["steel"]))
        pill_w = 74 if not upcoming else 86
        stroke = f'stroke="{P["violet"]}"' if upcoming else 'stroke="#F0F6FC" stroke-opacity="0.18"'
        out.append(f'<rect x="{f(W - 32 - pill_w)}" y="{f(cy - 13)}" width="{pill_w}" height="26" rx="13" '
                   f'fill="none" {stroke}/>')
        out.append(text(W - 32 - pill_w / 2, cy + 4.5, status, 12.5, P["lilac"] if upcoming else P["steel"],
                        anchor="middle"))
    return svg_doc(W, H, "".join(out), "Featured projects: six build tracks, described by scope", doc.defs)


# ---------------------------------------------------------------- buttons ---

GITHUB_MARK = ("M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 "
               "0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 "
               "0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 "
               "1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 "
               "1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 "
               "1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 "
               "3.58-8 8-8Z")


def button(label: str, detail: str, icon: str) -> str:
    W, H = 252, 60
    body = (f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="13" fill="{P["graphite"]}" '
            f'stroke="#F0F6FC" stroke-opacity="0.12"/>{icon}'
            + text(62, 27, label, 15.5, P["paper"], weight=600)
            + text(62, 45, detail, 12.5, P["steel"]))
    return svg_doc(W, H, body, f"{label}: {detail}")


def email_icon() -> str:
    return (f'<g transform="translate(20 19)" fill="none" stroke="{P["lilac"]}" stroke-width="1.8" '
            f'stroke-linejoin="round"><rect x="1" y="1" width="26" height="20" rx="3.5"/>'
            f'<path d="M3 4.5l11 8.5 11-8.5"/></g>')


def github_icon() -> str:
    return f'<path transform="translate(20 16) scale(1.75)" d="{GITHUB_MARK}" fill="{P["paper"]}"/>'


def main() -> None:
    write("header.svg", header())
    write("footer.svg", footer())
    write("projects.svg", projects())
    write("expertise.svg", expertise())
    write("focus.svg", focus())
    made = set()
    for _, techs in STACK:
        for t in techs:
            write(f"icons/{t.slug}.svg", tile(t))
            made.add(f"{t.slug}.svg")
    for stale in (ASSETS / "icons").glob("*.svg"):     # icons/ holds generated tiles only
        if stale.name not in made:
            stale.unlink()
    write("buttons/email.svg", button("Email", "heisenxl7@gmail.com", email_icon()))
    write("buttons/github.svg", button("GitHub", "github.com/heisenxl7", github_icon()))
    sync_readme()


if __name__ == "__main__":
    main()
