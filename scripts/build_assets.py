"""Build the static SVG assets of the profile README.

Run from the repository root:  python scripts/build_assets.py
Writes assets/header.svg, assets/footer.svg, assets/projects.svg,
assets/icons/*.svg and assets/buttons/*.svg. Standard library only.
"""

from __future__ import annotations

from pathlib import Path

from svgkit import MONO, PALETTE as P, SANS, Doc, esc, f, svg_doc, text

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

PHRASES = [
    "Building intelligent solutions.",
    "Turning complexity into simplicity.",
    "Engineering the future.",
    "Automating what matters.",
]

STACK = {
    "data": [("PBI", "Power BI"), ("XLS", "Excel"), ("PQ", "Power Query"),
             ("DAX", "Data Analysis|Expressions")],
    "dev": [("PY", "Python"), ("JS", "JavaScript"), ("NODE", "Node.js"),
            ("HTML", "HyperText|Markup Language"), ("CSS", "Cascading|Style Sheets")],
    "db": [("SQL", "Structured|Query Language"), ("MDB", "MariaDB")],
    "infra": [("GIT", "Git"), ("GH", "GitHub"), ("WIN", "Windows Server"), ("CF", "Cloudflare"),
              ("VSC", "VS Code"), ("JIRA", "Jira"), ("OBS", "Obsidian")],
    "ai": [("CLD", "Claude"), ("GPT", "ChatGPT"), ("AGT", "AI Agents"),
           ("AID", "AI-assisted|development")],
}

LEARNING = [("SWE", "Software|Engineering"), ("PY", "Python"), ("SQL", "Structured|Query Language"),
            ("C#", "C Sharp"), (".NET", ".NET platform"), ("ARCH", "Software|Architecture"),
            ("SEC", "Cybersecurity"), ("AI", "Artificial|Intelligence"), ("MAS", "Multi-Agent|Systems"),
            ("EN", "English")]

PROJECTS = [
    ("OPS", "Operational management systems", "Tasks, capacity and performance in one source of truth.", "Private"),
    ("TRK", "Logistics tracking platforms", "End-to-end visibility of operational flows, from planning to execution.", "Private"),
    ("DSH", "Business intelligence dashboards", "Data models and DAX measures that turn operations data into decisions.", "Private"),
    ("AUT", "Process automation", "Scripts and data pipelines that replace repetitive manual work.", "Private"),
    ("API", "API integrations", "Systems connected through APIs, so data moves without manual handoffs.", "Private"),
    ("LAB", "Personal software projects", "Engineering, architecture and AI builds. Public repositories land here first.", "Upcoming"),
]

HAIR = 'stroke="#F0F6FC" stroke-opacity="0.08"'


def write(rel: str, content: str) -> None:
    path = ASSETS / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def slug(code: str) -> str:
    return {"C#": "csharp", ".NET": "dotnet"}.get(code, code.lower())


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


def route(d: str, color: str, opacity: float, width: float = 2.5) -> str:
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-opacity="{opacity}" stroke-width="{f(width)}" '
            f'stroke-linejoin="round" stroke-linecap="round"/>')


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


# ------------------------------------------------------------------ tiles ---

def tile(code: str, name: str, learning: bool) -> str:
    W, H = 104, 100
    doc = Doc("tl")
    lines = name.split("|")
    if learning:
        shell = (f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="{P["night"]}" '
                 f'stroke="{P["violet"]}" stroke-opacity="0.85" stroke-width="1.3" stroke-dasharray="4 3"/>'
                 f'<circle cx="14" cy="14" r="3" fill="none" stroke="{P["lilac"]}" stroke-width="1.4"/>')
        color = P["lilac"]
    else:
        shell = (f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{P["graphite"]}" '
                 f'stroke="#F0F6FC" stroke-opacity="0.1"/>'
                 f'<circle cx="14" cy="14" r="3" fill="{P["lilac"]}"/>')
        color = P["paper"]
    top = 28 if len(lines) == 2 else 33
    mark = doc.display(code, W / 2, top, 21, color, tracking=0.14, anchor="middle")
    label_y = [69, 84] if len(lines) == 2 else [76]
    labels = "".join(text(W / 2, y, ln, 11.5, P["steel"], anchor="middle") for ln, y in zip(lines, label_y))
    state = "currently learning" if learning else "in use"
    return svg_doc(W, H, shell + mark + labels, f"{name.replace('|', ' ')} ({code}) — {state}", doc.defs)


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
    for group in STACK.values():
        for code, name in group:
            write(f"icons/{slug(code)}.svg", tile(code, name, learning=False))
    for code, name in LEARNING:
        write(f"icons/learning-{slug(code)}.svg", tile(code, name, learning=True))
    write("buttons/email.svg", button("Email", "heisenxl7@gmail.com", email_icon()))
    write("buttons/github.svg", button("GitHub", "github.com/heisenxl7", github_icon()))


if __name__ == "__main__":
    main()
