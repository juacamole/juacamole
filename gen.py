import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USER = "juacamole"
MAIL = "juan.luethy@gmail.com"
SINCE = (2019, 11)
HERE = Path(__file__).parent
ASSETS = HERE / "assets"

BG, INK, SOFT, DIM, RULE, MARK = "#17181a", "#dfddd8", "#aeaba5", "#86837d", "#323234", "#8ea2b8"
SERIF = "Charter,'Bitstream Charter','Sitka Text',Cambria,Georgia,serif"
MONO = "'JetBrains Mono',Menlo,Consolas,'DejaVu Sans Mono',monospace"
W = 880

SOURCES = {
    "C++": r"\.(cpp|cc|cxx|hpp|hh|h)$",
    "C": r"\.(c|h)$",
    "Python": r"\.py$",
    "Go": r"\.go$",
    "Rust": r"\.rs$",
    "Nix": r"\.nix$",
    "Shell": r"\.sh$",
}
TESTS = re.compile(r"(^|/)tests?/|_test\.go$")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def github(path):
    req = urllib.request.Request(f"https://api.github.com/{path}", headers={"Accept": "application/vnd.github+json"})
    if token := os.environ.get("GH_TOKEN"):
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def count(name, language):
    if language not in SOURCES:
        sys.exit(f"gen: {name}: no source pattern for {language!r}")
    pattern = re.compile(SOURCES[language])
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "clone", "--quiet", "--depth", "1", f"https://github.com/{USER}/{name}", tmp], check=True)
        files = subprocess.run(["git", "-C", tmp, "ls-files", "-z"], check=True, capture_output=True).stdout.decode().split("\0")
        return sum(Path(tmp, f).read_bytes().count(b"\n") for f in files if pattern.search(f) and not TESTS.search(f))


def collect():
    projects = []
    for line in (HERE / "projects.tsv").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        name, desc, *rest = line.split("\t") + [""]
        rest = [c for c in rest if c]
        planned = "planned" in rest
        lang = next((c for c in rest if c != "planned"), "")
        if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", name) or name in ("hero", "outputs", "contact") or not desc:
            sys.exit(f"gen: bad row in projects.tsv: {line!r}")
        if planned:
            projects.append(dict(name=name, desc=desc, lang=lang, main="", lines=None, date="planned"))
            continue
        repo = github(f"repos/{USER}/{name}")
        main = repo.get("language") or ""
        projects.append(dict(name=name, desc=desc, lang=lang or main, main=main,
                             lines=count(name, main), date=repo["pushed_at"][:10]))
    return projects


def totals(projects):
    sums = {}
    for p in projects:
        if p["lines"] is not None:
            sums[p["main"]] = sums.get(p["main"], 0) + p["lines"]
    return sorted(sums.items(), key=lambda kv: (-kv[1], kv[0]))[:2]


def svg(h, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-label="{label}">\n'
            f"<style>.m{{font-family:{MONO}}}.s{{font-family:{SERIF}}}</style>\n"
            f'<rect width="{W}" height="{h}" fill="{BG}"/>\n'
            + "".join(body) + "</svg>\n")


def text(x, y, cls, size, fill, s, extra=""):
    return f'<text class="{cls}" x="{x}" y="{y}" font-size="{size}"{extra} fill="{fill}">{s}</text>\n'


def line(x1, y1, x2, y2, stroke, extra=""):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}"{extra}/>\n'


def section(x, y, num, title):
    return f'<text class="s" x="{x}" y="{y}" font-size="17" font-weight="700" fill="{INK}"><tspan fill="{DIM}">{num}</tspan>  {title}</text>\n'


def kv(y, k, v):
    return text(32, y, "m", 12, DIM, k) + text(132, y, "s", 15, INK, v)


def leader(y, label, value):
    lend = 372 + 7.8 * len(label) + 8
    vstart = 848 - 7.8 * len(value) - 8
    return (text(372, y, "m", 13, SOFT, label)
            + line(f"{lend:.0f}", y - 3, f"{vstart:.0f}", y - 3, DIM, ' stroke-dasharray="1 4" stroke-linecap="round"')
            + f'<text class="m" x="848" y="{y}" font-size="13" fill="{INK}" text-anchor="end">{value}</text>\n')


def hero(years, now, sums):
    tag = f"{years}y"
    tw = 26 * len(tag)
    body = [
        f'<text class="m" x="32" y="74" font-size="44" font-weight="700" fill="{INK}" textLength="246" lengthAdjust="spacingAndGlyphs">{USER}-</text>\n',
        f'<rect x="280" y="36" width="{tw + 12}" height="48" fill="{MARK}"/>\n',
        f'<text class="m" x="286" y="74" font-size="44" font-weight="700" fill="{BG}" textLength="{tw}" lengthAdjust="spacingAndGlyphs">{tag}</text>\n',
        f'<text class="s" x="848" y="74" font-size="14" font-style="italic" fill="{DIM}" text-anchor="end">model card, {now:%B} {now.year}</text>\n',
        text(32, 112, "s", 16, SOFT, "local inference, quantization, from-scratch C++, Vulkan on Apple Silicon"),
        line(32, 134, 848, 134, INK, ' stroke-width="1.5"'),
        section(32, 172, "1", "Model details"),
        kv(204, "architecture", "human, one instance"),
        kv(230, "base", "C++, C, Python"),
        kv(256, "tuned on", "llama.cpp, Nix, Asahi"),
        kv(282, "context", f"{years} years of coding"),
        line(340, 152, 340, 294, RULE),
        section(372, 172, "2", "Evaluation"),
    ]
    rows = [(f"{esc(lang)}, lines written", f"{n:,}") for lang, n in sums]
    rows += [("tlm dependencies", "0"), ("hedge metrics per token", "7")]
    body += [leader(204 + 26 * i, k, v) for i, (k, v) in enumerate(rows)]
    body += [
        line(32, 314, 848, 314, RULE),
        section(32, 350, "3", "Limitations"),
        text(372, 350, "s", 15, INK, "Out of scope: frontend. Evaluated on one M1 Max, Vulkan only."),
        line(32, 376, 848, 376, RULE),
        f'<text class="s" x="32" y="408" font-size="14" font-style="italic" fill="{DIM}">Cite as</text>\n',
        text(132, 408, "m", 12, SOFT, f"@misc{{{USER}{now.year}, title={{{USER}-{tag}}},"),
        text(132, 428, "m", 12, SOFT, "  note={local inference, measured on my own hardware}}"),
    ]
    return svg(456, f"Model card for {USER}-{tag}: details, evaluation, limitations and citation", body)


def header():
    return svg(64, "4 Sample outputs", [
        section(32, 40, "4", "Sample outputs"),
        f'<text class="s" x="848" y="40" font-size="13" font-style="italic" fill="{DIM}" text-anchor="end">lines, last push</text>\n',
        line(32, 58, 848, 58, INK, ' stroke-width="1.5"'),
    ])


def row(p):
    planned = p["date"] == "planned"
    name = esc(p["name"])
    lines = "" if p["lines"] is None else f"{p['lines']:,}"
    return svg(50, name, [
        f'<text class="m" x="32" y="30" font-size="15" font-weight="700" fill="{SOFT if planned else INK}" text-decoration="underline">{name}</text>\n',
        text(132, 30, "s", 15, DIM if planned else SOFT, esc(p["desc"])),
        text(590, 30, "m", 12, DIM, esc(p["lang"])),
        f'<text class="m" x="740" y="30" font-size="12" fill="{INK}" text-anchor="end">{lines}</text>\n',
        f'<text class="m" x="848" y="30" font-size="12" fill="{DIM if planned else SOFT}" text-anchor="end">{p["date"]}</text>\n',
        line(32, 49, 848, 49, RULE),
    ])


def contact():
    return svg(64, f"5 Hosted inference: {MAIL}", [
        section(32, 38, "5", "Hosted inference"),
        f'<text class="m" x="372" y="38" font-size="14" fill="{INK}" text-decoration="underline">{MAIL}</text>\n',
    ])


def readme(years, projects):
    img = '<img src="./assets/{}.svg" align="top" width="100%" alt="{}">'
    out = [img.format("hero", f"Model card for {USER}-{years}y. Architecture: human, one instance. Base: C++, C, Python. Tuned on llama.cpp, Nix, Asahi. Out of scope: frontend."),
           img.format("outputs", "4 Sample outputs")]
    for p in projects:
        alt = f"{p['name']}: {p['desc']}" + (f", {p['lang']}" if p["lang"] else "") + (", planned" if p["date"] == "planned" else "")
        out.append(f'<a href="https://github.com/{USER}/{p["name"]}">{img.format(p["name"], esc(alt))}</a>')
    out.append(f'<a href="mailto:{MAIL}">{img.format("contact", f"5 Hosted inference: {MAIL}")}</a>')
    return "<p>\n" + "\n".join(out) + "\n</p>\n"


def render(projects, now):
    years = now.year - SINCE[0] - (now.month < SINCE[1])
    ASSETS.mkdir(exist_ok=True)
    for old in ASSETS.glob("*.svg"):
        old.unlink()
    files = {"hero": hero(years, now, totals(projects)), "outputs": header(), "contact": contact()}
    files.update({p["name"]: row(p) for p in projects})
    for name, content in files.items():
        (ASSETS / f"{name}.svg").write_text(content, encoding="utf-8")
    (HERE / "README.md").write_text(readme(years, projects), encoding="utf-8")


if __name__ == "__main__":
    render(collect(), datetime.now(timezone.utc))
