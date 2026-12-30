"""Draws the profile's live pictures: skyline, languages, commit log, commit graph, diff and maze."""
import base64, html, io, math, re
from pathlib import Path
import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"
TH = {"light": dict(bg="#FFFFFF", ink="#111111", mut="#5F5F5F", hair="#CFCFCF", green="#1F883D", tint="#DAF5E0", red="#CF222E", rtint="#FFE5E3", empty="#E6E8EB", blue="#2B62F0", orange="#E86A00", teal="#00849C"),
      "dark": dict(bg="#0D1117", ink="#ECECEC", mut="#9BA3AD", hair="#3A424D", green="#3FB950", tint="#12301C", red="#FF7B72", rtint="#3A1A1C", empty="#232A33", blue="#7DA2FF", orange="#FF9A4A", teal="#3CC6DF")}

def png(m, col, k=4):
    a = np.repeat(np.repeat(m.astype(np.uint8), k, 0), k, 1)
    im = Image.fromarray(a, "P"); im.putpalette([0, 0, 0] + [int(col[i:i + 2], 16) for i in (1, 3, 5)])
    b = io.BytesIO(); im.save(b, "PNG", transparency=0, optimize=True, bits=1)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

def dots(m, col, s=2, ox=0, oy=0, extra=""):
    if not m.any(): return ""
    y, x = np.where(m); x0, y0 = x.min(), y.min(); c = m[y0:y.max() + 1, x0:x.max() + 1]
    return f'<image x="{ox+x0*s:g}" y="{oy+y0*s:g}" width="{c.shape[1]*s:g}" height="{c.shape[0]*s:g}" href="{png(c, col)}" {extra}/>'

def dither(d):
    d = d.astype(float).copy(); h, w = d.shape; o = np.zeros((h, w), bool)
    for y in range(h):
        for x in range(w):
            k = d[y, x] > .5; o[y, x] = k; e = (d[y, x] - k) / 8
            for a, b in ((1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):
                if 0 <= x + a < w and y + b < h: d[y + b, x + a] += e
    return o

def T(x, y, s, z, k, c, a="start", e=""):
    return f'<text x="{x:g}" y="{y:g}" font-size="{z}" class="{k}" fill="{c}" text-anchor="{a}" xml:space="preserve" {e}>{html.escape(s, quote=False)}</text>'

def save(name, th, w, h, title, body, css=""):
    fc = ""
    for k in ("serif", "caps", "mono"):
        ch = set(html.unescape("".join(re.findall(rf'<text[^>]*class="{k}"[^>]*>(.*?)</text>', body, re.S))))
        if not ch: continue
        f = TTFont(FONTS / f"{k}.woff2"); s = subset.Subsetter(subset.Options()); s.populate(unicodes=map(ord, ch)); s.subset(f)
        b = io.BytesIO(); f.flavor = "woff2"; f.save(b)
        fc += f"@font-face{{font-family:p{k};src:url(data:font/woff2;base64,{base64.b64encode(b.getvalue()).decode()})}}.{k}{{font-family:p{k},{'Georgia,serif' if k=='serif' else 'ui-monospace,Menlo,monospace'}}}"
    (ROOT / "assets").mkdir(exist_ok=True)
    (ROOT / "assets" / f"{name}-{th}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img"><title>{html.escape(title)}</title><style>{fc}{css}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style><rect width="{w}" height="{h}" fill="{TH[th]["bg"]}"/>{body}</svg>')

def row(c, y, name, right="", tint=None):
    return f'<rect x="12" y="{y}" width="376" height="28" rx="5" fill="{tint or c["tint"]}"/>' + T(20, y + 19, name.upper(), 14, "caps", c["ink"], e='letter-spacing=".3"') + (T(380, y + 19, right, 13, "mono", c["mut"], "end") if right else "")

# ---------------------------------------------------------------- skyline
def skyline(weeks, total, label="1 building = 1 week"):
    """weeks: 53 commit counts, oldest first. One building a week, taller for busier weeks."""
    W, H, ss = 414, 116, 2; cw, dx, dy = 7.55, 5.5, 3.2; x0, base = 3, H - 4
    ims = {t: Image.new("L", (W * ss, H * ss), 0) for t in TH}; dr = {t: ImageDraw.Draw(i) for t, i in ims.items()}
    hit = Image.new("L", (W * ss, H * ss), 0); dh = ImageDraw.Draw(hit)
    S = lambda pts: [(round(a * ss), round(b * ss)) for a, b in pts]
    def face(pts, l, d):
        for t, v in (("light", l), ("dark", d)): dr[t].polygon(S(pts), fill=int(v * 255)); dr[t].line(S(pts + pts[:1]), fill=255 if t == "light" else 0, width=1)
        dh.polygon(S(pts), fill=255)
    top = max(max(weeks), 1); rng = np.random.default_rng(3); lit = [np.zeros((H, W), bool) for _ in range(6)]; pane = np.zeros((H, W), bool)
    for w in range(len(weeks) - 1, -1, -1):     # right to left, so each side wall is covered by the building beside it
        n = weeks[w]; h = 3 if not n else 14 + 88 * math.sqrt(n / top) * .97; x, y = x0 + w * cw, base; a = cw
        face([(x + a, y), (x + a + dx, y - dy), (x + a + dx, y - dy - h), (x + a, y - h)], .95, .2)
        face([(x, y - h), (x + a, y - h), (x + a + dx, y - h - dy), (x + dx, y - h - dy)], .04, 1)
        face([(x, y), (x + a, y), (x + a, y - h), (x, y - h)], .3 if n else .12, .6 if n else .3)
        if n:
            for wy in range(int(y - h) + 4, y - 4, 5):
                for q in (round(x + 2), round(x + 5)):
                    pane[wy:wy + 3, q:q + 2] = True; k = rng.integers(0, 9)
                    if k < 6: lit[k][wy:wy + 3, q:q + 2] = True
    hm = np.array(hit.resize((W, H), Image.BOX)) > 127
    for t, c in TH.items():
        d = np.array(ims[t].resize((W, H), Image.BOX)) / 255.; m = dither(np.where(hm, d, 0))
        m = m | pane if t == "light" else m & ~pane
        b = T(14, 64, "Hans Nongmaithem", 56, "serif", c["ink"], e='letter-spacing="-.8"') + T(16, 100, "B.Tech in AI & Data Engineering, IIT Ropar", 23, "mono", c["mut"], e='letter-spacing="-.5"')
        b += dots(m, c["ink"], 2, 6, 112)
        for k, l in enumerate(lit): b += dots(l, c["green"] if t == "dark" else "#3FD15F", 2, 6, 112, f'class="w" style="animation-delay:-{k*2}s"')
        css = ".w{animation:w 12s step-end infinite}@keyframes w{0%{opacity:1}66%{opacity:0}100%{opacity:1}}"
        b += T(824, 372, label, 18, "mono", c["mut"], "end") + f'<rect x="16" y="358" width="14" height="14" rx="2" fill="{c["green"]}"/>' + T(40, 372, f"{total} in the past year", 18, "mono", c["ink"])
        save("skyline", t, 840, 384, f"Hans Nongmaithem. {total} in the past year, drawn as a city", b, css)

# ---------------------------------------------------------------- diff
def diff(lines):
    for t, c in TH.items():
        b = row(c, 12, "about/hans.md", f"+{sum(l[0]=='+' for l in lines)} -{sum(l[0]=='-' for l in lines)}"); y = 64
        for l in lines:
            if l[0] in "+-": b += f'<rect x="12" y="{y-16}" width="376" height="23" fill="{c["tint"] if l[0]=="+" else c["rtint"]}"/>'
            col = {"+": c["green"], "-": c["red"]}.get(l[0], c["mut"]); b += T(20, y, l[0], 13.5, "caps", col) + T(38, y, l[1:].strip(), 13.2, "mono", c["ink"] if l[0] in "+-" else c["mut"]); y += 25
        save("diff", t, 400, 268, "About Hans, written as a git diff", b)

# ---------------------------------------------------------------- languages
def languages(sizes):
    top = sorted(sizes.items(), key=lambda k: -k[1])[:5]; tot = sum(v for _, v in top); pc = [100 * v / tot for _, v in top]
    n = [int(p) for p in pc]
    for i in sorted(range(len(pc)), key=lambda i: n[i] - pc[i])[:100 - sum(n)]: n[i] += 1
    for t, c in TH.items():
        cols = [c["blue"], c["green"], c["orange"], c["teal"], c["mut"]]; b = row(c, 12, "Written in", "1 square = 1%"); i = 0
        for k, q in enumerate(n):
            for _ in range(q):
                b += f'<rect x="{20+(i//5)*18.1:.1f}" y="{54+(i%5)*18.1:.1f}" width="15" height="15" rx="2.5" fill="{cols[k]}"/>'; i += 1
        for k, (nm, _) in enumerate(top):
            x, y = 20 + (k % 2) * 186, 170 + (k // 2) * 24
            b += f'<rect x="{x}" y="{y-11}" width="12" height="12" rx="2" fill="{cols[k]}"/>' + T(x + 20, y, nm, 13.5, "caps", c["ink"]) + T(x + 160, y, f"{n[k]}%", 13.5, "mono", c["mut"], "end")
        b += T(20, 242, "with PyTorch, OpenCV, React, Next.js,", 13, "mono", c["mut"]) + T(20, 260, "FastAPI, MongoDB, Docker", 13, "mono", c["mut"])
        save("languages", t, 400, 268, "Languages: " + ", ".join(f"{a[0]} {q}%" for a, q in zip(top, n)), b)

# ---------------------------------------------------------------- log
def log(rows):
    for t, c in TH.items():
        b = row(c, 12, "git log", "public repos"); y = 64
        for sha, date, repo, msg in rows[:5]:
            msg = msg if len(msg) <= 44 else msg[:43].rstrip() + "…"; repo = repo if len(repo) <= 26 else repo[:25] + "…"
            b += T(20, y, sha, 13, "mono", c["orange"]) + T(86, y, repo, 13, "caps", c["ink"]) + T(380, y, date, 12.5, "mono", c["mut"], "end") + T(20, y + 18, msg, 13, "mono", c["mut"]); y += 46
        save("log", t, 400, 292, "Latest public commits", b)

# ---------------------------------------------------------------- commit graph
def graph(projects, people):
    """projects: newest first, (name, accent key, [people]). Everyone gets a lane; each project is a merge into main."""
    W, H = 200, 146; lane = {p: 18 + 13 * i for i, p in enumerate(["Hans"] + list(people))}; ys = [36 + i * 18 for i in range(len(projects))]
    pcol = dict(zip(people, ("blue", "orange", "teal")))
    def layer(f):
        im = Image.new("1", (W, H)); f(ImageDraw.Draw(im)); return np.array(im)
    def disc(d, x, y, r=3): d.ellipse([x - r, y - r, x + r, y + r], fill=1)
    for t, c in TH.items():
        b = row(c, 12, "Merged with", "main"); css = ""
        for p in people:
            def f(d, p=p):
                for (nm, _, who), y in zip(projects, ys):
                    if p in who:
                        x = lane[p]; m = lane["Hans"]; d.line([(m, y + 9), (x - 3, y + 9), (x, y + 6), (x, y + 3), (x - 3, y), (m, y)], fill=1)
            b += dots(layer(f), c[pcol[p]])
            b += dots(layer(lambda d, p=p: [disc(d, lane[p], y + 4, 2) for (n, _, w), y in zip(projects, ys) if p in w]), c[pcol[p]])
        b += dots(layer(lambda d: d.line([(lane["Hans"], 27), (lane["Hans"], ys[-1] + 13)], fill=1, width=2)), c["ink"])
        b += dots(layer(lambda d: [disc(d, lane["Hans"], y) for y in ys]), c["ink"])
        n = len(projects)
        for i, ((nm, ac, who), y) in enumerate(zip(projects, ys)):
            b += dots(layer(lambda d: disc(d, lane["Hans"], y, 4)), c["green"], extra=f'class="n" style="animation-delay:{(n-1-i)*1-n-1}s"')
            b += T(136, y * 2 + 2, nm, 13, "caps", c["ink"]) + T(136, y * 2 + 18, "with " + " + ".join(who), 12, "mono", c["mut"])
        css = f".n{{opacity:0;animation:n {n+1}s step-end infinite}}@keyframes n{{0%{{opacity:1}}{100/(n+1):.2f}%,100%{{opacity:0}}}}"
        save("graph", t, 400, 292, "Projects and the people they were built with", b, css)

# ---------------------------------------------------------------- maze
MAZE = ["#####################", "#...#.....#.....#...#", "#.#.#.###.#.###.#.#.#", "#.#...#...#...#...#.#", "#.#####.#####.#####.#", "#.....#.....#.#.....#", "#####.#####.#.#.###.#", "#...............#...#", "#####################"]
START, GOAL = (1, 1), (17, 7)
def maze(state):
    s, W, H = 9, 200, 98; ox = (W - 21 * s) // 2; oy = 4; x, y = state["pos"]
    sh = np.zeros((H, W)); wall = np.zeros((H, W), bool)
    for j, r in enumerate(MAZE):
        for i, ch in enumerate(r):
            if ch == "#": wall[oy + j * s:oy + (j + 1) * s, ox + i * s:ox + (i + 1) * s] = True
    top = np.roll(wall, 1, 0) & wall; lef = np.roll(wall, 1, 1) & wall
    edge = wall & ~(top & lef & np.roll(wall, -1, 0) & np.roll(wall, -1, 1)); yy = np.arange(H)[:, None] / H
    walk = wall & dither(np.where(wall, .42 + .25 * yy, 0)) | edge
    cell = lambda i, j, g: (slice(oy + j * s + g, oy + (j + 1) * s - g), slice(ox + i * s + g, ox + (i + 1) * s - g))
    tr = np.zeros((H, W), bool); ag = tr.copy(); go = tr.copy()
    for i, j in state["trail"]: tr[cell(i, j, 4)] = True
    ag[cell(x, y, 1)] = True; gx, gy = GOAL; a, q = cell(gx, gy, 1); go[a, q] = (np.add.outer(np.arange(7) // 2, np.arange(7) // 2) % 2 == 0)
    for t, c in TH.items():
        b = dots(walk, c["ink"], 2, 0, 4) + dots(tr, c["green"], 2, 0, 4) + dots(go, c["orange"], 2, 0, 4) + dots(ag, c["green"], 2, 0, 4, 'class="b"')
        b += row(c, 192, "Move the agent", f'{state["moves"]} moves')
        b += T(20, 240, f'Get the green square to the flag.  Solved: {state["solved"]}', 12.6, "mono", c["mut"])
        save("maze", t, 400, 252, "A maze that visitors solve together", b, ".b{animation:b 1.2s step-end infinite}@keyframes b{50%{opacity:.35}}")

def arrows():
    for name, rot in (("up", 0), ("right", 1), ("down", 2), ("left", 3)):
        m = np.zeros((15, 15), bool)
        for r in range(6): m[2 + r, 7 - r:8 + r] = True
        m[8:13, 5:10] = True; m = np.rot90(m, -rot)
        for t, c in TH.items():
            b = f'<rect x="1" y="1" width="58" height="50" rx="6" fill="{c["tint"]}" stroke="{c["green"]}"/>' + dots(m, c["ink"], 2, 15, 11)
            save(name, t, 60, 52, f"Move {name}", b)
