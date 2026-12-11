"""Builds the static SVG assets (banner, project cards, footer).

All text is converted to outlines, so the images look identical everywhere.
Dynamic stats are produced separately by stats.py (it runs in GitHub Actions).

Run from the repo root:  python scripts/make_assets.py
"""
import math
import os

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
FONTS = r"C:\Windows\Fonts"
os.makedirs(OUT, exist_ok=True)


class Font:
    def __init__(self, file, idx=0):
        path = os.path.join(FONTS, file)
        self.tt = TTFont(path, fontNumber=idx)
        self.gs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.upem = self.tt["head"].unitsPerEm
        with open(path, "rb") as fh:
            self.font = hb.Font(hb.Face(hb.Blob(fh.read()), idx))
        self.cache = {}

    def shape(self, text):
        if text not in self.cache:
            buf = hb.Buffer()
            buf.add_str(text)
            buf.guess_segment_properties()
            hb.shape(self.font, buf, {"kern": True, "liga": True})
            self.cache[text] = [(i.codepoint, p.x_offset, p.y_offset, p.x_advance) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
        return self.cache[text]

    def width(self, text, size):
        return sum(a for _, _, _, a in self.shape(text)) * size / self.upem

    def d(self, text, size, x=0.0, y=0.0, anchor="l"):
        w = self.width(text, size)
        x -= {"l": 0, "m": w / 2, "r": w}[anchor]
        k = size / self.upem
        out = []
        for gid, xo, yo, adv in self.shape(text):
            pen = SVGPathPen(self.gs, ntos=lambda v: ("%.1f" % v).rstrip("0").rstrip("."))
            self.gs[self.order[gid]].draw(TransformPen(pen, (k, 0, 0, -k, x + xo * k, y - yo * k)))
            c = pen.getCommands()
            if c:
                out.append(c)
            x += adv * k
        return " ".join(out)

    def wrap(self, text, size, maxw, maxlines=3):
        lines, cur = [], ""
        for w in text.split(" "):
            t = (cur + " " + w).strip()
            if cur and self.width(t, size) > maxw:
                lines.append(cur)
                cur = w
            else:
                cur = t
        if cur:
            lines.append(cur)
        return lines[:maxlines]


SEMI = Font("seguisb.ttf")
BOLD = Font("segoeuib.ttf")
BLACK = Font("seguibl.ttf")
REG = Font("segoeui.ttf")
LIGHT = Font("segoeuil.ttf")
MONO = Font("consolab.ttf")


def P(font, text, size, x, y, fill, anchor="l", extra=""):
    return f'<path d="{font.d(text, size, x, y, anchor)}" fill="{fill}" {extra}/>'


def save(name, w, h, body, title, defs=""):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{title}">'
           f"<title>{title}</title><defs>{defs}</defs>{body}</svg>")
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(svg)
    print(f"{name:20s}{len(svg) / 1024:7.1f} KB")


def wave_d(y, amp, period, width, sign=1):
    s = f"M{-period} {y}"
    for _ in range(int(width / period) + 3):
        s += f" q{period / 4} {-amp * sign} {period / 2} 0 t{period / 2} 0"
    return s


# ------------------------------------------------------------------ cards
def illo(kind, c):
    s = f'stroke="{c}" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity=".9"'
    if kind == "flood":
        return (f'<g {s}><rect x="8" y="46" width="20" height="62"/><rect x="34" y="22" width="18" height="86"/><rect x="58" y="58" width="24" height="50"/><rect x="88" y="34" width="18" height="74"/>'
                f'<path d="M0 88q10 -9 20 0t20 0t20 0t20 0t20 0t20 0" stroke-width="2.6"><animate attributeName="d" dur="4s" repeatCount="indefinite" values="M0 88q10 -9 20 0t20 0t20 0t20 0t20 0t20 0;M0 88q10 9 20 0t20 0t20 0t20 0t20 0t20 0;M0 88q10 -9 20 0t20 0t20 0t20 0t20 0t20 0"/></path></g>')
    if kind == "tower":
        return (f'<g {s}><path d="M44 112V40h-8v-10h10v6h8v-6h8v6h8v-6h10v10h-8v72"/><path d="M52 58h24M52 78h24M52 98h24"/><path d="M100 4L84 42h14L80 80" stroke-width="2.6"/><path d="M110 60l10 -6M108 84l14 4"/></g>')
    if kind == "net":
        return (f'<g {s}><path d="M14 90L44 40L84 66L112 22M44 40L58 104L84 66M84 66L116 100"/>'
                + "".join(f'<circle cx="{x}" cy="{y}" r="5" fill="#ffffff"/>' for x, y in [(14, 90), (44, 40), (84, 66), (112, 22), (58, 104), (116, 100)]) + "</g>")
    if kind == "doc":
        return (f'<g {s}><rect x="26" y="10" width="76" height="100" rx="6"/><path d="M40 34h48M40 50h48M40 66h30"/><path d="M76 86l10 10 20 -24" stroke-width="3"/></g>')
    if kind == "sun":
        return (f'<g {s}><circle cx="66" cy="42" r="16"/><path d="M66 10V2M66 82V74M34 42H26M106 42H98M44 20l-6 -6M88 20l6 -6"/><path d="M0 112Q34 78 66 96T130 90" stroke-width="2.6"/></g>')
    if kind == "car":
        return (f'<g {s}><path d="M12 82l10 -26h66l12 26"/><rect x="6" y="82" width="108" height="22" rx="8"/><circle cx="30" cy="106" r="9" fill="#ffffff"/><circle cx="90" cy="106" r="9" fill="#ffffff"/><rect x="44" y="88" width="32" height="12" rx="2"/></g>')
    if kind == "echo":
        return (f'<g {s}><circle cx="62" cy="60" r="9"/><circle cx="62" cy="60" r="26" opacity=".7"/><circle cx="62" cy="60" r="44" opacity=".4"/>'
                f'<animate attributeName="opacity" values=".6;1;.6" dur="3s" repeatCount="indefinite"/></g>')
    if kind == "candle":
        return (f'<g {s}>' + "".join(f'<path d="M{x} {y1}V{y2}"/><rect x="{x - 6}" y="{a}" width="12" height="{b}" fill="#ffffff"/>'
                                      for x, y1, y2, a, b in [(20, 50, 100, 62, 26), (44, 30, 92, 40, 36), (68, 40, 108, 58, 34), (92, 14, 80, 24, 40), (116, 8, 60, 18, 28)]) + "</g>")
    return ""


def card(fname, title, role, desc, tags, accent, kind, live=True, w=440, h=196):
    tw = 256
    out = [f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="14" fill="#ffffff" stroke="#e2e8f0"/>',
           f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="13" fill="url(#glow)"/>',
           f'<rect x="0" y="22" width="5" height="{h - 44}" rx="2.5" fill="{accent}"/>',
           f'<g transform="translate({w - 138} 46)">{illo(kind, accent)}</g>']
    out.append(P(MONO, role, 11, 26, 34, accent))
    tsz = 22 if BOLD.width(title, 22) <= tw + 40 else 19
    out.append(P(BOLD, title, tsz, 26, 62, "#0f172a"))
    y = 62
    for ln in REG.wrap(desc, 13.5, tw, 4):
        y += 21
        out.append(P(REG, ln, 13.5, 26, y + 4, "#475569"))
    x = 26
    for t in tags:
        pw = MONO.width(t, 10.5) + 18
        out.append(f'<rect x="{x}" y="{h - 40}" width="{pw}" height="22" rx="11" fill="#f1f5f9" stroke="#e2e8f0"/>' + P(MONO, t, 10.5, x + 9, h - 25, "#334155"))
        x += pw + 6
    if live:
        out.append(f'<circle cx="{w - 66}" cy="29" r="4" fill="#16a34a"><animate attributeName="opacity" values="1;.25;1" dur="1.8s" repeatCount="indefinite"/></circle>' + P(MONO, "LIVE", 11, w - 56, 33, "#16a34a"))
    defs = f'<linearGradient id="glow" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{accent}" stop-opacity=".10"/><stop offset=".55" stop-color="{accent}" stop-opacity="0"/></linearGradient>'
    save(fname, w, h, "".join(out), f"{title}: {desc}", defs)


# ------------------------------------------------------------------ footer
def footer():
    W, H = 1000, 200
    w1, w2 = wave_d(124, 12, 110, W), wave_d(124, 12, 110, W, -1)
    w3, w4 = wave_d(144, 10, 80, W, -1), wave_d(144, 10, 80, W)
    defs = ('<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#eef2ff"/><stop offset="1" stop-color="#fdf2f8"/></linearGradient>'
            f'<clipPath id="c"><rect width="{W}" height="{H}" rx="18"/></clipPath>')
    link = "github.com/Aarya-Mhatre69"
    lw = MONO.width(link, 14) + 36
    body = (f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="url(#g)"/>'
            f'<path fill="#a78bfa" fill-opacity=".28" d="{w1} V{H} H-110Z"><animate attributeName="d" dur="8s" repeatCount="indefinite" values="{w1} V{H} H-110Z;{w2} V{H} H-110Z;{w1} V{H} H-110Z"/></path>'
            f'<path fill="#f9a8d4" fill-opacity=".35" d="{w3} V{H} H-80Z"><animate attributeName="d" dur="6s" repeatCount="indefinite" values="{w3} V{H} H-80Z;{w4} V{H} H-80Z;{w3} V{H} H-80Z"/></path>'
            + P(BLACK, "Let's build something worth simulating.", 40, W / 2, 70, "#1e1b4b", "m")
            + P(REG, "Open to collaborations in geospatial, civic-tech and ML that shows its work.", 17, W / 2, 104, "#475569", "m")
            + f'<rect x="{W / 2 - lw / 2}" y="140" width="{lw}" height="38" rx="19" fill="#ffffff" stroke="#a78bfa"/>'
            + P(MONO, link, 14, W / 2, 164, "#5b21b6", "m")
            + f'</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="#ddd6fe"/>')
    save("footer.svg", W, H, body, "Let's build something worth simulating. github.com/Aarya-Mhatre69", defs)


# ------------------------------------------------------------------ macOS window
CONS = Font("consola.ttf")
DEVR = Font("Nirmala.ttc", 0)
APPLE = ("M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701")

# token colours: Xcode "Dusk"-like palette on a macOS dark window
K, S, PR, PU, ID = "#ad3da4", "#d12f1b", "#326d74", "#3a3a3c", "#000000"
CODE = [
    [("const ", K), ("aarya", ID), (" = {", PU)],
    [("  base", PR), (": ", PU), ('"Navi Mumbai · Uran coast, India ', S), ("FLAG", None), ('"', S), (",", PU)],
    [("  building", PR), (": [", PU)],
    [('    "3D flood and disaster simulations that run in the browser"', S), (",", PU)],
    [('    "Civic-tech: Maharashtra government documents as checkable data"', S), (",", PU)],
    [('    "ML that shows its evidence instead of asking for trust"', S), (",", PU)],
    [("  ]", PU), (",", PU)],
    [("  exploring", PR), (": [", PU), ('"agents"', S), (", ", PU), ('"MCP servers"', S), (", ", PU), ('"local-first AI"', S), ("]", PU), (",", PU)],
    [("  speaks", PR), (": [", PU), ('"English"', S), (", ", PU), ('"मराठी"', S), (", ", PU), ('"हिन्दी"', S), (", ", PU), ('"TypeScript"', S), (", ", PU), ('"Python"', S), ("]", PU), (",", PU)],
    [("  principle", PR), (": ", PU), ('"if it can be simulated, let people poke at it"', S), (",", PU)],
    [("  fuel", PR), (": ", PU), ('"chai ', S), ("CUP", None), ('"', S), (",", PU)],
    [("};", PU)],
]


def run_font(text):
    return DEVR if any("\u0900" <= ch <= "\u097f" for ch in text) else CONS


def flag(x, y):
    return (f'<g transform="translate({x} {y - 11})"><rect width="19" height="13" rx="2" fill="#fff"/><rect width="19" height="4.4" rx="2" fill="#ff9933"/>'
            f'<path d="M0 8.6h19v2.4a2 2 0 0 1-2 2H2a2 2 0 0 1-2-2z" fill="#138808"/><circle cx="9.5" cy="6.5" r="1.9" fill="none" stroke="#000080" stroke-width=".8"/></g>')


def cup(x, y):
    return (f'<g transform="translate({x} {y - 12})" fill="none" stroke="#e8c9a0" stroke-width="1.6" stroke-linecap="round"><path d="M1 5h12v6a4 4 0 0 1-4 4H5a4 4 0 0 1-4-4z" fill="#8b5a2b" fill-opacity=".55"/>'
            f'<path d="M13 7h1.5a2.5 2.5 0 0 1 0 5H13"/><path d="M4 0c-1 1.4 1 2 0 3.4M8 0c-1 1.4 1 2 0 3.4" stroke="#fff" stroke-opacity=".6" stroke-width="1.2"/></g>')


def dock_icon(x, y, kind):
    g = {"finder": ("#5ac8fa", "#0a84ff"), "compass": ("#64d2ff", "#0a60ff"), "term": ("#3a3a3c", "#0a0a0a"), "mail": ("#6ac4ff", "#1c7cf5"),
         "music": ("#ff6482", "#ff2d55"), "code": ("#4aa8ff", "#0b5ed7"), "notes": ("#ffe26a", "#ffc400")}[kind]
    gid = f"d{kind}"
    s = (f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{g[0]}"/><stop offset="1" stop-color="{g[1]}"/></linearGradient>'
         f'<g transform="translate({x} {y})"><rect width="52" height="52" rx="12" fill="url(#{gid})"/><rect x=".5" y=".5" width="51" height="51" rx="11.5" fill="none" stroke="#fff" stroke-opacity=".25"/>')
    if kind == "finder":
        s += '<path d="M26 4a22 22 0 0 0 0 44z" fill="#fff" fill-opacity=".9"/><path d="M18 18v8M34 18v8M16 36q10 8 20 0" stroke="#0a3d91" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
    elif kind == "compass":
        s += '<circle cx="26" cy="26" r="17" fill="none" stroke="#fff" stroke-width="2.4"/><path d="M26 26l7-12-2 14zM26 26l-7 12 2-14z" fill="#fff"/><path d="M26 26l7-12-2 14z" fill="#ff453a"/>'
    elif kind == "term":
        s += '<path d="M12 18l9 8-9 8" stroke="#30d158" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path d="M26 36h13" stroke="#30d158" stroke-width="3" stroke-linecap="round"/>'
    elif kind == "mail":
        s += '<rect x="9" y="14" width="34" height="24" rx="4" fill="#fff"/><path d="M10 17l16 12 16-12" stroke="#1c7cf5" stroke-width="2.4" fill="none"/>'
    elif kind == "music":
        s += '<path d="M21 36V15l17-4v21" stroke="#fff" stroke-width="3" fill="none" stroke-linejoin="round"/><circle cx="17" cy="37" r="5" fill="#fff"/><circle cx="34" cy="33" r="5" fill="#fff"/>'
    elif kind == "code":
        s += '<path d="M19 16l-9 10 9 10M33 16l9 10-9 10" stroke="#fff" stroke-width="3.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path d="M29 12l-6 28" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/>'
    else:
        s += '<rect x="11" y="9" width="30" height="34" rx="3" fill="#fff"/><path d="M17 20h18M17 27h18M17 34h11" stroke="#d9a400" stroke-width="2.2"/><rect x="11" y="9" width="30" height="7" rx="3" fill="#ffb800"/>'
    return s + "</g>"


def about_mac():
    W, H = 1000, 560
    wx, wy, ww, wh = 40, 56, 920, 398
    lh, y0 = 25, wy + 44 + 34
    out = []
    # wallpaper
    out.append(f'<rect width="{W}" height="{H}" rx="16" fill="url(#wall)"/><ellipse cx="170" cy="120" rx="300" ry="170" fill="url(#b1)"/><ellipse cx="860" cy="470" rx="320" ry="190" fill="url(#b2)"/><ellipse cx="800" cy="60" rx="240" ry="120" fill="url(#b3)"/>')
    # menu bar
    out.append(f'<rect width="{W}" height="28" fill="#ffffff" fill-opacity=".55"/><g transform="translate(16 5) scale(.74)" fill="#1d1d1f"><path d="{APPLE}"/></g>')
    x = 46
    for i, label in enumerate(["Code", "File", "Edit", "View", "Go", "Window", "Help"]):
        f = BOLD if i == 0 else REG
        out.append(P(f, label, 13, x, 19, "#1d1d1f"))
        x += f.width(label, 13) + 20
    out.append(P(REG, "Fri 11 Dec  9:41 AM", 13, W - 16, 19, "#1d1d1f", "r"))
    out.append('<g fill="none" stroke="#1d1d1f" stroke-width="1.5" stroke-linecap="round"><path d="M792 14a8 8 0 0 1 11 0M795 17a4 4 0 0 1 5 0"/><circle cx="797.5" cy="20" r=".8" fill="#1d1d1f"/></g>')
    # window shadow + body
    out.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="12" fill="#000" filter="url(#sh)"/>'
               f'<clipPath id="wc"><rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="12"/></clipPath><g clip-path="url(#wc)">'
               f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" fill="#ffffff"/>'
               f'<rect x="{wx}" y="{wy}" width="{ww}" height="44" fill="url(#tb)"/><rect x="{wx}" y="{wy + 43}" width="{ww}" height="1" fill="#000" fill-opacity=".16"/>'
               f'<rect x="{wx}" y="{wy + 44}" width="52" height="{wh - 44 - 26}" fill="#f5f5f7"/>')
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        out.append(f'<circle cx="{wx + 22 + i * 20}" cy="{wy + 22}" r="6.5" fill="{c}"/><circle cx="{wx + 22 + i * 20}" cy="{wy + 22}" r="6.5" fill="none" stroke="#000" stroke-opacity=".2"/>')
    # title with file icon
    title = "aarya.ts"
    tw = SEMI.width(title, 13.5)
    tx = wx + ww / 2 - (tw + 22 + SEMI.width("  —  Aarya-Mhatre69", 13.5)) / 2
    out.append(f'<g transform="translate({tx} {wy + 14})"><path d="M2 0h9l5 5v13H2z" fill="#3b82f6"/><path d="M11 0v5h5" fill="#93c5fd"/></g>')
    out.append(P(SEMI, title, 13.5, tx + 22, wy + 27, "#3a3a3c") + P(REG, "  —  Aarya-Mhatre69", 13.5, tx + 22 + tw, wy + 27, "#8e8e93"))
    # current-line highlight (line 11)
    out.append(f'<rect x="{wx + 52}" y="{y0 + 10 * lh - 17}" width="{ww - 52}" height="{lh}" fill="#0a84ff" fill-opacity=".08"/>')
    cw = CONS.width("M", 15)
    for i, line in enumerate(CODE):
        y = y0 + i * lh
        out.append(P(CONS, str(i + 1), 13, wx + 40, y, "#a1a1a6" if i != 10 else "#3a3a3c", "r"))
        x = wx + 72
        for text, col in line:
            if col is None:
                out.append(flag(x, y) if text == "FLAG" else cup(x, y))
                x += 22
                continue
            f = run_font(text)
            out.append(P(f, text, 15, x, y, col))
            x += f.width(text, 15)
        if i == len(CODE) - 1:
            out.append(f'<rect x="{x + 2}" y="{y - 15}" width="2" height="19" fill="#0a84ff"><animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1.1s" repeatCount="indefinite"/></rect>')
    # status bar
    sy = wy + wh - 26
    out.append(f'<rect x="{wx}" y="{sy}" width="{ww}" height="26" fill="#f2f2f4"/><rect x="{wx}" y="{sy}" width="{ww}" height="1" fill="#000" fill-opacity=".12"/>')
    out.append('<circle cx="%d" cy="%d" r="4" fill="#30d158"/>' % (wx + 18, sy + 13) + P(REG, "Ready", 12, wx + 30, sy + 17, "#6e6e73"))
    out.append(P(REG, "Ln 12, Col 3     Spaces: 2     UTF-8     LF     TypeScript", 12, wx + ww - 16, sy + 17, "#6e6e73", "r") + "</g>")
    out.append(f'<rect x="{wx + .5}" y="{wy + .5}" width="{ww - 1}" height="{wh - 1}" rx="12" fill="none" stroke="#000" stroke-opacity=".14"/>')
    # dock
    icons = ["finder", "compass", "mail", "music", "notes", "code", "term"]
    dw = len(icons) * 62 + 14
    dx, dy = W / 2 - dw / 2, 478
    out.append(f'<rect x="{dx}" y="{dy}" width="{dw}" height="68" rx="20" fill="#fff" fill-opacity=".5" stroke="#fff" stroke-opacity=".9"/>')
    for i, k in enumerate(icons):
        out.append(dock_icon(dx + 14 + i * 62, dy + 8, k))
        if k in ("code", "term"):
            out.append(f'<circle cx="{dx + 14 + i * 62 + 26}" cy="{dy + 63}" r="2" fill="#1d1d1f" fill-opacity=".6"/>')
    defs = ('<linearGradient id="wall" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fde7c8"/><stop offset=".5" stop-color="#f5c6ec"/><stop offset="1" stop-color="#b9d5ff"/></linearGradient>'
            '<radialGradient id="b1"><stop offset="0" stop-color="#7dd3fc" stop-opacity=".65"/><stop offset="1" stop-color="#22d3ee" stop-opacity="0"/></radialGradient>'
            '<radialGradient id="b2"><stop offset="0" stop-color="#fda4af" stop-opacity=".7"/><stop offset="1" stop-color="#fb7185" stop-opacity="0"/></radialGradient>'
            '<radialGradient id="b3"><stop offset="0" stop-color="#fde047" stop-opacity=".45"/><stop offset="1" stop-color="#fde047" stop-opacity="0"/></radialGradient>'
            '<linearGradient id="tb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6f6f8"/><stop offset="1" stop-color="#e3e3e7"/></linearGradient>'
            '<filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="22" stdDeviation="22" flood-color="#000" flood-opacity=".28"/></filter>'
            f'<clipPath id="r"><rect width="{W}" height="{H}" rx="16"/></clipPath>')
    body = '<g clip-path="url(#r)">' + "".join(out) + "</g>"
    save("about-mac.svg", W, H, body, "A macOS window showing aarya.ts: Aarya's base in Navi Mumbai, what they are building and exploring, the languages they speak, their principle and their fuel, chai.", defs)


if __name__ == "__main__":
    card("card_flood.svg", "CityFloodSimulation", "SIMULATION", "A 3D twin of Navi Mumbai that floods for real. 22k buildings, real terrain, GPU shallow-water rain, all in the browser.", ["TypeScript", "Three.js", "WebGL"], "#0891b2", "flood")
    card("card_aftershock.svg", "AfterShock", "GAME  ·  3D", "Build a procedural coastal city, break it with 18 disasters, then defend it.", ["TypeScript", "Three.js", "MIT"], "#db2777", "tower")
    card("card_floodsense.svg", "Flood-sense", "MACHINE LEARNING", "Neural surrogate for the EPA SWMM drainage model. Per-manhole flood forecasts in a fraction of a second.", ["Python", "FastAPI", "React"], "#059669", "net")
    card("card_nirnay.svg", "Nirnay + indic-normalize", "CIVIC TECH  ·  NLP", "Reads Maharashtra Government Resolutions into checkable data, on a Hindi, Marathi and English text toolkit.", ["Python", "NLP", "Marathi"], "#d97706", "doc")
    card("card_kinara.svg", "Kinara", "3D  ·  OPEN MAP DATA", "A calm, living 3D day on the Uran coast, rebuilt from open map data.", ["JavaScript", "OSM", "AGPL-3.0"], "#7c3aed", "sun")
    card("card_roadsentinel.svg", "RoadSentinel", "COMPUTER VISION", "Indian number-plate recognition from traffic video: tracking, counting and multi-frame plate voting. Offline, on CPU.", ["Python", "ONNX", "Apache-2.0"], "#ea580c", "car", live=False)
    card("card_echo.svg", "Echo", "LOCAL-FIRST AI", "A private voice assistant with a persistent memory you can literally watch grow in 3D.", ["TypeScript", "voice", "local-first"], "#2563eb", "echo", live=False)
    card("card_markets.svg", "india-markets-mcp", "MCP SERVER", "NSE and BSE as an MCP server: quotes, transparent technical signals and valuation. No API key.", ["Python", "MCP", "MIT"], "#16a34a", "candle", live=False)
    footer()
    about_mac()
