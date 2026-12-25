"""Draws my GitHub contribution graph as an animated SVG that rearranges into my name.

Only days with a contribution fly into the letters, in date order. Leftover days form the
line underneath. Standard library only. Usage: python name.py OUTPUT_FOLDER
"""
import json
import os
import re
import sys
import urllib.request

USER = "VBajaj113"
WORD = os.environ.get("WORD", "VAIBHAV")
GLYPHS = {
    "V": ["##...##"] * 5 + [".##.##.", ".##.##.", "..###..", "...#..."],
    "A": ["...#...", "..###..", ".##.##.", ".##.##.", "##...##", "##...##", "#######", "##...##", "##...##"],
    "I": ["##"] * 9,
    "B": ["#####.", "##..##", "##..##", "##..##", "#####.", "##..##", "##..##", "##..##", "#####."],
    "H": ["##..##"] * 4 + ["######"] + ["##..##"] * 4,
    "r": ["##.##.", "######", "###...", "##....", "##....", "##....", "##....", "##....", "##...."],
    "e": [".#####.", "#######", "##...##", "##...##", "#######", "#######", "##.....", "#######", ".######"],
    "a": ["######.", "#######", ".....##", ".######", "#######", "##...##", "##...##", "#######", ".######"],
    "p": ["######.", "#######", "##...##", "##...##", "##...##", "##...##", "##...##", "#######", "######.", "##.....", "##.....", "##....."],
    "_": ["......"] * 8 + ["######"],
    "1": ["..##..", ".###..", "####..", "..##..", "..##..", "..##..", "..##..", "..##..", "..##..", "..##..", ".####.", ".####."],
    "3": [".#####.", "#######", "##...##", ".....##", ".....##", "...####", "...####", ".....##", ".....##", "##...##", "#######", ".#####."],
}
CELL, GAP, PAD, TOP = 11, 4, 8, 2  # TOP: rows above the graph, so it sits centred on the name
STEP = CELL + GAP
THEMES = {  # level 0-4 as a graph
    "dark": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
    "light": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
}
FIRE = ["#8f1d1d", "#c4301f", "#ee5226", "#ff7a33", "#ffa03a", "#ffc65a"]  # one colour family, January side to December side


def colour(when, level, theme):
    """A square's colour inside the name: embers in January, bright flame by December, and busier days glow."""
    rgb = lambda h: [int(h[k:k + 2], 16) for k in (1, 3, 5)]
    at = when * (len(FIRE) - 1)
    k = min(int(at), len(FIRE) - 2)
    base = [p + (q - p) * (at - k) for p, q in zip(rgb(FIRE[k]), rgb(FIRE[k + 1]))]
    if theme == "dark":  # quiet days sink towards the page, the busiest ones glow
        towards, share = ((13, 17, 23), .62) if level == 0 else ((13, 17, 23), .2) if level == 1 else ((255, 255, 255), (0, 0, 0, .18, .42)[level])
    else:
        towards, share = ((255, 255, 255), .6) if level == 0 else ((255, 255, 255), .22) if level == 1 else ((20, 16, 40), (0, 0, 0, .14, .32)[level])
    return "#%02x%02x%02x" % tuple(round(v + (t - v) * share) for v, t in zip(base, towards))


def fetch():
    """The public graph, exactly what a visitor sees: [(date, level), ...] oldest first."""
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions", headers={"User-Agent": "profile-readme"})
    page = urllib.request.urlopen(req, timeout=30).read().decode()
    days = {}
    for tag in re.findall(r"<td[^>]*data-date=[^>]*>", page):
        days[re.search(r'data-date="([\d-]+)"', tag)[1]] = int(re.search(r'data-level="(\d)"', tag)[1])
    if len(days) < 360:
        raise SystemExit(f"only {len(days)} days found, keeping the old picture")
    return sorted(days.items())


def letters():
    """Every cell of the word as (column, row), left to right."""
    cells, x = [], 0
    for ch in WORD:
        glyph = GLYPHS[ch]
        top = 0 if ch.isupper() or ch.isdigit() or WORD.isupper() else 3  # small letters sit lower than digits
        cells += [(x + c, r + top) for c in range(len(glyph[0])) for r in range(len(glyph)) if glyph[r][c] == "#"]
        x += len(glyph[0]) + 1
    return cells, x - 1


def draw(days, theme):
    graph = THEMES[theme]
    cells, width = letters()
    columns = (len(days) + 6) // 7
    wide = max(columns, width)  # a long word can be wider than the graph
    left, shift = (wide - columns) / 2, (wide - width) / 2
    tall = max(row for _, row in cells) + 1
    active = [i for i, (_, level) in enumerate(days) if level]
    if len(active) < len(cells):  # quiet year: borrow the most recent empty days
        empty = [i for i, (_, level) in enumerate(days) if not level]
        active = sorted(active + empty[-(len(cells) - len(active)):])
    extra = len(active) - len(cells)
    rows = [min(extra, width), min(max(extra - width, 0), width)]
    spots = [(c + shift, r) for c, r in cells]
    for n, count in enumerate(rows):
        spots += [((wide - count) / 2 + k, tall + 1 + n) for k in range(count)]
    target = dict(zip(active, sorted(spots)))
    out = []
    for i, (_, level) in enumerate(days):
        x, y = PAD + (left + i // 7) * STEP, PAD + (i % 7 + TOP) * STEP
        box = f'<rect x="{x:g}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{graph[level]}"'
        if i in target:
            tx, ty = PAD + target[i][0] * STEP - x, PAD + target[i][1] * STEP - y
            out.append(f'{box} class="d" style="--x:{tx:g}px;--y:{ty:g}px;--a:{graph[level]};--b:{colour(i / (len(days) - 1), level, theme)};animation-delay:{i / len(days) * .9:.2f}s"/>')
        else:
            out.append(f'{box} class="e"/>')
    w, h = 2 * PAD + wide * STEP - GAP, 2 * PAD + (tall + (0 if not rows[0] else 3 if rows[1] else 2)) * STEP - GAP
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="My GitHub contribution graph rearranges into the name {WORD.title() if WORD.isupper() else WORD}">
<style>
.d{{animation:fly 13s cubic-bezier(.65,0,.25,1) infinite both}}
.e{{animation:fade 13s ease-in-out infinite both}}
@keyframes fly{{0%,14%{{transform:none;fill:var(--a)}}30%,82%{{transform:translate(var(--x),var(--y));fill:var(--b)}}96%,100%{{transform:none;fill:var(--a)}}}}
@keyframes fade{{0%,14%{{opacity:1}}26%,86%{{opacity:0}}98%,100%{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.d{{animation:none;transform:translate(var(--x),var(--y));fill:var(--b)}}.e{{animation:none;opacity:0}}}}
</style>
{chr(10).join(out)}
</svg>
"""


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else "dist"
    os.makedirs(folder, exist_ok=True)
    source = os.environ.get("DAYS_JSON")  # for testing without the network
    data = [tuple(d) for d in json.load(open(source))] if source else fetch()
    for name in THEMES:
        with open(os.path.join(folder, f"name-{name}.svg"), "w") as f:
            f.write(draw(data, name))
    print(len(data), "days,", sum(1 for _, level in data if level), "active")
