"""Generate the profile activity card (stats.svg) from public GitHub data.

Usage:  python scripts/build_stats.py --user brunocmg99 --out dist

With GITHUB_TOKEN set (GitHub Actions) the contribution calendar comes from the
GraphQL API; without it, from the public contributions page, which is enough
for a local preview. Languages come from the REST API. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from svgkit import PALETTE as P, SANS, Doc, f, svg_doc, text  # noqa: E402

API = "https://api.github.com"
LANG_COLORS = [P["lilac"], P["violet"], "#6E40C9", "#553098", "#3D2470", P["steel"]]


# ------------------------------------------------------------------ fetch ---

def _get(url: str, token: str | None, data: bytes | None = None) -> bytes:
    headers = {"User-Agent": "profile-stats-generator", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def parse_contributions_html(html: str) -> dict[date, int]:
    """Parse the public contributions calendar (cells + tooltips)."""
    tips = {m.group(1): m.group(2) for m in re.finditer(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', html)}
    days: dict[date, int] = {}
    for cell in re.finditer(r"<td\b[^>]*>", html):
        tag = cell.group(0)
        d = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        i = re.search(r'\bid="([^"]+)"', tag)
        if not d or not i:
            continue
        label = tips.get(i.group(1), "")
        n = re.match(r"\s*(\d[\d,]*) contribution", label)
        days[date.fromisoformat(d.group(1))] = int(n.group(1).replace(",", "")) if n else 0
    return days


GRAPHQL = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""


def fetch_calendar(user: str, token: str | None, today: date) -> dict[date, int]:
    created = json.loads(_get(f"{API}/users/{user}", token))["created_at"][:4]
    days: dict[date, int] = {}
    for year in range(int(created), today.year + 1):
        if token:
            body = json.dumps({"query": GRAPHQL, "variables": {
                "login": user, "from": f"{year}-01-01T00:00:00Z", "to": f"{year}-12-31T23:59:59Z"}}).encode()
            data = json.loads(_get(f"{API}/graphql", token, body))
            if data.get("errors"):
                raise RuntimeError(data["errors"])
            weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
            for week in weeks:
                for day in week["contributionDays"]:
                    days[date.fromisoformat(day["date"])] = day["contributionCount"]
        else:
            url = f"https://github.com/users/{user}/contributions?from={year}-01-01&to={year}-12-31"
            days.update(parse_contributions_html(_get(url, None).decode("utf-8")))
    return {d: c for d, c in days.items() if d <= today}


def fetch_repos(user: str, token: str | None) -> list[dict]:
    repos = json.loads(_get(f"{API}/users/{user}/repos?per_page=100&type=owner", token))
    out = []
    for r in repos:
        langs = {} if r["fork"] else json.loads(_get(r["languages_url"], token))
        out.append({"name": r["name"], "fork": r["fork"], "languages": langs})
    return out


# ---------------------------------------------------------------- metrics ---

def current_streak(days: dict[date, int], today: date) -> int:
    """Consecutive active days ending today; an empty today does not break it."""
    d = today if days.get(today, 0) > 0 else today - timedelta(days=1)
    n = 0
    while days.get(d, 0) > 0:
        n += 1
        d -= timedelta(days=1)
    return n


def longest_streak(days: dict[date, int]) -> int:
    best = run = 0
    prev = None
    for d in sorted(x for x, c in days.items() if c > 0):
        run = run + 1 if prev and d - prev == timedelta(days=1) else 1
        best = max(best, run)
        prev = d
    return best


def year_totals(days: dict[date, int], today: date) -> tuple[int, int]:
    """(contributions, active days) over the last 365 days including today."""
    start = today - timedelta(days=364)
    window = [c for d, c in days.items() if start <= d <= today]
    return sum(window), sum(1 for c in window if c > 0)


def weekly_series(days: dict[date, int], today: date, weeks: int = 52) -> list[int]:
    """Contribution sums of consecutive 7-day blocks, oldest first, ending today."""
    out = []
    for w in range(weeks - 1, -1, -1):
        end = today - timedelta(days=7 * w)
        out.append(sum(days.get(end - timedelta(days=i), 0) for i in range(7)))
    return out


def aggregate_languages(repos: list[dict], exclude: set[str], top: int = 5) -> list[tuple[str, float]]:
    totals: dict[str, int] = {}
    for r in repos:
        if r["fork"] or r["name"] in exclude:
            continue
        for lang, size in r["languages"].items():
            totals[lang] = totals.get(lang, 0) + size
    grand = sum(totals.values())
    if not grand:
        return []
    ranked = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))
    result = [(name, size / grand) for name, size in ranked[:top]]
    rest = sum(size for _, size in ranked[top:])
    if rest:
        result.append(("Other", rest / grand))
    return result


# ----------------------------------------------------------------- render ---

def render_card(metrics: dict, languages: list[tuple[str, float]], updated: date) -> str:
    W = 900
    H = 360 if languages else 290
    doc = Doc("st")
    glow, bars = doc.uid("glow"), doc.uid("bars")
    doc.defs += [
        f'<radialGradient id="{glow}" cx="{W}" cy="0" r="520" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{P["violet"]}" stop-opacity="0.18"/>'
        f'<stop offset="1" stop-color="{P["violet"]}" stop-opacity="0"/></radialGradient>',
        f'<linearGradient id="{bars}" x1="0" x2="0" y1="1" y2="0"><stop offset="0" stop-color="{P["violet"]}"/>'
        f'<stop offset="1" stop-color="{P["lilac"]}"/></linearGradient>',
    ]
    out = [f'<rect width="{W}" height="{H}" rx="16" fill="{P["night"]}"/>',
           f'<rect width="{W}" height="{H}" rx="16" fill="url(#{glow})"/>',
           f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="15.5" fill="none" '
           f'stroke="#F0F6FC" stroke-opacity="0.08"/>',
           text(32, 44, "Activity", 17, P["paper"], weight=600),
           text(W - 32, 44, f"Updated {updated:%b} {updated.day}, {updated.year}", 13, P["steel"], anchor="end")]

    cols = [(metrics["total"], "Contributions, last 12 months"),
            (metrics["current"], "Current streak, in days"),
            (metrics["longest"], "Longest streak, in days"),
            (metrics["active"], "Active days, last 12 months")]
    for i, (value, label) in enumerate(cols):
        x = 32 + i * 216
        out.append(doc.display(f"{value:,}".replace(",", " "), x, 78, 34, P["paper"], tracking=0.12))
        out.append(text(x, 136, label, 13, P["steel"]))

    out.append(text(32, 186, "Weekly contributions, last 52 weeks", 13, P["steel"]))
    weeks = metrics["weeks"]
    peak = max(weeks) or 1
    base, span, pitch = 262, 52, (W - 64) / len(weeks)
    for i, n in enumerate(weeks):
        x = 32 + i * pitch
        if n:
            h = max(3, span * n / peak)
            out.append(f'<rect x="{f(x)}" y="{f(base - h)}" width="{f(pitch - 6)}" height="{f(h)}" rx="2" '
                       f'fill="url(#{bars})"/>')
        else:
            out.append(f'<circle cx="{f(x + (pitch - 6) / 2)}" cy="{base - 1.5}" r="1.5" fill="{P["steel"]}" '
                       f'fill-opacity="0.35"/>')

    if languages:
        out.append(text(32, 300, "Languages in public repositories", 13, P["steel"]))
        x, bar_w = 32.0, W - 64
        clip = doc.uid("lang")
        doc.defs.append(f'<clipPath id="{clip}"><rect x="32" y="312" width="{bar_w}" height="8" rx="4"/></clipPath>')
        segs, legend, lx = [], [], 32.0
        for i, (name, share) in enumerate(languages):
            color = LANG_COLORS[min(i, len(LANG_COLORS) - 1)]
            segs.append(f'<rect x="{f(x)}" y="312" width="{f(bar_w * share)}" height="8" fill="{color}"/>')
            x += bar_w * share
            legend.append(f'<circle cx="{f(lx + 4)}" cy="341" r="4" fill="{color}"/>')
            label = f"{name} {share * 100:.1f}%"
            legend.append(text(lx + 14, 345.5, label, 13, P["paper"]))
            lx += 14 + len(label) * 7.4 + 22
        out.append(f'<g clip-path="url(#{clip})">{"".join(segs)}</g>{"".join(legend)}')

    title = (f"Activity: {metrics['total']} contributions in the last 12 months, current streak "
             f"{metrics['current']} days, longest streak {metrics['longest']} days")
    return svg_doc(W, H, "".join(out), title, doc.defs)


# -------------------------------------------------------------------- cli ---

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--user", required=True)
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or None
    today = datetime.now(timezone.utc).date()
    days = fetch_calendar(args.user, token, today)
    total, active = year_totals(days, today)
    metrics = {"total": total, "active": active, "current": current_streak(days, today),
               "longest": longest_streak(days), "weeks": weekly_series(days, today)}
    languages = aggregate_languages(fetch_repos(args.user, token), exclude={args.user})

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "stats.svg").write_text(render_card(metrics, languages, today), encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in metrics.items() if k != "weeks"} | {"languages": languages}))


if __name__ == "__main__":
    main()
