#!/usr/bin/env python3
"""Draws every SVG used by the profile README. Run: python3 tools/art.py

Everything is plain SVG + CSS, because GitHub strips scripts from README images.
Letters are outlines traced from the Spleen 8x16 bitmap font (see FONT-LICENSE),
so nothing is fetched and nothing depends on the visitor's fonts.
"""
import json, random, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import tinyc

HERE = Path(__file__).parent
OUT = HERE.parent / ".github/assets/turbo"
GLYPHS = json.loads((HERE / "glyphs.json").read_text("utf-8"))

# The 16-colour VGA palette, by its usual names.
BLACK, BLUE, GREEN, CYAN = "#000", "#00a", "#0a0", "#0aa"
RED, BROWN, GRAY, DARK = "#a00", "#a50", "#aaa", "#555"
LGREEN, LCYAN, LRED, YELLOW, WHITE = "#5f5", "#5ff", "#f55", "#ff5", "#fff"
LBLUE, PINK = "#55f", "#f5f"


def outline(rows):
    """Trace a bitmap (list of strings/bools) into one path with no seams."""
    on = {(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c}
    edges = {}
    for x, y in on:
        for a, b, n in (((x, y), (x+1, y), (x, y-1)), ((x+1, y), (x+1, y+1), (x+1, y)),
                        ((x+1, y+1), (x, y+1), (x, y+1)), ((x, y+1), (x, y), (x-1, y))):
            if n not in on:
                edges.setdefault(a, []).append(b)
    d = ""
    while edges:
        start = p = next(iter(edges))
        pts = [p]
        while True:
            q = edges[p].pop()
            if not edges[p]:
                del edges[p]
            if q == start:
                break
            pts.append(q)
            p = q
        d += f"M{pts[0][0]} {pts[0][1]}"
        i = 1
        while i < len(pts):
            axis = 0 if pts[i][1] == pts[i-1][1] else 1
            j = i
            while j + 1 < len(pts) and pts[j+1][1-axis] == pts[j][1-axis]:
                j += 1
            d += "hv"[axis] + str(pts[j][axis] - pts[i-1][axis])
            i = j + 1
        d += "z"
    return d


def glyph_path(ch):
    h = GLYPHS[ch]
    return outline([[int(h[i:i+2], 16) >> (7-b) & 1 for b in range(8)] for i in range(0, 32, 2)])


def bitmap(art):
    return outline([[c not in " ." for c in r] for r in art.strip("\n").split("\n")])


class Svg:
    def __init__(self, w, h, label, T=12):
        self.w, self.h, self.label, self.T = w, h, label, T
        self.body, self.css, self.used, self.names = [], [], {}, {}

    def add(self, s):
        self.body.append(s)

    def rect(self, x, y, w, h, fill, cls="", extra=""):
        c = f' class="{cls}"' if cls else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{c} {extra}/>')

    def path(self, d, fill, x=0, y=0, cls="", scale=1):
        c = f' class="{cls}"' if cls else ""
        s = f" scale({scale})" if scale != 1 else ""
        self.add(f'<g transform="translate({x} {y}){s}"><path d="{d}" fill="{fill}"{c}/></g>')

    def text(self, x, y, s, fill, cls="", scale=1):
        out = ""
        for i, ch in enumerate(s):
            if ch == " ":
                continue
            gid = self.used.setdefault(ch, f"g{len(self.used)}")
            out += f'<use href="#{gid}" x="{i*8}"/>'
        sc = f" scale({scale})" if scale != 1 else ""
        inner = f'<g transform="translate({x} {y}){sc}" fill="{fill}">{out}</g>'
        self.add(f'<g class="{cls}">{inner}</g>' if cls else inner)

    def runs(self, x, y, parts, cls=""):
        if cls:
            self.add(f'<g class="{cls}">')
        for s, fill in parts:
            self.text(x, y, s, fill)
            x += len(s) * 8
        if cls:
            self.add("</g>")

    def anim(self, frames, ease="linear", T=None):
        """frames: [(seconds, css)]; returns a class name that loops them."""
        T = T or self.T
        body = "".join(f"{t/T*100:.4g}%{{{c}}}" for t, c in frames)
        key = (body, ease, T)
        if key not in self.names:
            n = f"a{len(self.names)}"
            self.names[key] = n
            self.css.append(f"@keyframes {n}{{{body}}}.{n}{{animation:{n} {T}s {ease} infinite}}")
        return self.names[key]

    def show(self, *spans, rest=None):
        """Visible during the given (start, end) spans; hard cuts, like a text mode screen.
        rest=0/1 is the value when the visitor asks for reduced motion."""
        T, fr, cur = self.T, [], 0
        if spans[0][0] > 0:
            fr.append((0, "opacity:0"))
        for a, b in spans:
            fr.append((a, "opacity:1"))
            if b < T:
                fr.append((b, "opacity:0"))
        fr.append((T, "opacity:" + ("1" if spans[-1][1] >= T else "0")))
        n = self.anim(fr, "step-end")
        if rest == 0:
            n += " off"
        return n

    def blink(self):
        return self.anim([(0, "opacity:1"), (.55, "opacity:0"), (1.1, "opacity:0")], "step-end", 1.1)

    def window(self, x, y, w, h, title, bg=BLUE, line=WHITE, tcol=WHITE, shadow=False):
        if shadow:
            self.rect(x+8, y+8, w, h, BLACK, extra='opacity=".55"')
        self.rect(x, y, w, h, bg)
        for i in (3.5, 6.5):
            self.add(f'<rect x="{x+i}" y="{y+i+2}" width="{w-2*i}" height="{h-2*i-2}" fill="none" stroke="{line}"/>')
        if title:
            tw = (len(title)+2)*8
            tx = x + round((w-tw)/2/8)*8
            self.rect(tx, y+2, tw, 12, bg)
            self.text(tx+8, y-1, title, tcol)

    def save(self, name):
        defs = "".join(f'<path id="{i}" d="{glyph_path(c)}"/>' for c, i in self.used.items())
        css = "".join(self.css) + ".off{}@media(prefers-reduced-motion:reduce){*{animation:none!important}.off{opacity:0}}"
        s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w*2}" height="{self.h*2}" role="img">'
             f"<title>{self.label}</title><style>{css}</style><defs>{defs}</defs>" + "".join(self.body) + "</svg>")
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / name).write_text(s, "utf-8")


# ------------------------------------------------------------------ hero
BIG = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "N": "#...#|##..#|##..#|#.#.#|#..##|#..##|#...#",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "J": "..###|....#|....#|....#|#...#|#...#|.###.",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#", "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#",
    "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#", "E": "#####|#....|#....|####.|#....|#....|#####",
    "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
}
ERR = [("Cursor is below the window", "neovim #43503"),
       ("YML block has no colours", "bat #4344"),
       ("Paragraph is in the wrong step", "orca #86204")]


def hero(crashed=False):
    s = Svg(512, 336, "Anuj Wankhede" + (" (name has collapsed, three bugs are live)" if crashed else ""), 16)
    U, X0, FLOOR = 10, 21, 246
    s.rect(0, 0, 512, 336, BLUE)
    # menu bar
    s.rect(0, 0, 512, 16, GRAY)
    x = 8
    for item in ["≡", "File", "Edit", "Search", "Run", "Compile", "Debug", "Project", "Help"]:
        if item == "Compile" and not crashed:
            s.rect(x-8, 0, 72, 16, GREEN, s.show((8.4, 12)), 'opacity="0"')
        s.text(x, 0, item[0], RED if item != "≡" else BLACK)
        s.text(x+8, 0, item[1:], BLACK)
        x += len(item)*8 + 16
    s.window(0, 16, 512, 240, "README.CPP")
    s.rect(16, 18, 24, 12, BLUE); s.rect(472, 18, 24, 12, BLUE)
    s.text(16, 15, "[■]", LGREEN)
    s.text(472, 15, "[↑]", LGREEN)

    # letters, as loose bricks
    # The surname crumbles evenly: never let whole letters drop out and leave another word standing.
    bricks, pick = [], random.Random(99)
    for word, y0 in (("ANUJ", 44), ("WANKHEDE", 132)):
        for li, ch in enumerate(word):
            for r, row in enumerate(BIG[ch].split("|")):
                for c, v in enumerate(row):
                    if v == "#":
                        grp = 2 if word == "ANUJ" else pick.randint(0, 1)
                        bricks.append([grp, li*6+c, y0 + r*U])
    rnd = random.Random(1312)
    height, fall = {}, [5.0, 5.7, 6.4]
    rise = [11.2, 9.9, 8.6]
    cls = [s.anim([(0, "transform:none"), (fall[g], "transform:none;animation-timing-function:cubic-bezier(.5,0,.9,.55)"),
                   (fall[g]+.7, "transform:translate(var(--x),var(--y)) rotate(var(--r));animation-timing-function:linear"),
                   (rise[g], "transform:translate(var(--x),var(--y)) rotate(var(--r));animation-timing-function:cubic-bezier(.2,.9,.25,1)"),
                   (rise[g]+.9, "transform:none"), (16, "transform:none")]) for g in range(3)]
    s.css.append(".b{transform-box:fill-box;transform-origin:center}")
    for g, col, y in sorted(bricks, key=lambda b: (b[0], -b[2])):
        opts = [c for c in range(max(0, col-3), min(46, col+3)+1)]
        rnd.shuffle(opts)
        tgt = min(opts, key=lambda c: height.get(c, 0) + rnd.random()*1.2)
        ly = FLOOR - U*(height.get(tgt, 0)+1)
        height[tgt] = height.get(tgt, 0) + 1
        dx, dy, rot = (tgt-col)*U, ly-y, rnd.choice([-180, -90, 0, 90, 180])
        fill = YELLOW
        if crashed:
            s.rect(X0+tgt*U, ly, 9, 9, rnd.choice([YELLOW, YELLOW, YELLOW, BROWN]))
        else:
            d = rnd.random()*.45
            s.add(f'<rect x="{X0+col*U}" y="{y}" width="9" height="9" fill="{fill}" class="b {cls[g]}" '
                  f'style="--x:{dx}px;--y:{dy}px;--r:{rot}deg;animation-delay:{d:.2f}s"/>')
    if crashed:
        s.text(X0, 56, "My name fell off.", WHITE, scale=2)
        s.text(X0, 96, "Someone broke all three things I fixed.", LCYAN)
        s.text(X0, 112, "Repair any one of them below to lift it back up.", LCYAN)
        s.rect(X0+48*8+4, 113, 8, 13, WHITE, s.blink())
    else:
        # the big cursor at the end of ANUJ_
        s.add(f'<g class="{s.show((0, 5.0), (12, 16))}"><rect x="{X0+240}" y="104" width="49" height="9" fill="{WHITE}" class="{s.blink()}"/></g>')
        s.text(320, 44, "Software developer", WHITE)
        s.text(320, 60, "Agentic AI", LCYAN)
        s.text(320, 76, "Open source", LCYAN)
        s.text(320, 100, "Pune, India", GRAY)

    # message window
    s.window(0, 248, 512, 72, "Message", CYAN)
    if crashed:
        for i, (e, _) in enumerate(ERR):
            s.text(16, 263+i*16, "•Error: " + e, BLACK)
            s.text(400, 263+i*16, "BROKEN", YELLOW)
    else:
        c = s.show((0, 5), (12.6, 16))
        s.add(f'<g class="{c}">')
        s.text(16, 263, "•Compiling README.CPP", BLACK)
        s.text(16, 279, "•3 bugs found, 3 patches written, 0 errors left", BLACK)
        s.text(16, 295, " Success : Press any key", WHITE)
        s.rect(16+25*8, 297, 8, 12, WHITE, s.blink())
        s.add("</g>")
        order = [0, 1, 2]
        for i in order:
            e, pr = ERR[i]
            s.add(f'<g class="{s.show((fall[i]+.3, 12.6), rest=0)}">')
            s.text(16, 263+i*16, "•Error: " + e, BLACK)
            s.add("</g>")
            s.add(f'<g class="{s.show((rise[i], 12.6), rest=0)}">')
            s.rect(8, 263+i*16, 496, 16, GREEN)
            s.text(16, 263+i*16, " Fixed: " + e, WHITE)
            s.text(496-len(pr)*8-8, 263+i*16, pr, YELLOW)
            s.add("</g>")
    # status bar
    s.rect(0, 320, 512, 16, GRAY)
    x = 8
    for k, v in (("F1", "Code"), ("F2", "Break"), ("F3", "Farm"), ("F4", "Work"), ("F5", "Glasses"), ("F6", "Skills")):
        s.text(x, 320, k, RED)
        s.text(x+24, 320, v, BLACK)
        x += (len(v)+5)*8
    s.save("hero-crashed.svg" if crashed else "hero.svg")


# ------------------------------------------------------------------ bug replays
def bug_frame(title, broken, watches, T):
    s = Svg(512, 160, title + (": broken" if broken else ": repaired"), T)
    s.rect(0, 0, 512, 160, BLUE)
    s.window(0, 0, 512, 160, title)
    s.window(312, 24, 184, 120, "Watches", CYAN, shadow=True)
    tag = "BROKEN" if broken else "REPAIRED"
    s.rect(16, 0, (len(tag)+2)*8, 16, RED if broken else GREEN)
    s.text(24, 0, tag, WHITE)
    for i, (k, spans) in enumerate(watches):
        s.text(328, 40+i*48, k, BLACK)
        for v, col, span in spans:
            s.text(328, 56+i*48, v, col, s.show(*span, rest=0 if span[0][0] > 0 or span[-1][1] < T else None)
                   if span != "always" else "")
    return s


def orca(broken):
    T = 7
    end = (("step 1.2  wrong!", YELLOW) if broken else ("step 1", WHITE))
    s = bug_frame("LISTS.MD", broken, [
        ("typed after", [("step 1.2", WHITE, "always")]),
        ("owner(paragraph)", [("?", WHITE, [(0, 3)]), (*end, [(3, T)])])], T)
    # with animation off, show the final state
    y = 32
    s.runs(24, y, [("1.", LCYAN), (" Set up the server", YELLOW)])
    s.runs(56, y+16, [("1.", LCYAN), (" Install Node", YELLOW)])
    s.runs(56, y+32, [("2.", LCYAN), (" Copy the .env file", YELLOW)])
    s.runs(24, y+72, [("2.", LCYAN), (" Start the app", YELLOW)])
    if broken:
        mv = s.anim([(0, "transform:translateX(-32px)"), (2.4, "transform:translateX(-32px);animation-timing-function:cubic-bezier(.6,0,.9,.4)"),
                     (3, "transform:none"), (T, "transform:none")])
        link = f"M62.5 {y+47}V{y+56.5}H80"
    else:
        mv = s.anim([(0, "transform:none"), (2, "transform:none;animation-timing-function:cubic-bezier(.4,0,.6,1)"),
                     (2.5, "transform:translateX(20px);animation-timing-function:cubic-bezier(.2,1.8,.4,1)"),
                     (3, "transform:none"), (T, "transform:none")])
        link = f"M30.5 {y+15}V{y+56.5}H48"
    px = 88 if broken else 56
    s.add(f'<path d="{link}" fill="none" stroke="{LRED if broken else LGREEN}" stroke-width="2" class="{s.show((3, T))}"/>')
    s.add(f'<g class="{mv}">')
    s.rect(px-6, y+48, 25*8+8, 16, DARK)
    s.rect(px-6, y+48, 25*8+8, 16, RED if broken else GREEN, s.show((3, T)))
    s.text(px, y+48, "This runs on port 3000."[:25], WHITE)
    s.add("</g>")
    s.save(f"orca-{'broken' if broken else 'fixed'}.svg")


def bat(broken):
    T = 7
    s = bug_frame("CONFIG.MD", broken, [
        ("fence label", [('"YAML"', WHITE, "always")]),
        ("scope", [("scanning", WHITE, [(0, 3.4)]),
                   (("none  wrong!", YELLOW, [(3.4, T)]) if broken else ("source.yaml", WHITE, [(3.4, T)]))])], T)
    lines = [
        [("~~~", WHITE), ("YAML", PINK)],
        [("# Uppercase alias", LGREEN)],
        [("app", LCYAN), (":", WHITE)],
        [("  name", LCYAN), (":", WHITE), (' "bat"', YELLOW)],
        [("  debug", LCYAN), (":", WHITE), (" true", PINK)],
        [("~~~", WHITE)],
        [("Back to **Markdown**.", WHITE)],
    ]
    y, step = 24, .42
    # scanner bar
    fr = [(0, "transform:none"), (.6, "transform:none")]
    fr += [(.6+(i+1)*step, f"transform:translateY({(i+1)*17}px)") for i in range(6)]
    bar = s.anim(fr + [(T, "transform:translateY(102px)")], "step-end")
    s.rect(16, y, 280, 16, "#0055aa", bar)
    for i, l in enumerate(lines):
        yy = y + i*17
        if broken and i not in (0, 5, 6):
            s.text(24, yy, "".join(t for t, _ in l), GRAY)
        elif i in (0, 5, 6):
            s.runs(24, yy, l)
        else:
            t = .6 + i*step
            s.add(f'<g class="{s.show((0, t), (T, T), rest=0)}">')
            s.text(24, yy, "".join(t for t, _ in l), GRAY)
            s.add("</g>")
            s.runs(24, yy, l, s.show((t, T)))
    s.save(f"bat-{'broken' if broken else 'fixed'}.svg")


def nvim(broken):
    T = 7
    rows, tx, ty = 5, 24, 32
    first, second = "typing a line that keeps going an", "d wraps"
    s = bug_frame("DRAWSCREEN.C", broken, [
        ("window.height", [("5 rows", WHITE, "always")]),
        ("cursor.row", [("5", WHITE, [(0, 3)]),
                        (("6  not visible!", YELLOW, [(3, T)]) if broken else ("5", WHITE, [(3, T)]))])], T)
    s.add(f'<clipPath id="c"><rect x="16" y="{ty}" width="284" height="80"/></clipPath><rect x="16" y="{ty}" width="284" height="80" fill="#000"/>')
    scroll = "" if broken else s.anim([(0, "transform:translateY(16px)"), (3, "transform:none"), (T, "transform:none")], "step-end")
    base = 0 if broken else -16
    s.add(f'<g clip-path="url(#c)"><g class="{scroll}">')
    for i, (l, c) in enumerate([("/* The last line wrapped,", LCYAN), ("   so check the top line", LCYAN), ("   again before drawing. */", LCYAN), ("~", LBLUE)]):
        s.text(tx, ty+i*16+base, l, c)
    s.text(tx, ty+64+base, first, WHITE)
    s.text(tx, ty+80+base, second, WHITE)
    # typing: black covers slide off, one character at a time
    n1, n2 = len(first), len(second)
    s.rect(tx, ty+64+base, 272, 16, "#000", s.anim([(0, "transform:none"), (.4, f"transform:none;animation-timing-function:steps({n1})"),
           (3, f"transform:translateX({n1*8}px)"), (T, f"transform:translateX({n1*8}px)")]) + " off")
    s.rect(tx, ty+80+base, 272, 16, "#000", s.anim([(0, "transform:none"), (3, f"transform:none;animation-timing-function:steps({n2})"),
           (3.7, f"transform:translateX({n2*8}px)"), (T, f"transform:translateX({n2*8}px)")]) + " off")
    s.add("</g></g>")
    cur1 = s.anim([(0, "transform:none"), (.4, f"transform:none;animation-timing-function:steps({n1})"), (3, f"transform:translateX({n1*8}px)"), (T, f"transform:translateX({n1*8}px)")])
    s.add(f'<g class="{s.show((0, 3), rest=0)}">')
    s.rect(tx, ty+65, 8, 14, YELLOW, cur1)
    s.add("</g>")
    if broken:
        # it drops out of the window
        drop = s.anim([(0, "transform:none"), (3, "transform:none;animation-timing-function:cubic-bezier(.4,0,1,.6)"),
                       (3.9, "transform:translateY(90px) rotate(200deg)"), (T, "transform:translateY(90px) rotate(200deg)")])
        s.css.append(".d{transform-box:fill-box;transform-origin:center}")
        s.add(f'<g class="{s.show((3, T))}">')
        s.rect(tx, ty+82, 8, 14, YELLOW, "d " + drop)
        s.text(tx+24, ty+88, "where did the cursor go?", LRED, s.show((4, T)))
        s.add("</g>")
    else:
        cur2 = s.anim([(0, f"transform:translateX(-{n2*8}px)"), (3, f"transform:translateX(-{n2*8}px);animation-timing-function:steps({n2})"),
                       (3.7, "transform:none"), (T, "transform:none")])
        s.add(f'<g class="{s.show((3, T))}"><g class="{cur2}">')
        s.rect(tx+n2*8, ty+65, 8, 14, YELLOW, s.blink())
        s.add("</g></g>")
        s.text(tx, ty+88, "scrolled one row, cursor kept", LGREEN, s.show((3.9, T)))
    s.save(f"nvim-{'broken' if broken else 'fixed'}.svg")


# ------------------------------------------------------------------ the field
PLANT = bitmap("""
.#...#..
.##.##..
..###...
#..#..#.
##.#.##.
.#####..
...#....
..###...
""")


def field():
    T = 15
    s = Svg(512, 288, "A question falls on a field, lights up the nearest plants, and water links them into ordered steps", T)
    s.rect(0, 0, 512, 288, BLUE)
    s.window(0, 0, 512, 288, "FIELD.PY")
    q = "How do I log today's irrigation?"
    s.text(24, 20, ">", LGREEN)
    s.text(40, 20, q, WHITE)
    s.add('<clipPath id="q"><rect x="40" y="20" width="456" height="16"/></clipPath><g clip-path="url(#q)">')
    ty = [(0, "transform:none"), (.3, f"transform:none;animation-timing-function:steps({len(q)})"), (2.1, f"transform:translateX({len(q)*8}px)"), (T, f"transform:translateX({len(q)*8}px)")]
    s.rect(40, 20, 460, 16, BLUE, s.anim(ty) + " off")
    s.rect(40, 21, 8, 13, WHITE, s.anim(ty))
    s.add("</g>")
    # soil
    fx, fy, cw, rh, nc, nr = 16, 44, 16, 18, 19, 10
    s.rect(fx, fy, nc*cw+8, nr*rh+4, "#4a2400")
    for r in range(nr):
        s.rect(fx, fy+r*rh+13, nc*cw+8, 3, "#2a1400")
    s.add(f'<clipPath id="f"><rect x="{fx}" y="{fy}" width="{nc*cw+8}" height="{nr*rh+4}"/></clipPath>')
    P = lambda c, r: (fx+8+c*cw, fy+4+r*rh)
    drop = (9, 5)
    hits = [(7, 3), (12, 4), (10, 7), (5, 6)]
    # canals run in the gaps between rows and columns
    pts = [(P(*h)[0]+4, P(*h)[1]+4) for h in hits]
    d = f"M{pts[0][0]} {pts[0][1]}"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d += f"V{y0+9}H{x1}V{y1}"
    t0, t1 = 5.6, 8.8
    for col, wd in ((BLACK, 8), (LCYAN, 5)):
        s.add(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{wd}" pathLength="100" stroke-dasharray="100 100" class="' +
              s.anim([(0, "stroke-dashoffset:100"), (t0, "stroke-dashoffset:100"), (t1, "stroke-dashoffset:0"), (T, "stroke-dashoffset:0")]) + '"/>')
    rnd = random.Random(7)
    for c in range(nc):
        for r in range(nr):
            if (c, r) in hits:
                continue
            x, y = P(c, r)
            s.path(PLANT, "#0c0" if rnd.random() < .7 else "#080", x-2, y-3, scale=1.5)
    # rain drop
    dx, dy = P(*drop)
    s.add('<g clip-path="url(#f)">')
    s.rect(dx, dy-4, 6, 12, LCYAN, s.anim([(0, "transform:translateY(-140px);opacity:0"), (2.3, "transform:translateY(-140px);opacity:1;animation-timing-function:cubic-bezier(.5,0,1,.7)"),
           (2.9, "transform:none;opacity:1"), (2.95, "transform:none;opacity:0"), (T, "opacity:0")]) + " off")
    s.css.append(".r{transform-box:fill-box;transform-origin:center}")
    for i in range(3):
        a = 2.9 + i*.35
        s.add(f'<rect x="{dx-68}" y="{dy-50}" width="140" height="108" fill="none" stroke="{LCYAN}" stroke-width="3" vector-effect="non-scaling-stroke" class="r off ' +
              s.anim([(0, "transform:scale(0);opacity:0"), (a, "transform:scale(0);opacity:1;animation-timing-function:cubic-bezier(.1,.6,.4,1)"),
                      (a+1.3, "transform:scale(1);opacity:0"), (T, "transform:scale(1);opacity:0")]) + '"/>')
    s.add("</g>")
    for i, h in enumerate(hits):
        x, y = P(*h)
        on = 3.3 + i*.25
        s.path(PLANT, "#0c0", x-2, y-3, scale=1.5)
        s.add(f'<g class="{s.show((on, T))}">')
        s.rect(x-4, y-4, 16, 16, YELLOW)
        s.path(PLANT, "#060", x-2, y-3, scale=1.5)
        s.add("</g>")
        s.add(f'<g class="{s.show((t0+i*(t1-t0)/3, T))}">')
        s.rect(x-4, y-4, 16, 16, WHITE)
        s.text(x, y-4, str(i+1), BLUE)
        s.add("</g>")
    # output pane
    ox = 344
    s.window(ox, 44, 152, 184, "Output", BLACK, GRAY)
    s.text(ox+16, 64, "Answer", LGREEN, s.show((9, T)))
    for i, l in enumerate(["Open field", "Pick crop", "Enter hours", "Press Save"]):
        s.runs(ox+16, 96+i*28, [(str(i+1), LCYAN), (" "+l, WHITE)], s.show((9.4+i*.5, T)))
    # captions
    s.rect(8, 236, 496, 44, CYAN)
    s.text(16, 242, "Vector search", BLACK); s.text(16+15*8, 242, "Qdrant finds the closest passages.", BLACK)
    s.text(16, 260, "Graph query", BLACK); s.text(16+15*8, 260, "Neo4j puts the linked steps in order.", BLACK)
    for a, b, yy, h, t in ((2.9, 5.6, 240, "Vector search", "Qdrant finds the closest passages."), (5.6, 9, 258, "Graph query", "Neo4j puts the linked steps in order.")):
        s.add(f'<g class="{s.show((a, b), rest=0)}">')
        s.rect(8, yy, 496, 19, GREEN)
        s.text(16, yy+2, h, YELLOW); s.text(16+15*8, yy+2, t, WHITE)
        s.add("</g>")
    s.save("field.svg")


# ------------------------------------------------------------------ project tiles
def tile(name, title, sub, T):
    s = Svg(256, 168, name, T)
    s.rect(0, 0, 256, 168, BLUE)
    s.window(0, 0, 256, 168, title)
    s.rect(8, 122, 240, 38, GRAY)
    s.text(16, 124, name, RED)
    s.text(16, 141, sub, BLACK)
    s.text(256-32, 124, "→", BLACK)
    return s


def combinatix():
    T = 9
    s = tile("Combinatix", "PERMUTE.HPP", "Exact C++20 combinatorics", T)
    perms = ["ABC", "ACB", "CAB", "CBA", "BCA", "BAC"]
    st = T/6
    for L, col in zip("ABC", (YELLOW, LCYAN, LRED)):
        fr = []
        for i, p in enumerate(perms):
            x = p.index(L)*44
            nx = perms[(i+1) % 6].index(L)*44
            lift = -14 if nx > x else (14 if nx < x else 0)
            fr.append((i*st, f"transform:translate({x}px,0)"))
            fr.append((i*st+st*.6, f"transform:translate({x}px,0);animation-timing-function:cubic-bezier(.6,0,.4,1)"))
            fr.append((i*st+st*.8, f"transform:translate({(x+nx)/2}px,{lift}px)"))
        fr.append((T, f"transform:translate({perms[0].index(L)*44}px,0)"))
        s.add(f'<g class="{s.anim(fr)}" transform="translate({"ABC".index(L)*44} 0)">')
        s.rect(26, 44, 36, 36, BLACK, extra='opacity=".5"')
        s.rect(22, 40, 36, 36, col)
        s.text(32, 42, L, BLUE, scale=2)
        s.add("</g>")
    for i, p in enumerate(perms):
        s.text(176, 18+i*16, p, LBLUE)
        s.add(f'<g class="{s.show((i*st, T))}">')
        s.rect(172, 18+i*16, 32, 16, BLUE); s.text(176, 18+i*16, p, WHITE)
        s.add("</g>")
    s.text(24, 98, "3! = 6, checked", LGREEN)
    s.save("combinatix.svg")


def clausesense():
    T = 9
    s = tile("ClauseSense", "CONTRACT.PDF", "Contracts read as a graph", T)
    s.rect(28, 28, 84, 88, BLACK, extra='opacity=".5"')
    s.rect(24, 24, 84, 88, WHITE)
    rnd = random.Random(3)
    for i in range(10):
        s.rect(32, 32+i*8, rnd.randint(42, 68), 3, GRAY)
    cl = [(1, YELLOW, 176, 32), (4, LCYAN, 224, 62), (7, LRED, 168, 92)]
    for i, (row, col, nx, ny) in enumerate(cl):
        a = .8 + i*1.3
        s.rect(30, 29+row*8, 72, 9, col, s.show((a, T)))
        s.rect(32, 32+row*8, 60, 3, BLACK, s.show((a, T)))
        s.add(f'<path d="M102 {33.5+row*8}H{130+i*8}V{ny}H{nx}" fill="none" stroke="{col}" stroke-width="2" pathLength="10" stroke-dasharray="10 10" class="' +
              s.anim([(0, "stroke-dashoffset:10"), (a, "stroke-dashoffset:10"), (a+.8, "stroke-dashoffset:0"), (T, "stroke-dashoffset:0")]) + '"/>')
    s.add(f'<path d="M176 32L224 62L168 92z" fill="none" stroke="{WHITE}" stroke-width="2" stroke-dasharray="4 4" class="{s.show((5, T))}"/>')
    for i, (row, col, nx, ny) in enumerate(cl):
        s.add(f'<g class="{s.show((1.6+i*1.3, T))}">')
        s.rect(nx-9, ny-9, 18, 18, col); s.text(nx-4, ny-8, str(i+1), BLACK)
        s.add("</g>")
    s.save("clausesense.svg")


def credix():
    T = 9
    s = tile("CREDIX", "RISK.PY", "Flags credit risk early", T)
    hs = [18, 22, 20, 28, 36, 48, 60, 74]
    for i, h in enumerate(hs):
        a = .3 + i*.45
        x = 24 + i*26
        cls = s.anim([(0, "transform:scaleY(0)"), (a, "transform:scaleY(0);animation-timing-function:cubic-bezier(.2,.8,.3,1)"), (a+.4, "transform:none"), (T, "transform:none")])
        s.add(f'<rect x="{x}" y="{114-h}" width="18" height="{h}" fill="{LGREEN if i < 4 else (YELLOW if i < 6 else LRED)}" style="transform-origin:0 114px" class="{cls}"/>')
    s.rect(16, 114, 224, 2, WHITE)
    s.add(f'<g class="{s.show((3, T))}">')
    s.rect(136, 24, 2, 90, WHITE)
    s.rect(72, 20, 66, 18, WHITE); s.text(77, 21, "Flagged", RED)
    s.add("</g>")
    s.text(188, 21, "Default", LRED, s.show((4.4, T)))
    s.save("credix.svg")


def invoiceiq():
    T = 9
    s = tile("InvoiceIQ", "INVOICE.JSON", "Invoices in, clean data out", T)
    s.add('<clipPath id="p"><rect x="16" y="18" width="104" height="100"/></clipPath><g clip-path="url(#p)">')
    s.add(f'<g class="{s.anim([(0, "transform:translateY(100px)"), (.7, "transform:none"), (T, "transform:none")], "cubic-bezier(.2,.8,.3,1)")}">')
    s.rect(24, 26, 84, 100, WHITE)
    s.add(f'<path d="M24 26l6-5 6 5 6-5 6 5 6-5 6 5 6-5 6 5 6-5 6 5 6-5 6 5 6-5 6 5" fill="{WHITE}"/>')
    for i, (a, b) in enumerate(((44, 0), (30, 20), (36, 16), (26, 22), (40, 28))):
        s.rect(32, 36+i*15, a, 4, GRAY)
        if b: s.rect(100-b, 36+i*15, b, 4, BLACK)
    s.add("</g>")
    s.rect(18, 24, 98, 3, LRED, s.anim([(0, "transform:none;opacity:0"), (1, "transform:none;opacity:1"), (3.6, "transform:translateY(88px);opacity:1"), (3.7, "transform:translateY(88px);opacity:0"), (T, "opacity:0")]) + " off")
    s.add("</g>")
    for i, k in enumerate(["vendor", "date", "lines", "total"]):
        y, a = 22+i*17, 1.4+i*.65
        s.text(136, y, k, WHITE, s.show((a, T)))
        s.text(216, y, "√", LGREEN, s.show((a+.3, T)))
    s.add(f'<g class="{s.show((5.2, T))}">')
    s.rect(130, 94, 104, 18, GREEN); s.text(138, 95, "validated", WHITE)
    s.add("</g>")
    s.save("invoiceiq.svg")


# ------------------------------------------------------------------ glasses
def glasses():
    T = 10
    s = Svg(512, 144, "Smart glasses notice a driver's eyes closing and sound an alert", T)
    s.rect(0, 0, 512, 144, BLUE)
    s.window(0, 0, 512, 144, "GLASSES.C")
    alarm = s.show((5.4, 6.1), (6.5, 7.2), rest=0)
    for i, ex in enumerate((40, 152)):
        s.rect(ex, 32, 88, 72, WHITE)
        look = s.anim([(0, "transform:none"), (.9, "transform:translateX(12px)"), (2, "transform:translateX(-10px)"), (2.8, "transform:none"), (T, "transform:none")], "step-end")
        s.add(f'<g class="{look}">')
        s.rect(ex+28, 48, 32, 40, CYAN); s.rect(ex+36, 56, 16, 24, BLACK); s.rect(ex+44, 56, 8, 8, WHITE)
        s.add("</g>")
        lid = s.anim([(0, "transform:translateY(-64px)"), (3, "transform:translateY(-64px)"), (3.7, "transform:translateY(-36px)"), (4, "transform:translateY(-44px)"),
                      (5, "transform:none"), (6.9, "transform:none;animation-timing-function:cubic-bezier(.1,.9,.3,1)"), (7.2, "transform:translateY(-72px)"), (8.6, "transform:translateY(-64px)"), (T, "transform:translateY(-64px)")])
        s.add(f'<clipPath id="e{i}"><rect x="{ex}" y="32" width="88" height="72"/></clipPath><g clip-path="url(#e{i})">')
        s.add(f'<g class="{lid} off">')
        s.rect(ex, 32, 88, 72, BROWN); s.rect(ex, 98, 88, 6, BLACK)
        s.add("</g></g>")
        for col, c in ((GRAY, ""), (LRED, alarm)):
            s.add(f'<rect x="{ex-4}" y="28" width="96" height="80" fill="none" stroke="{col}" stroke-width="8" class="{c}"/>')
    for col, c in ((GRAY, ""), (LRED, alarm)):
        s.add(f'<g class="{c}">')
        s.rect(132, 56, 16, 8, col); s.rect(16, 48, 16, 8, col); s.rect(248, 48, 16, 8, col)
        s.add("</g>")
    s.window(288, 24, 208, 96, "Driver", CYAN)
    s.text(304, 42, "eyes", BLACK)
    s.text(304, 64, "alert", BLACK)
    s.text(368, 42, "open", WHITE, s.show((0, 4.6), (7.1, T)))
    s.text(368, 42, "closing", YELLOW, s.show((4.6, 7.1), rest=0))
    s.text(368, 64, "off", WHITE, s.show((0, 5.4), (7.6, T)))
    s.add(f'<g class="{s.show((5.4, 7.6), rest=0)}">')
    s.rect(364, 63, 72, 18, RED); s.text(368, 64, "WAKE UP", WHITE)
    s.add("</g>")
    s.text(304, 90, "Application filed 2025", BLACK)
    s.save("glasses.svg")


# ------------------------------------------------------------------ visitors' programs
VGA = [BLACK, BLUE, GREEN, CYAN, RED, "#a0a", BROWN, GRAY, DARK, LBLUE, LGREEN, LCYAN, LRED, PINK, YELLOW, WHITE]
WORDS = re.compile(r'(//.*)|\b(for|while|if|else|int|float|double|void|return|break|continue)\b|(\d[\w.]*)')


def listing(s, code, y, cls):
    """The editor: line numbers, wrapping and a little syntax colour."""
    rows = []
    for i, l in enumerate(code.replace("\t", "  ").replace("\r", "").strip("\n").split("\n"), 1):
        l = "".join(c if c in GLYPHS else "?" for c in l)
        parts = [l[k:k+56] for k in range(0, max(1, len(l)), 56)]
        rows += [(str(i) if k == 0 else "", q) for k, q in enumerate(parts)]
    if len(rows) > 16:
        rows = rows[:15] + [("", "...")]
    s.add(f'<g class="{cls}">')
    for k, (no, l) in enumerate(rows):
        s.text(16, y + k*17, no.rjust(2), CYAN)
        at, runs = 0, []
        for m in WORDS.finditer(l):
            runs += [(l[at:m.start()], YELLOW), (m[0], GRAY if m[1] else WHITE if m[2] else LCYAN)]
            at = m.end()
        s.runs(48, y + k*17, [q for q in runs + [(l[at:], YELLOW)] if q[0]])
    s.add("</g>")


def programs(items, name):
    """items: [(author, code, shapes)], first one plays first. Type, compile, draw, next."""
    P = 9
    s = Svg(512, 352, "Programs written by visitors, compiled and drawn one after another in an old Turbo C++ screen. Now showing: " + ", ".join(a for a, _, _ in items), P*len(items))
    s.window(0, 0, 512, 336, "")
    s.rect(0, 336, 512, 16, GRAY)
    s.add('<clipPath id="scr"><rect width="640" height="480"/></clipPath>')
    for i, (who, code, shapes) in enumerate(items):
        t = i*P
        off = " off"
        ed = s.show((t, t+2.6)) + off
        s.add(f'<g class="{ed}">')
        title = who.upper() + ".CPP"
        s.rect(256-(len(title)+2)*4, 2, (len(title)+2)*8, 12, BLUE)
        s.text(256-len(title)*4, -1, title, WHITE)
        s.text(8, 336, "Ctrl-F9", RED); s.text(72, 336, "Run", BLACK)
        s.text(504-len(who)*8-24, 336, "by "+who, BLACK)
        s.add("</g>")
        listing(s, code, 24, ed)
        # compile box
        s.add(f'<g class="{s.show((t+1.4, t+2.6))}{off}">')
        s.window(112, 104, 288, 128, "Compiling", GRAY, WHITE, BLACK, shadow=True)
        s.text(136, 128, "Main file:", BLACK); s.text(232, 128, title[:18], WHITE)
        s.text(136, 148, "Lines:", BLACK); s.text(232, 148, str(code.strip().count("\n")+1), WHITE)
        s.text(136, 168, "Errors:", BLACK); s.text(232, 168, "0", WHITE)
        s.add(f'<g class="{s.show((t+2, t+2.6))}">')
        s.text(136, 200, "Success : Press any key", RED)
        s.add("</g></g>")
        # graphics screen, drawn piece by piece
        out = s.show((t+2.6, t+P))
        s.add(f'<g class="{out}{off if i else ""}">')
        s.rect(0, 0, 512, 336, BLACK)
        s.add('<g transform="translate(32 0) scale(.7)"><g clip-path="url(#scr)">')
        chunks = min(36, len(shapes))
        for c in range(chunks):
            part = shapes[len(shapes)*c//chunks: len(shapes)*(c+1)//chunks]
            s.add(f'<g class="{s.show((t+2.7+3.4*c/chunks, t+P))}">')
            run, key = "", None
            for sh in part + [None]:
                d, filled = tinyc.path(sh) if sh else ("", False)
                k = (sh[1], filled, sh[2]) if sh else None
                if k != key and run:
                    col = VGA[key[0]]
                    s.add(f'<path d="{run}" fill="{col}"/>' if key[1] else f'<path d="{run}" fill="none" stroke="{col}" stroke-width="{key[2]*1.8:.1f}"/>')
                    run = ""
                run, key = run + d, k
            s.add("</g>")
        s.add("</g></g>")
        s.text(8, 336, "graphics.h 640x480, 16 colours", BLACK)
        s.text(504-len(who)*8-24, 336, "by "+who, BLACK)
        s.add("</g>")
    s.save(name)


# ------------------------------------------------------------------ buttons
def button(name, label, bg=GREEN, key=0):
    w = len(label)*8 + 32
    s = Svg(w+6, 26, label)
    s.rect(6, 6, w, 20, "#000", extra='opacity=".6"')
    s.rect(0, 0, w, 20, bg)
    s.text(16+key*8, 2, label[key], YELLOW)
    s.text(16, 2, label[:key] + " " + label[key+1:], WHITE)
    s.save(name)
    return w+6


if __name__ == "__main__":
    hero(); hero(True)
    for b in (True, False):
        orca(b); bat(b); nvim(b)
    field(); combinatix(); clausesense(); credix(); invoiceiq(); glasses()
    for n, l, c in (("linkedin", "LinkedIn", GREEN), ("email", "Email", GREEN), ("leetcode", "LeetCode", GREEN), ("medium", "Medium", GREEN),
                    ("break", "Break it", RED), ("fix", "Fix it", GREEN), ("run", "Write code", GREEN)):
        print(n, button(f"btn-{n}.svg", l, c))
