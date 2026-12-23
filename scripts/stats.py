"""Generates assets/stats.svg, assets/langs.svg and assets/activity.svg (an
isometric 3D contribution chart) from the GitHub GraphQL API. Standard library
only, so it runs anywhere, GitHub Actions included.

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
SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'Cascadia Code', Consolas, 'SFMono-Regular', Menlo, monospace"

THEMES = {
    "light": dict(suf="", BG="#ffffff", BORDER="#d0d7de", HEAD="#f6f8fa", INK="#1f2328", MUTED="#656d76", FAINT="#8c959f", GREEN_TXT="#1e6823", WHITE="#ffffff",
                  RAMP=["#ebedf0", "#d6e685", "#8cc665", "#44a340", "#1e6823"], A1="#6d28d9", A2="#0e7490",
                  NUM=["#0e7490", "#6d28d9", "#15803d", "#be185d", "#b45309", "#1d4ed8"], GLOW=".10", EDGE=0.6),
    "dark": dict(suf="-dark", BG="#231f1d", BORDER="#3a3430", HEAD="#2c2724", INK="#f5f5ea", MUTED="#b8b2a7", FAINT="#8a847a", GREEN_TXT="#a9d6a0", WHITE="#231f1d",
                 RAMP=["#322d2a", "#35523a", "#4c7a50", "#79a96d", "#b6dc8a"], A1="#e0a55c", A2="#8ec5e6",
                 NUM=["#8ec5e6", "#e0a55c", "#a9d6a0", "#e58f7b", "#e8d08a", "#a0bbce"], GLOW=".14", EDGE=0.5),
}
BG = BORDER = HEAD = INK = MUTED = FAINT = GREEN_TXT = RAMP = None
SUF = ""
TH = THEMES["light"]


def set_theme(name):
    global BG, BORDER, HEAD, INK, MUTED, FAINT, GREEN_TXT, RAMP, SUF, TH
    TH = THEMES[name]
    BG, BORDER, HEAD, INK, MUTED, FAINT, GREEN_TXT, RAMP, SUF = (TH[k] for k in ("BG", "BORDER", "HEAD", "INK", "MUTED", "FAINT", "GREEN_TXT", "RAMP", "suf"))


set_theme("light")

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
    with open(os.path.join(OUT, name.replace(".svg", SUF + ".svg")), "w", encoding="utf-8") as fh:
        fh.write(svg)


def frame(w, h, accent):
    return (f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{accent}" stop-opacity="{TH['GLOW']}"/><stop offset=".55" stop-color="{accent}" stop-opacity="0"/></linearGradient></defs>'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="14" fill="{BG}" stroke="{BORDER}"/><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="13" fill="url(#g)"/>')


def fmt(n):
    return f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def stats_svg(u):
    cc = u["contributionsCollection"]
    repos = u["repositories"]
    items = [
        (cc["contributionCalendar"]["totalContributions"], "contributions, last year", TH["NUM"][0]),
        (repos["totalCount"], "public repositories", TH["NUM"][1]),
        (cc["totalCommitContributions"], "commits", TH["NUM"][2]),
        (cc["totalPullRequestContributions"], "pull requests", TH["NUM"][3]),
        (cc["totalIssueContributions"], "issues opened", TH["NUM"][4]),
        (u["followers"]["totalCount"], "followers", TH["NUM"][5]),
    ]
    w, h = 440, 196
    b = [frame(w, h, TH["A1"]), f'<text x="24" y="34" font-family="{MONO}" font-size="11" font-weight="700" fill="{TH["A1"]}" letter-spacing="1">GITHUB AT A GLANCE</text>']
    for i, (n, label, c) in enumerate(items):
        x, y = 24 + (i % 3) * 138, 78 + (i // 3) * 58
        b.append(f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="30" font-weight="800" fill="{c}">{fmt(n)}</text>'
                 f'<text x="{x}" y="{y + 20}" font-family="{SANS}" font-size="11.5" fill="{MUTED}">{label}</text>')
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
        top.append(("Other", [rest, FAINT]))
    w, h = 440, 196
    b = [frame(w, h, TH["A2"]), f'<text x="24" y="34" font-family="{MONO}" font-size="11" font-weight="700" fill="{TH["A2"]}" letter-spacing="1">MOST USED LANGUAGES</text>',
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
                 f'<text x="{cx + 18}" y="{cy}" font-family="{SANS}" font-size="13" fill="{INK}">{html.escape(name)}</text>'
                 f'<text x="{cx + 150}" y="{cy}" font-family="{MONO}" font-size="12" fill="{MUTED}" text-anchor="end">{100 * size / total:.1f}%</text>')
    write("langs.svg", w, h, "".join(b), "Most used languages for " + LOGIN)


# ---------------------------------------------------------------- isometric chart
def shade(hexcol, k):
    if TH["suf"]:  # dark: darken the sides a little less so they stay readable
        k = 1 - (1 - k) * 0.8
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r * k), int(g * k), int(b * k))


def day_label(d):
    return f"{d.strftime('%b')} {d.day}"


def streaks(days):
    best, best_rng, run, start = 0, None, 0, None
    for i, (d, c) in enumerate(days):
        if c > 0:
            if run == 0:
                start = d
            run += 1
            if run > best:
                best, best_rng = run, (start, d)
        else:
            run = 0
    i = len(days) - 1
    if i >= 0 and days[i][1] == 0:
        i -= 1
    cur, cur_end = 0, None
    if i >= 0 and days[i][1] > 0:
        cur_end = days[i][0]
    while i >= 0 and days[i][1] > 0:
        cur += 1
        cur_start = days[i][0]
        i -= 1
    cur_rng = (cur_start, cur_end) if cur else None
    return best, best_rng, cur, cur_rng


def activity_svg(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"]) for wk in weeks for d in wk["contributionDays"]]
    days.sort()
    mx = max(c for _, c in days) or 1
    busiest = max(days, key=lambda t: t[1])
    best, best_rng, cur, cur_rng = streaks(days)

    w, h = 1000, 450
    A, B = (11.6, 4.3), (-7.6, 6.1)       # screen vectors for one week step and one weekday step
    ox, oy = 96, 118

    def pt(u_, v_, lift=0.0):
        return (ox + u_ * A[0] + v_ * B[0], oy + u_ * A[1] + v_ * B[1] - lift)

    def poly(points, fill, stroke="none"):
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width=".5" stroke-linejoin="round"/>'

    cells = []
    for wi, wk in enumerate(weeks):
        for d in wk["contributionDays"]:
            date = dt.date.fromisoformat(d["date"])
            v_ = (date.weekday() + 1) % 7
            cells.append((wi + v_, wi, v_, d["contributionCount"], d["date"]))
    cells.sort()

    shapes = []
    for _, wi, v_, c, dstr in cells:
        c0, c1, c2, c3 = pt(wi, v_), pt(wi + 1, v_), pt(wi + 1, v_ + 1), pt(wi, v_ + 1)
        if c == 0:
            shapes.append(poly([c0, c1, c2, c3], RAMP[0], BG))
            continue
        lvl = min(4, 1 + int(3 * (c - 1) / max(mx - 1, 1)))
        hgt = 4 + 70 * (c / mx) ** 0.85
        top = [pt(wi, v_, hgt), pt(wi + 1, v_, hgt), pt(wi + 1, v_ + 1, hgt), pt(wi, v_ + 1, hgt)]
        col = RAMP[lvl]
        shapes.append(f"<g><title>{dstr}: {c}</title>"
                      + poly([c3, c2, top[2], top[3]], shade(col, .86), shade(col, .7))
                      + poly([c2, c1, top[1], top[2]], shade(col, .72), shade(col, .6))
                      + poly(top, col, shade(col, .85)) + "</g>")

    def t(x, y, s, size=12, fill=MUTED, weight="400", anchor="start", font=SANS):
        return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{html.escape(str(s))}</text>'

    rng_total = f"{days[0][0].strftime('%b')} {days[0][0].day}, {days[0][0].year} — {days[-1][0].strftime('%b')} {days[-1][0].day}, {days[-1][0].year}"
    total = cal["totalContributions"]
    b = [f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="{BG}" stroke="{BORDER}"/>',
         f'<path d="M.5 10.5a10 10 0 0 1 10-10h{w - 21}a10 10 0 0 1 10 10V44H.5z" fill="{HEAD}"/><rect x=".5" y="44" width="{w - 1}" height="1" fill="{BORDER}"/>',
         t(18, 29, f"{total:,} contributions in the last year", 15, INK, "600"),
         "".join(shapes)]
    # right-hand stats
    sx = 690
    b.append(t(sx, 82, "1 year total", 12.5, MUTED))
    b.append(t(sx, 128, f"{total:,}", 50, GREEN_TXT, "800"))
    nx = sx + len(f"{total:,}") * 28 + 14
    b.append(t(nx, 108, "contributions", 15, INK, "500"))
    b.append(t(nx, 126, rng_total, 11.5, FAINT))
    b.append(t(sx, 176, "Busiest day", 12.5, MUTED))
    b.append(t(sx, 222, f"{busiest[1]}", 50, GREEN_TXT, "800"))
    nx2 = sx + len(str(busiest[1])) * 28 + 14
    b.append(t(nx2, 202, "contributions", 15, INK, "500"))
    b.append(t(nx2, 220, day_label(busiest[0]), 11.5, FAINT))
    # bottom-left streaks
    b.append(t(24, 330, "Longest streak", 12.5, MUTED))
    b.append(t(24, 376, f"{best}", 50, GREEN_TXT, "800"))
    b.append(t(24 + len(str(best)) * 28 + 12, 376, "day" if best == 1 else "days", 15, INK, "500"))
    if best_rng:
        b.append(t(24, 396, f"{day_label(best_rng[0])} — {day_label(best_rng[1])}", 11.5, FAINT))
    b.append(t(250, 330, "Current streak", 12.5, MUTED))
    b.append(t(250, 376, f"{cur}", 50, GREEN_TXT, "800"))
    b.append(t(250 + len(str(cur)) * 28 + 12, 376, "day" if cur == 1 else "days", 15, INK, "500"))
    if cur_rng:
        b.append(t(250, 396, f"{day_label(cur_rng[0])} — {day_label(cur_rng[1])}", 11.5, FAINT))
    # legend
    lx = w - 24 - 5 * 18 - 80
    b.append(t(lx - 8, h - 16, "Less", 11, FAINT, anchor="end"))
    for i, c in enumerate(RAMP):
        b.append(f'<rect x="{lx + i * 18}" y="{h - 27}" width="13" height="13" rx="2.5" fill="{c}"/>')
    b.append(t(lx + 5 * 18 + 4, h - 16, "More", 11, FAINT))
    write("activity.svg", w, h, "".join(b), f"{total} contributions in the last year, shown as an isometric 3D chart. Busiest day {busiest[1]}, longest streak {best} days, current streak {cur} days.")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    user = fetch()
    for theme in ("light", "dark"):
        set_theme(theme)
        stats_svg(user)
        langs_svg(user)
        activity_svg(user)
    print("wrote stats, langs and activity (light + dark) for", LOGIN)
