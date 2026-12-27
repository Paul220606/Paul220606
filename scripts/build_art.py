"""Builds the profile images in assets/: header, experience, project cards and tech stack, light and dark.

Text is drawn as paths (Hanken Grotesk), so the images look identical on every machine:
an SVG shown as an image on GitHub can't load web fonts.

    pip install fonttools brotli
    python scripts/build_art.py --fonts ../portfolio-web/assets/fonts --icons ../portfolio-web/assets/js/icons.js
"""
import argparse, json, os, re
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ap = argparse.ArgumentParser()
ap.add_argument("--fonts", default="../portfolio-web/assets/fonts")
ap.add_argument("--icons", default="../portfolio-web/assets/js/icons.js")
ap.add_argument("--out", default="assets")
A = ap.parse_args()
os.makedirs(A.out, exist_ok=True)

# ------------------------------------------------------------------ text as paths
class Face:
    def __init__(self, weight):
        self.fonts = []
        for f in ["hanken-grotesk-latin-wght-normal.woff2", "hanken-grotesk-vietnamese-wght-normal.woff2"]:
            t = instantiateVariableFont(TTFont(os.path.join(A.fonts, f)), {"wght": weight})
            self.fonts.append((t.getBestCmap(), t.getGlyphSet(), t["hmtx"], t["head"].unitsPerEm))

    def _g(self, ch):
        for f in self.fonts:
            if ord(ch) in f[0]:
                return f, f[0][ord(ch)]
        return self.fonts[0], self.fonts[0][0][ord("?")]

    def width(self, s, size):
        return sum(f[2][n][0] * size / f[3] for f, n in map(self._g, s))

    def text(self, s, x, y, size, fill, anchor="start"):
        if anchor == "end": x -= self.width(s, size)
        if anchor == "middle": x -= self.width(s, size) / 2
        out = []
        for ch in s:
            (cmap, gs, hmtx, upm), n = self._g(ch)
            k = size / upm
            pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
            gs[n].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
            out.append(pen.getCommands())
            x += hmtx[n][0] * k
        return f'<path d="{" ".join(c for c in out if c)}" fill="{fill}"/>'

    def wrap(self, s, max_w, size):
        lines, cur = [], ""
        for w in s.split():
            t = (cur + " " + w).strip()
            if self.width(t, size) > max_w and cur:
                lines.append(cur); cur = w
            else:
                cur = t
        return lines + ([cur] if cur else [])

BOLD, SEMI, BODY = Face(780), Face(620), Face(450)

# ------------------------------------------------------------------ palette: GitHub's own neutrals, one blue accent
THEMES = {
    "light": dict(bg="#ffffff", sub="#f6f8fa", border="#d0d7de", ink="#1f2328", muted="#59636e",
                  accent="#0969da", ok="#1a7f37", grid="#d0d7de"),
    "dark":  dict(bg="#0d1117", sub="#161b22", border="#30363d", ink="#e6edf3", muted="#9198a1",
                  accent="#4493f8", ok="#3fb950", grid="#30363d"),
}

# ------------------------------------------------------------------ brand icons (Simple Icons, shared with the portfolio)
src = open(A.icons, encoding="utf-8").read()
ICONS = json.loads(re.search(r"window\.ICONS\s*=\s*(\{.*\})\s*;?\s*$", src, re.S).group(1))

def brand(name, t):
    h = ICONS.get(name, {}).get("hex", "").lstrip("#")
    if len(h) == 3: h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h): return t["ink"]
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    if (t is THEMES["light"] and lum > 205) or (t is THEMES["dark"] and lum < 60): return t["ink"]
    return "#" + h

def icon(name, x, y, size, t, mono=None):
    i = ICONS.get(name)
    if not i: return ""
    return f'<path transform="translate({x:.1f} {y:.1f}) scale({size / 24:.4f})" d="{i["d"]}" fill="{mono or brand(name, t)}"/>'

def svg(name, w, h, label, body):
    path = os.path.join(A.out, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">{body}</svg>')
    print(f"{name:34s} {os.path.getsize(path) // 1024} KB")

def frame(t, w, h):
    return f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="12" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1.5"/>'

def pill(t, x, y, text, color=None, dot=None):
    w = BODY.width(text, 13) + 24 + (14 if dot else 0)
    out = f'<rect x="{x}" y="{y}" width="{w:.0f}" height="26" rx="13" fill="none" stroke="{color or t["border"]}" stroke-width="1.2"/>'
    tx = x + 12
    if dot:
        out += f'<circle cx="{x + 15}" cy="{y + 13}" r="4" fill="{dot}"/>'
        tx += 14
    return out + BODY.text(text, tx, y + 17.5, 13, color or t["muted"]), w

# ------------------------------------------------------------------ header
def header(m):
    t = THEMES[m]; W, H = 1280, 290
    b = [frame(t, W, H)]
    # a quiet dot grid on the right, behind the facts
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="1.3"/>' for x in range(820, 1250, 22) for y in range(26, 270, 22))
    b.append(f'<g fill="{t["grid"]}" opacity=".55">{dots}</g>')
    b.append(BOLD.text("Paul Tran", 56, 118, 68, t["ink"]))
    b.append(SEMI.text("Software engineering student, University of Melbourne", 58, 162, 22, t["muted"]))
    b.append(BODY.text("I build full-stack web apps, developer tools and applied computer vision.", 58, 198, 18, t["ink"]))
    p, _ = pill(t, 58, 226, "Open to 2027 graduate roles and internships", t["ok"], t["ok"])
    b.append(p)
    # three facts on the right
    b.append(f'<rect x="860" y="54" width="364" height="182" rx="10" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1.2"/>')
    for i, (k, v) in enumerate([("Currently", "Computer vision intern"), ("Graduating", "Mid-2027, BSc Computing"), ("Based in", "Melbourne, Australia")]):
        y = 92 + i * 56
        b.append(BODY.text(k, 884, y, 13.5, t["muted"]))
        b.append(SEMI.text(v, 884, y + 22, 17, t["ink"]))
        if i < 2:
            b.append(f'<line x1="884" y1="{y + 36}" x2="1200" y2="{y + 36}" stroke="{t["border"]}" stroke-width="1"/>')
    svg(f"header-{m}.svg", W, H, "Paul Tran, software engineering student at the University of Melbourne. Open to 2027 graduate roles and internships.", "".join(b))

# ------------------------------------------------------------------ experience
EXPERIENCE = [
    ("Dec 2026 – now", "Computer vision intern", "Manufacturing tech company, Vietnam",
     "Few-shot print-defect detection with DINOv3, prototyped in Python and ported to Rust with Candle."),
    ("2026", "Frontend lead, capstone project", "University of Melbourne, with an industry client",
     "Led the interface of Marker Assist, an AI marking assistant, in a team of six running two-week sprints."),
    ("2024 – 2027", "BSc, Computing and Software Systems", "University of Melbourne",
     "Graduating mid-2027."),
]

def experience(m):
    t = THEMES[m]; W = 1280; top = 78; row = 86
    H = top + (len(EXPERIENCE) - 1) * row + 64
    b = [frame(t, W, H), BOLD.text("Experience", 40, 48, 22, t["ink"])]
    b.append(f'<line x1="236" y1="{top + 10}" x2="236" y2="{top + (len(EXPERIENCE) - 1) * row + 10}" stroke="{t["border"]}" stroke-width="2"/>')
    for i, (when, role, org, detail) in enumerate(EXPERIENCE):
        y = top + i * row
        b.append(BODY.text(when, 40, y + 15, 14.5, t["muted"]))
        b.append(f'<circle cx="236" cy="{y + 10}" r="7" fill="{t["accent"] if i == 0 else t["bg"]}" stroke="{t["accent"]}" stroke-width="2"/>')
        b.append(SEMI.text(role, 266, y + 16, 18, t["ink"]))
        b.append(BODY.text(org, 266 + SEMI.width(role, 18) + 12, y + 16, 15, t["muted"]))
        b.append(BODY.text(detail, 266, y + 42, 15, t["ink"]))
    svg(f"experience-{m}.svg", W, H, "Experience: computer vision intern; frontend lead on a capstone project; BSc Computing and Software Systems, University of Melbourne.", "".join(b))

# ------------------------------------------------------------------ project cards
CARDS = [
    dict(slug="unitasker", title="UniTasker", tags=["Full-stack app", ("Live", "ok")],
         text="Task manager with AI priority suggestions, two-factor sign-in and English and Vietnamese interfaces.",
         stats=[("100", "Lighthouse accessibility, up from 77"), ("62", "automated tests on every push")],
         tools=["React", "Node.js", "Express", "MongoDB", "Google Gemini"]),
    dict(slug="marker-assist", title="Marker Assist", tags=["Capstone, industry client"],
         text="Runs student code, asks a local LLM for a minimal fix and groups identical mistakes so one mark covers a cluster.",
         stats=[("Lead", "frontend, team of six"), ("v1.0.0", "released Oct 2026")],
         tools=["Python", "Streamlit", "Ollama", "Jira"]),
    dict(slug="cascade-agent", title="Cascade agent", tags=["Game AI"],
         text="Minimax with alpha-beta pruning, iterative deepening and a transposition table, within 180 s of CPU per game.",
         stats=[("80%", "wins vs. strongest benchmark"), ("−39%", "nodes searched")],
         tools=["Python"]),
    dict(slug="offline", title="OFFLINE", tags=["Unity game, team of four"],
         text="2.5D stealth puzzle. I built the Core Distortion shader and the UI and HUD system, and fixed camera vision cones.",
         stats=[("15", "playtest participants"), ("HLSL", "custom shaders")],
         tools=["Unity", "C#", "Shaders"]),
]

def card(c, m):
    t = THEMES[m]; W, H = 620, 250
    b = [frame(t, W, H)]
    x = 32
    for tag in c["tags"]:
        text, tone = tag if isinstance(tag, tuple) else (tag, None)
        p, w = pill(t, x, 26, text, t[tone] if tone else None, t[tone] if tone else None)
        b.append(p); x += w + 8
    ix = W - 32
    for name in reversed(c["tools"]):
        b.append(icon(name, ix - 20, 29, 20, t)); ix -= 30
    b.append(BOLD.text(c["title"], 32, 96, 32, t["ink"]))
    for i, ln in enumerate(BODY.wrap(c["text"], W - 64, 16)[:2]):
        b.append(BODY.text(ln, 32, 128 + i * 24, 16, t["muted"]))
    b.append(f'<line x1="32" y1="172" x2="{W - 32}" y2="172" stroke="{t["border"]}" stroke-width="1"/>')
    for i, (v, lab) in enumerate(c["stats"]):
        sx = 32 + i * 286
        b.append(BOLD.text(v, sx, 214, 26, t["accent"]))
        b.append(BODY.text(lab, sx, 236, 13.5, t["muted"]))
    svg(f"card-{c['slug']}-{m}.svg", W, H, f"{c['title']}: {c['text']}", "".join(b))

# ------------------------------------------------------------------ tech stack
STACK = [
    ("Languages", ["Python", "JavaScript", "TypeScript", "Java", "C", "C#", "SQL"]),
    ("Web", ["React", "Node.js", "Express", "MongoDB", "Vite", "Streamlit"]),
    ("AI and data", ["PyTorch", "Ollama", "Google Gemini", "pandas", "scikit-learn"]),
    ("Testing and CI", ["Vitest", "Playwright", "GitHub Actions", "Lighthouse"]),
    ("Tools", ["Git", "GitHub", "Unity", "Jira", "Confluence", "IntelliJ"]),
]

def stack(m):
    t = THEMES[m]; W = 1280; top = 76; row = 54
    H = top + len(STACK) * row + 14
    b = [frame(t, W, H), BOLD.text("Tech stack", 40, 48, 22, t["ink"])]
    for r, (group, items) in enumerate(STACK):
        y = top + r * row
        if r: b.append(f'<line x1="40" y1="{y}" x2="{W - 40}" y2="{y}" stroke="{t["border"]}" stroke-width="1"/>')
        b.append(SEMI.text(group, 40, y + 33, 15, t["muted"]))
        x = 236
        for name in items:
            w = 12 + 20 + 8 + SEMI.width(name, 14.5) + 14
            b.append(f'<rect x="{x}" y="{y + 11}" width="{w:.0f}" height="32" rx="8" fill="{t["sub"]}" stroke="{t["border"]}" stroke-width="1"/>')
            b.append(icon(name, x + 12, y + 17, 20, t) or f'<circle cx="{x + 22}" cy="{y + 27}" r="4" fill="{t["muted"]}"/>')
            b.append(SEMI.text(name, x + 40, y + 32, 14.5, t["ink"]))
            x += w + 10
    svg(f"stack-{m}.svg", W, H, "Tech stack: " + ", ".join(i for _, items in STACK for i in items), "".join(b))

for m in THEMES:
    header(m); experience(m); stack(m)
    for c in CARDS: card(c, m)
