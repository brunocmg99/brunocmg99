"""Vendor the technology logos used by the Tech Stack cards.

Run from the repository root, only when a logo is added or changed:
    python scripts/fetch_logos.py

Downloads each logo from a pinned release or commit, strips anything that is
not plain vector artwork (scripts, event handlers, external references,
editor metadata) and writes it to assets/logos/. It also stores the license
texts and writes assets/logos/SOURCES.md. build_assets.py reads only the local
files, so regenerating the README assets never needs the network.
Standard library only.
"""

from __future__ import annotations

import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "logos"

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", XLINK_NS)

# Pinned sources. Every URL below points at an immutable tag or commit.
SOURCES = {
    "devicon": {
        "name": "Devicon v2.18.0", "license": "MIT", "home": "https://github.com/devicons/devicon",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@v2.18.0/icons/{0}",
        "license_url": "https://cdn.jsdelivr.net/gh/devicons/devicon@v2.18.0/LICENSE",
    },
    "simple-icons": {
        "name": "Simple Icons 16.41.0", "license": "CC0-1.0", "home": "https://github.com/simple-icons/simple-icons",
        "url": "https://cdn.jsdelivr.net/npm/simple-icons@16.41.0/icons/{0}",
        "license_url": "https://cdn.jsdelivr.net/npm/simple-icons@16.41.0/LICENSE.md",
    },
    "gilbarbara-logos": {
        "name": "gilbarbara/logos @875d71c", "license": "CC0-1.0", "home": "https://github.com/gilbarbara/logos",
        "url": "https://cdn.jsdelivr.net/gh/gilbarbara/logos@875d71c5a8e4aa90a33f8b3ea15b8945de9cc183/logos/{0}",
        "license_url": "https://cdn.jsdelivr.net/gh/gilbarbara/logos@875d71c5a8e4aa90a33f8b3ea15b8945de9cc183/LICENSE.txt",
    },
    "vscode-icons": {
        "name": "vscode-icons @475af3e", "license": "MIT", "home": "https://github.com/vscode-icons/vscode-icons",
        "url": "https://cdn.jsdelivr.net/gh/vscode-icons/vscode-icons@475af3e182ca64ca7c8c73377d7e7cecea3ca33c/icons/{0}",
        "license_url": "https://cdn.jsdelivr.net/gh/vscode-icons/vscode-icons@475af3e182ca64ca7c8c73377d7e7cecea3ca33c/LICENSE",
    },
    "github-desktop": {
        "name": "desktop/desktop @84760ee", "license": "MIT", "home": "https://github.com/desktop/desktop",
        "url": "https://raw.githubusercontent.com/desktop/desktop/84760eee36e02e9579d99139412f181b39a7719c/{0}",
        "license_url": "https://raw.githubusercontent.com/desktop/desktop/84760eee36e02e9579d99139412f181b39a7719c/LICENSE",
    },
}

# local file -> (source, path inside the source, what it is)
LOGOS = {
    "python": ("devicon", "python/python-original.svg", "Python"),
    "javascript": ("devicon", "javascript/javascript-original.svg", "JavaScript"),
    "html5": ("devicon", "html5/html5-original.svg", "HTML5"),
    "css3": ("devicon", "css3/css3-original.svg", "CSS3"),
    "nodejs": ("devicon", "nodejs/nodejs-original.svg", "Node.js"),
    "csharp": ("devicon", "csharp/csharp-original.svg", "C#"),
    "dotnet": ("gilbarbara-logos", "dotnet.svg", ".NET"),
    "powerbi": ("gilbarbara-logos", "microsoft-power-bi.svg", "Power BI"),
    "excel": ("vscode-icons", "file_type_excel.svg", "Microsoft Excel"),
    "mariadb": ("gilbarbara-logos", "mariadb-icon.svg", "MariaDB"),
    "playwright": ("devicon", "playwright/playwright-original.svg", "Playwright"),
    "json": ("devicon", "json/json-original.svg", "JSON"),
    "cloudflare-workers": ("devicon", "cloudflareworkers/cloudflareworkers-original.svg", "Cloudflare Workers"),
    "windows": ("devicon", "windows11/windows11-original.svg", "Windows"),
    "linux": ("gilbarbara-logos", "linux-tux.svg", "Linux (Tux)"),
    "cloudflare": ("devicon", "cloudflare/cloudflare-original.svg", "Cloudflare"),
    "git": ("devicon", "git/git-original.svg", "Git"),
    "github": ("simple-icons", "github.svg", "GitHub"),
    "github-actions": ("devicon", "githubactions/githubactions-original.svg", "GitHub Actions"),
    "react": ("devicon", "reactnative/reactnative-original.svg", "React / React Native"),
    "expo": ("simple-icons", "expo.svg", "Expo"),
    "claude": ("devicon", "claude/claude-original.svg", "Claude"),
    "openai": ("gilbarbara-logos", "openai-icon.svg", "OpenAI (ChatGPT)"),
    "codex": ("gilbarbara-logos", "codex-dark.svg", "Codex"),
    "vscode": ("devicon", "vscode/vscode-original.svg", "Visual Studio Code"),
    "github-desktop-octocat": ("github-desktop", "app/static/logos/prod/icon-logo.icon/Assets/1 – Layer 3.svg",
                               "GitHub Desktop app icon, foreground layer (background is drawn by build_assets.py "
                               "from the gradient in icon.json)"),
    "jira": ("devicon", "jira/jira-original.svg", "Jira"),
    "obsidian": ("gilbarbara-logos", "obsidian-icon.svg", "Obsidian"),
}

DROP_TAGS = {"script", "foreignObject", "metadata", "title", "desc", "a", "iframe", "audio", "video", "image",
             "use_external", "namedview"}


def get(url: str) -> bytes:
    parts = urllib.parse.urlsplit(url)
    url = urllib.parse.urlunsplit(parts._replace(path=urllib.parse.quote(parts.path, safe="/@")))
    req = urllib.request.Request(url, headers={"User-Agent": "profile-logo-vendor"})
    with urllib.request.urlopen(req, timeout=40) as resp:
        return resp.read()


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def sanitize(raw: bytes) -> str:
    """Return plain SVG markup: no DTD, scripts, handlers or external references."""
    text = raw.decode("utf-8-sig")
    if re.search(r"<!ENTITY", text, re.I):
        raise ValueError("entity declarations are not accepted")
    text = re.sub(r"<!DOCTYPE[^>]*>", "", text, flags=re.I)
    text = re.sub(r"<\?xml[^>]*\?>", "", text)
    root = ET.fromstring(text)
    if local(root.tag) != "svg":
        raise ValueError("not an SVG document")

    def clean(el: ET.Element) -> None:
        for child in list(el):
            ns = child.tag[1:].split("}")[0] if child.tag.startswith("{") else SVG_NS
            if ns != SVG_NS or local(child.tag) in DROP_TAGS or not isinstance(child.tag, str):
                el.remove(child)
                continue
            if local(child.tag) == "style" and re.search(r"@import|url\((?!\s*['\"]?#)", child.text or ""):
                el.remove(child)
                continue
            clean(child)
        for attr in list(el.attrib):
            name = local(attr)
            ns = attr[1:].split("}")[0] if attr.startswith("{") else None
            value = el.attrib[attr]
            if name.lower().startswith("on"):
                del el.attrib[attr]
            elif name == "href" and not value.startswith("#"):
                del el.attrib[attr]
            elif ns not in (None, XLINK_NS):
                del el.attrib[attr]
            elif "url(" in value and not re.fullmatch(r"url\(\s*['\"]?#[^)]*\)", value.strip()) and name != "style":
                del el.attrib[attr]
            elif name == "style" and re.search(r"url\((?!\s*['\"]?#)", value):
                del el.attrib[attr]

    clean(root)
    if "viewBox" not in root.attrib:
        w = float(re.sub(r"[^\d.]", "", root.attrib.get("width", "0")) or 0)
        h = float(re.sub(r"[^\d.]", "", root.attrib.get("height", "0")) or 0)
        if not (w and h):
            raise ValueError("no viewBox and no size")
        root.set("viewBox", f"0 0 {w:g} {h:g}")
    for attr in ("width", "height", "x", "y", "class", "id", "version", "style", "enable-background", "role"):
        root.attrib.pop(attr, None)
    for el in root.iter():
        for attr in [a for a in el.attrib if local(a) == "space"]:
            del el.attrib[attr]
    markup = ET.tostring(root, encoding="unicode")
    return re.sub(r">\s+<", "><", markup).strip() + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "licenses").mkdir(exist_ok=True)
    rows = []
    for key, (src, path, what) in LOGOS.items():
        meta = SOURCES[src]
        url = meta["url"].format(path)
        (OUT / f"{key}.svg").write_text(sanitize(get(url)), encoding="utf-8", newline="\n")
        rows.append(f"| `{key}.svg` | {what} | [{meta['name']}]({meta['home']}) | {meta['license']} | `{path}` |")
        print(f"{key:24} <- {src}:{path}")
    for src, meta in SOURCES.items():
        (OUT / "licenses" / f"{src}.txt").write_text(get(meta["license_url"]).decode("utf-8"),
                                                     encoding="utf-8", newline="\n")
    (OUT / "SOURCES.md").write_text(
        "# Logo sources\n\n"
        "Generated by `scripts/fetch_logos.py`. Each file is the upstream SVG with scripts, metadata and "
        "external references removed; shapes and colors are unchanged. Where a card needs a different "
        "color on the dark background (monochrome marks), `scripts/build_assets.py` applies it at build time "
        "and leaves these files as published upstream.\n\n"
        "Every logo is a trademark of its owner and appears here only to name the technology. "
        "License texts of the icon collections are in `licenses/`.\n\n"
        "| File | Logo | Collection | License | Upstream path |\n|---|---|---|---|---|\n"
        + "\n".join(rows) + "\n\n"
        "Concepts without an official logo (Power Query, DAX, SQL, HeidiSQL, SeleniumBase, REST APIs, IIS, DNS, "
        "AI Agents, Multi-Agent Systems, Scrum and the Current Focus marks) are drawn as minimal line icons in "
        "`scripts/build_assets.py`.\n",
        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
