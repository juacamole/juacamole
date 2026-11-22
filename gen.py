#!/usr/bin/env python3
import json
import math
import re
import subprocess
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent

STARTED = date(2019, 11, 1)
TODAY = date.today()
YEARS = TODAY.year - STARTED.year - ((TODAY.month, TODAY.day) < (STARTED.month, STARTED.day))

USER, HOST = "juacamole", "github"
SECTIONS = [
    ("system", [("", "os", "Asahi Linux, NixOS")]),
    ("code", [
        ("", "langs", "C++, Python"),
        ("", "libs", "PyTorch, NumPy"),
        ("", "pkgs", "tlm, hedge, .nixfiles"),
    ]),
    ("now", [
        ("", "uptime", f"{YEARS} years of coding"),
        ("", "focus", "Transformers, open-weight models"),
    ]),
    ("contact", [("", "mail", "juan.luethy@gmail.com")]),
]
CMD = "fastfetch"

FONT = "Maple Mono NF"
BG, FG, BORDER = "#15141a", "#ece6d8", "#6b6780"
ANSI = ["#36343f", "#e89a8a", "#9fd3a3", "#e6c88a", "#9ab4e0", "#c9a6e0", "#9fd3cf", "#9b97ad",
        "#6b6780", "#f0afa1", "#b4e0b7", "#efd7a3", "#b0c6ea", "#d7bbea", "#b4e0dc", "#ece6d8"]
GRAY, CURSOR = ANSI[8], "#e6c88a"
ORNAMENT, GREEN, SNOW = "#3d3a4f", "#9fd3a3", "#9cc8f0"

FS = 16
CW, LH = FS * 0.6, round(FS * 1.32)
BASE = FS * 1.02 + (LH - FS * 1.32) / 2
PAD = 16
LOGO_SCALE = 0.62
KEY_W = 11

T_TYPE, CPS = 0.8, 0.085
T_ENTER = T_TYPE + len(CMD) * CPS + 0.3
STAGGER = 0.012
T_PROMPT = T_ENTER + 0.35

BLOCKS = dict(zip("█▀▄▌▐▖▗▘▝▙▛▜▟▚▞", ["1111", "1100", "0011", "1010", "0101", "0010", "0001", "1000",
                                    "0100", "1011", "1110", "1101", "0111", "1001", "0110"]))
BOXES = set("─│╭╮╰╯├┤")
SPECIAL = BLOCKS.keys() | BOXES | {"❄"}
SGR = re.compile(r"\x1b\[([0-9;]*)([A-Za-z])")


def parse_ansi(path):
    rows = []
    for line in path.read_text(encoding="utf-8").rstrip("\n").split("\n"):
        col, color, cells, pos = 0, FG, [], 0
        for m in [*SGR.finditer(line), None]:
            for ch in line[pos:m.start() if m else len(line)]:
                if ch != " ":
                    cells.append((col, ch, color))
                col += 1
            if not m:
                break
            pos = m.end()
            if m.group(2) != "m":
                continue
            for c in [int(c) for c in m.group(1).split(";") if c] or [0]:
                if c in (0, 39):
                    color = FG
                elif 30 <= c <= 37:
                    color = ANSI[c - 30]
                elif 90 <= c <= 97:
                    color = ANSI[c - 82]
        rows.append(cells)
    return rows


def font_file(style):
    try:
        out = subprocess.run(["fc-match", "-f", "%{file}", f"{FONT}:style={style}"],
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return out if FONT.replace(" ", "") in out.replace("-", "") else None


def outline_glyphs(need):
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTFont

    out = {}
    for style, chars in need.items():
        font = TTFont(font_file("Bold" if style == "b" else "Regular"))
        cmap, glyphset = font.getBestCmap(), font.getGlyphSet()
        s = FS / font["head"].unitsPerEm
        out[style] = {}
        for ch in sorted(chars):
            if ord(ch) not in cmap:
                raise SystemExit(f"{FONT} has no glyph for U+{ord(ch):04X}")
            pen = SVGPathPen(glyphset, lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
            glyphset[cmap[ord(ch)]].draw(TransformPen(pen, (s, 0, 0, -s, 0, 0)))
            out[style][ch] = pen.getCommands()
    return out


def load_glyphs(need):
    path = HERE / "glyphs.json"
    if font_file("Regular") and font_file("Bold"):
        glyphs = outline_glyphs(need)
        path.write_text(json.dumps(glyphs, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        return glyphs
    glyphs = json.loads(path.read_text(encoding="utf-8"))
    missing = [ch for style, chars in need.items() for ch in chars if ch not in glyphs[style]]
    if missing:
        raise SystemExit(f"glyphs.json is missing {missing}")
    return glyphs


def box_path(ch, x, y):
    xm, ym, x2, y2, k = x + CW / 2, y + LH / 2, x + CW + .2, y + LH + .2, 4
    return {
        "─": f"M{x:g} {ym:g}H{x2:g}",
        "│": f"M{xm:g} {y:g}V{y2:g}",
        "├": f"M{xm:g} {y:g}V{y2:g}M{xm:g} {ym:g}H{x2:g}",
        "┤": f"M{xm:g} {y:g}V{y2:g}M{xm:g} {ym:g}H{x:g}",
        "╭": f"M{x2:g} {ym:g}H{xm + k:g}Q{xm:g} {ym:g} {xm:g} {ym + k:g}V{y2:g}",
        "╮": f"M{x:g} {ym:g}H{xm - k:g}Q{xm:g} {ym:g} {xm:g} {ym + k:g}V{y2:g}",
        "╰": f"M{xm:g} {y:g}V{ym - k:g}Q{xm:g} {ym:g} {xm + k:g} {ym:g}H{x2:g}",
        "╯": f"M{xm:g} {y:g}V{ym - k:g}Q{xm:g} {ym:g} {xm - k:g} {ym:g}H{x:g}",
    }[ch]


def snowflake(cx, cy, r):
    d = []
    for a in range(90, 450, 60):
        t = math.radians(a)
        d.append(f"M{cx:.2f} {cy:.2f}L{cx + r * math.cos(t):.2f} {cy + r * math.sin(t):.2f}")
        bx, by = cx + .55 * r * math.cos(t), cy + .55 * r * math.sin(t)
        for side in (-1, 1):
            u = t + side * math.pi / 4
            d.append(f"M{bx:.2f} {by:.2f}L{bx + .38 * r * math.cos(u):.2f} {by + .38 * r * math.sin(u):.2f}")
    return "".join(d)


logo = parse_ansi(HERE / "logo.ans")
logo_c0 = min(c for row in logo for c, _, _ in row)
logo_c1 = max(c for row in logo for c, _, _ in row) + 1
logo_w = (logo_c1 - logo_c0) * CW * LOGO_SCALE
logo_h = len(logo) * LH * LOGO_SCALE

box_w = KEY_W + max(len(v) for _, items in SECTIONS for *_, v in items) + 3
info = [[(0, USER, FG), (len(USER) + 2, "on", GRAY), (len(USER) + 6, HOST, FG)]]
for i, (name, items) in enumerate(SECTIONS):
    lead, tail = ("╭─ ", "╮") if i == 0 else ("├─ ", "┤")
    info.append([(0, (lead + name + " ").ljust(box_w - 1, "─") + tail, GRAY)])
    for icon, key, val in items:
        info.append([(0, "│", GRAY), (2, f"{icon} {key}", FG), (KEY_W, val, FG), (box_w - 1, "│", GRAY)])
info.append([(0, "╰" + "─" * (box_w - 2) + "╯", GRAY)])
info.append([])
info.append([(2 + 2 * k, "●", ANSI[c]) for k, c in enumerate([8, 7, 6, 5, 4, 3, 2, 1])])

info_col = math.ceil((CW + logo_w) / CW) + 3
cols = info_col + box_w + 1
out_row = 2
prompt_row = out_row + max(math.ceil(logo_h / LH), len(info)) + 1
rows = prompt_row + 2


def X(c):
    return PAD + c * CW


def Y(r):
    return PAD + r * LH


cells = []


def put(row, col, text, color=FG, bold=False, delay=None):
    for i, ch in enumerate(text):
        if ch != " ":
            cells.append((row, col + i, ch, color, bold, delay))


def prompt(row, delay):
    put(row, 0, "╭─", ORNAMENT, delay=delay)
    put(row, 2, "❄", SNOW, delay=delay)
    put(row, 5, "~", FG, True, delay)
    put(row, 7, "·" * (cols - 9), ORNAMENT, delay=delay)
    put(row, cols - 2, "─╮", ORNAMENT, delay=delay)
    put(row + 1, 0, "╰─", ORNAMENT, delay=delay)
    put(row + 1, 2, "❯", GREEN, delay=delay)


prompt(0, None)
for i, ch in enumerate(CMD):
    put(1, 4 + i, ch, delay=T_TYPE + i * CPS)
for r, parts in enumerate(info):
    for c, text, color in parts:
        put(out_row + r, info_col + c, text, color, delay=T_ENTER + r * STAGGER)
prompt(prompt_row, T_PROMPT)

need = {"r": set("0123456789"), "b": set()}
for _, _, ch, _, bold, _ in cells:
    if ch not in SPECIAL:
        need["b" if bold else "r"].add(ch)
glyphs = load_glyphs(need)

ids, defs = {}, []
for style, table in glyphs.items():
    for ch, d in table.items():
        if d:
            ids[style, ch] = gid = f"{style}{ord(ch):x}"
            defs.append(f'<path id="{gid}" d="{d}"/>')

groups = {}
for row, col, ch, color, bold, delay in cells:
    x, y = X(col), Y(row)
    if ch in BOXES:
        el = f'<path d="{box_path(ch, x, y)}" stroke="{color}" fill="none" stroke-width="1.3"/>'
    elif ch == "❄":
        el = (f'<path d="{snowflake(x + CW, y + LH / 2, FS * .5)}" stroke="{color}" '
              f'fill="none" stroke-width="1.5" stroke-linecap="round"/>')
    elif gid := ids.get(("b" if bold else "r", ch)):
        el = f'<use xlink:href="#{gid}" x="{x:g}" y="{y + BASE:.2f}" fill="{color}"/>'
    else:
        continue
    groups.setdefault(delay, []).append(el)

for r, row in enumerate(logo):
    rects = []
    for col, ch, color in row:
        for k, on in enumerate(BLOCKS.get(ch, "")):
            if on == "1":
                rects.append(f'<rect x="{(col - logo_c0) * CW + (k % 2) * CW / 2:g}" y="{r * LH + (k // 2) * LH / 2:g}" '
                             f'width="{CW / 2 + .4:g}" height="{LH / 2 + .4:g}" fill="{color}"/>')
    groups.setdefault(T_ENTER + r * STAGGER, []).append(
        f'<g transform="translate({X(1):g} {Y(out_row):g}) scale({LOGO_SCALE})">{"".join(rects)}</g>')

body = []
for delay, items in groups.items():
    if delay is None:
        body += items
    else:
        body.append(f'<g class="o" style="animation-delay:{delay:.3f}s">{"".join(items)}</g>')


def beam(r, c):
    return f'x="{X(c):g}" y="{Y(r) + 2:g}" width="2" height="{LH - 4}" fill="{CURSOR}"'


body.append(f'<g class="cmove"><rect class="c1" {beam(1, 4)}/></g>')
body.append(f'<rect class="c2" {beam(prompt_row + 1, 4)}/>')


def pct(t):
    return f"{t / T_ENTER * 100:.1f}%"


W, H = round(X(cols) + PAD), Y(rows) + PAD - 4
title = ", ".join(f"{k} {v}" for _, items in SECTIONS for _, k, v in items)
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{USER}">
<title>{USER}: {title}</title>
<style>
rect{{shape-rendering:crispEdges}}
.o{{opacity:0;animation:show .01s linear forwards}}
@keyframes show{{to{{opacity:1}}}}
.cmove{{animation:mv {len(CMD) * CPS:.3f}s steps({len(CMD)}) {T_TYPE}s forwards}}
@keyframes mv{{to{{transform:translateX({len(CMD) * CW:g}px)}}}}
.c1{{animation:b1 {T_ENTER:.3f}s linear forwards}}
@keyframes b1{{0%,{pct(T_TYPE - .3)}{{opacity:1}}{pct(T_TYPE - .29)},{pct(T_TYPE)}{{opacity:0}}{pct(T_TYPE + .01)},99.9%{{opacity:1}}100%{{opacity:0}}}}
.c2{{opacity:0;animation:blink 1s steps(1) {T_PROMPT:.3f}s infinite}}
@keyframes blink{{0%{{opacity:1}}50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.o{{opacity:1;animation:none}}.cmove,.c1{{display:none}}.c2{{animation:none;opacity:1}}}}
</style>
<defs>{"".join(defs)}</defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="10" fill="{BG}" stroke="{BORDER}" stroke-width="2" style="shape-rendering:auto"/>
{chr(10).join(body)}
</svg>
'''
(HERE / "terminal.svg").write_text(svg, encoding="utf-8")
