"""Generates assets/stats.svg, assets/langs.svg and assets/activity.svg from the
GitHub GraphQL API. Standard library only, so it runs anywhere (GitHub Actions
included).

Token: GITHUB_TOKEN env var, or the `gh` CLI if you are signed in locally.
Run from the repo root:  python scripts/stats.py
"""
import datetime as dt
import html
import json
import os
import subprocess
import sys
import urllib.request

LOGIN = os.environ.get("PROFILE_LOGIN", "Aarya-Mhatre69")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"
MONO = "'Cascadia Code', Consolas, 'SFMono-Regular', Menlo, monospace"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100, privacy: PUBLIC) {
      totalCount
      nodes { stargazerCount languages(first: 8, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
    }
  }
}
"""


def token():
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if t:
        return t
    try:
        return subprocess.check_output(["gh", "auth", "token"], text=True).strip()
    except Exception:
        sys.exit("No token: set GITHUB_TOKEN or sign in with the gh CLI.")


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token()}", "Content-Type": "application/json", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(json.dumps(data["errors"]))
    return data["data"]["user"]


def write(name, w, h, body, title):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(title)}">'
           f"<title>{html.escape(title)}</title>{body}</svg>")
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(svg)


def card_frame(w, h, accent="#8b5cf6"):
    return (f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{accent}" stop-opacity=".12"/><stop offset=".5" stop-color="{accent}" stop-opacity="0"/></linearGradient></defs>'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="14" fill="#0f1224" stroke="#272b4d"/><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="13" fill="url(#g)"/>')


def fmt(n):
    return f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def stats_svg(u):
    cc = u["contributionsCollection"]
    repos = u["repositories"]
    stars = sum(n["stargazerCount"] for n in repos["nodes"])
    items = [
        (cc["contributionCalendar"]["totalContributions"], "contributions, last year", "#22d3ee"),
        (repos["totalCount"], "public repositories", "#a78bfa"),
        (cc["totalCommitContributions"], "commits", "#34d399"),
        (cc["totalPullRequestContributions"], "pull requests", "#f472b6"),
        (cc["totalIssueContributions"], "issues opened", "#fbbf24"),
        (u["followers"]["totalCount"], "followers", "#60a5fa"),
    ]
    w, h = 440, 196
    b = [card_frame(w, h), f'<text x="24" y="34" font-family="{MONO}" font-size="11" font-weight="700" fill="#8b5cf6" letter-spacing="1">GITHUB AT A GLANCE</text>']
    for i, (n, label, c) in enumerate(items):
        x, y = 24 + (i % 3) * 138, 76 + (i // 3) * 58
        b.append(f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="30" font-weight="800" fill="{c}">{fmt(n)}</text>'
                 f'<text x="{x}" y="{y + 20}" font-family="{SANS}" font-size="11.5" fill="#8f98c9">{label}</text>')
    write("stats.svg", w, h, "".join(b), "GitHub stats for " + LOGIN)


def langs_svg(u):
    tot = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            n = e["node"]
            t = tot.setdefault(n["name"], [0, n["color"] or "#8b93c9"])
            t[0] += e["size"]
    ranked = sorted(tot.items(), key=lambda kv: -kv[1][0])
    top = ranked[:6]
    rest = sum(v[0] for _, v in ranked[6:])
    total = sum(v[0] for _, v in ranked) or 1
    if rest:
        top.append(("Other", [rest, "#4b5280"]))
    w, h = 440, 196
    b = [card_frame(w, h, "#22d3ee"), f'<text x="24" y="34" font-family="{MONO}" font-size="11" font-weight="700" fill="#22d3ee" letter-spacing="1">MOST USED LANGUAGES</text>',
         '<clipPath id="bar"><rect x="24" y="48" width="392" height="12" rx="6"/></clipPath><g clip-path="url(#bar)">']
    x = 24.0
    for name, (size, color) in top:
        seg = 392 * size / total
        b.append(f'<rect x="{x:.1f}" y="48" width="{seg + .5:.1f}" height="12" fill="{color}"/>')
        x += seg
    b.append("</g>")
    for i, (name, (size, color)) in enumerate(top):
        cx, cy = 24 + (i % 2) * 200, 92 + (i // 2) * 26
        b.append(f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{color}"/>'
                 f'<text x="{cx + 18}" y="{cy}" font-family="{SANS}" font-size="13" fill="#e4e7ff">{html.escape(name)}</text>'
                 f'<text x="{cx + 150}" y="{cy}" font-family="{MONO}" font-size="12" fill="#8f98c9" text-anchor="end">{100 * size / total:.1f}%</text>')
    write("langs.svg", w, h, "".join(b), "Most used languages for " + LOGIN)


def activity_svg(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    w, h = 1000, 200
    cell, gap, x0, y0 = 14, 3, 56, 62
    mx = max((d["contributionCount"] for wk in weeks for d in wk["contributionDays"]), default=1) or 1
    ramp = ["#161a35", "#3b2f8a", "#6d3fd6", "#a855f7", "#e879f9"]
    b = [card_frame(w, h), f'<text x="24" y="34" font-family="{MONO}" font-size="11" font-weight="700" fill="#e879f9" letter-spacing="1">CONTRIBUTION ACTIVITY</text>',
         f'<text x="{w - 24}" y="34" font-family="{SANS}" font-size="13" fill="#c7d2fe" text-anchor="end">{cal["totalContributions"]} contributions in the last year</text>']
    for i, name in enumerate(["Mon", "Wed", "Fri"]):
        b.append(f'<text x="24" y="{y0 + (1 + i * 2) * (cell + gap) + 11}" font-family="{MONO}" font-size="10" fill="#6b73a8">{name}</text>')
    last_month = None
    for wi, wk in enumerate(weeks):
        for d in wk["contributionDays"]:
            date = dt.date.fromisoformat(d["date"])
            c = d["contributionCount"]
            lvl = 0 if c == 0 else min(4, 1 + int(3 * (c - 1) / max(mx - 1, 1)))
            b.append(f'<rect x="{x0 + wi * (cell + gap)}" y="{y0 + date.weekday() * 0 + ((date.weekday() + 1) % 7) * (cell + gap)}" width="{cell}" height="{cell}" rx="3" fill="{ramp[lvl]}"><title>{d["date"]}: {c}</title></rect>')
        first = dt.date.fromisoformat(wk["contributionDays"][0]["date"])
        if first.month != last_month and wi < len(weeks) - 2:
            b.append(f'<text x="{x0 + wi * (cell + gap)}" y="{y0 - 10}" font-family="{MONO}" font-size="10" fill="#6b73a8">{first.strftime("%b")}</text>')
            last_month = first.month
    lx = w - 24 - 5 * 17 - 70
    b.append(f'<text x="{lx - 8}" y="{h - 14}" font-family="{MONO}" font-size="10" fill="#6b73a8" text-anchor="end">less</text>')
    for i, c in enumerate(ramp):
        b.append(f'<rect x="{lx + i * 17}" y="{h - 25}" width="13" height="13" rx="3" fill="{c}"/>')
    b.append(f'<text x="{lx + 5 * 17 + 4}" y="{h - 14}" font-family="{MONO}" font-size="10" fill="#6b73a8">more</text>')
    write("activity.svg", w, h, "".join(b), f"Contribution activity for {LOGIN}")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    user = fetch()
    stats_svg(user)
    langs_svg(user)
    activity_svg(user)
    print("wrote stats.svg, langs.svg, activity.svg for", LOGIN)
