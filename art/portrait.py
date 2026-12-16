"""Rebuild Shreyansh's GitHub banner and standalone ASCII portrait.

From the repository root, install Pillow and run "python art/portrait.py".
Pillow decodes the original JPEG. Everything the browser draws is SVG text.
"""

from html import escape
from pathlib import Path
from random import Random

from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
COLS, ROWS = 68, 54
DX, DY = 5, 7.4

# Scan lines in the source photo. Each tuple is (height, left edge, right edge).
# The break between the head and jacket keeps the background out of the collar.
OUTLINE = [
    (10, 197, 237), (16, 173, 257), (28, 151, 280), (46, 136, 297),
    (63, 126, 306), (78, 121, 320), (95, 117, 326), (145, 124, 324),
    (155, 124, 323), (163, 118, 331), (178, 117, 333), (207, 123, 329),
    (224, 129, 325), (232, 134, 307), (238, 144, 305), (263, 153, 298),
    (282, 167, 296), (297, 170, 299), (310, 172, 310), (326, 175, 320),
    (342, 166, 335), (356, 161, 349), (380, 112, 397), (416, 35, 459)
]


def silhouette(y):
    for (y0, a, b), (y1, c, d) in zip(OUTLINE, OUTLINE[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return a + (c - a) * t, b + (d - b) * t
    return 0, 0


def sample(pixels, x, y, radius):
    """Average a small patch of light with extra weight on the green channel."""
    total = 0
    for j in range(y - radius, y + radius + 1):
        for i in range(x - radius, x + radius + 1):
            r, g, b = pixels[i, j]
            total += .26 * r + .62 * g + .12 * b
    return total / (2 * radius + 1) ** 2


def portrait():
    rng = Random(27)
    with Image.open(HERE / "portrait.jpg") as photo:
        assert photo.size == (460, 460) and photo.mode == "RGB"
        pixels = photo.load()
        for row in range(ROWS):
            y = round(11 + row * 6.5)
            left, right = silhouette(y)
            cells = []
            for col in range(COLS):
                x = round(223 + (col - (COLS - 1) / 2) * 4.4)
                if not left <= x <= right:
                    cells.append((" ", 0))
                    continue

                # Local contrast preserves small features that tend to blur at
                # this resolution, especially the pupils, nostrils and lips.
                light = .75 * sample(pixels, x, y, 2) + .25 * sample(pixels, x, y, 1)
                around = sample(pixels, x, y, 9)
                focus = light + 1.35 * (light - around)
                level = (focus - 41) / 183
                if 153 < y < 175:
                    level += .07
                if y < 128 and light < 57:
                    # Dark hair needs its own range to keep individual streaks.
                    level = .19 + (light - 9) / 75 + (light - around) / 54
                if y > 330 and light < 65:
                    level = .08 + (light - 16) / 108 + (light - around) / 92
                if y > 340 and light > 192:
                    level *= .76

                edge = min(x - left, right - x)
                if edge < 5 or y < 19:
                    level = max(level, rng.uniform(.47, .78))
                elif edge < 10:
                    level = max(level, .24)
                level = min(1, max(0, level + rng.uniform(-.026, .026)))
                # Choose from a family with similar ink coverage for each tone.
                ramp = (".. ", ".,'", ":-~", "+;i", "il!/", "jt1|", "zvux",
                        "osna", "e3C", "XHK", "WNM", "%%#", "@@#")
                cells.append((rng.choice(ramp[round(level * 12)]), round(level * 6)))
            yield cells


def typeset(cells):
    """Keep each line selectable and batch adjacent letters of the same tone."""
    opacity = (".15", ".34", ".55", ".74", ".91", ".98", "1")
    runs = []
    for glyph, shade in cells:
        if runs and (shade == runs[-1][0] or glyph == " "):
            runs[-1][1] += glyph
        else:
            runs.append([shade, glyph])
    return "".join(f'<tspan opacity="{opacity[k]}">{escape(s, quote=False)}</tspan>'
                   for k, s in runs)


STYLE = """
.ascii text{font:700 8.55px Consolas,"Liberation Mono",monospace;white-space:pre;
  font-variant-ligatures:none;fill:url(#ice)}
.ascii .row{animation:resolve 12s var(--wait) infinite both;stroke:url(#ice);stroke-width:.16}
.ascii .stream{font-weight:400;fill:#50edff;opacity:0;animation:rain 12s var(--wait) infinite both}
.ascii .bracket{stroke:#71e6ff;fill:none;stroke-width:1.4}
@keyframes resolve{
  0%{opacity:0;transform:translateX(var(--shift))}
  1.6%{opacity:.6;transform:translateX(-3px)}
  3%,82%{opacity:1;transform:translateX(0)}
  83%{opacity:.73;transform:translateX(2px)}
  84%,89%{opacity:1;transform:translateX(0)}
  93%,100%{opacity:0;transform:translateX(var(--shift))}
}
@keyframes rain{
  0%{opacity:0;transform:translateY(-45px)}
  2%{opacity:.73}
  7%,100%{opacity:0;transform:translateY(148px)}
}
@media(prefers-reduced-motion:reduce){.ascii *{animation:none!important}}
"""

def draw(rows):
    rng = Random(311)
    parts = ['<g class="ascii">', '<defs>',
             '<linearGradient id="ice" gradientUnits="userSpaceOnUse" x1="32" y1="0" x2="369" y2="0">'
             '<stop stop-color="#59edff"/><stop offset=".34" stop-color="#dcfbff"/>'
             '<stop offset=".6" stop-color="#f9faff"/><stop offset="1" stop-color="#b19cff"/>'
             '</linearGradient>',
             '<radialGradient id="shadow"><stop offset=".62" stop-color="#040a17"/>'
             '<stop offset="1" stop-color="#040a17" stop-opacity="0"/></radialGradient>',
             '<clipPath id="screen"><rect x="16" y="9" width="388" height="402"/></clipPath>',
             f'<style>{STYLE}</style></defs>',
             '<ellipse fill="url(#shadow)" cx="210" cy="218" rx="253" ry="310"/>',
             '<path class="bracket" d="M48 28H26V50 M372 28H394V50 M48 392H26V370 M372 392H394V370"/>',
             '<g clip-path="url(#screen)">']
    # Independent code streams dissipate as rows settle into focus.
    for i in range(36):
        code = "".join(rng.choice("01./+*;{}") for _ in range(10))
        x = 34 + 10 * i
        y = rng.randint(20, 283)
        wait = rng.randrange(-120, 852)
        parts.append(f'<text class="stream" x="{x}" y="{y}" dx="0 -4.7 -4.7 -4.7 -4.7 -4.7 -4.7 -4.7 -4.7 -4.7" dy="0 9 9 9 9 9 9 9 9 9" '
                     f'style="--wait:{wait}ms">{code}</text>')
    for n, line in enumerate(rows):
        y = round(17 + n * DY, 1)
        delay = 13 * n + rng.randint(0, 535)
        offset = rng.choice((-1, 1)) * rng.randint(13, 52)
        parts.append(f'<text class="row" style="--wait:{delay}ms;--shift:{offset}px" '
                     f'x="40" y="{y}" textLength="{DX * COLS}" lengthAdjust="spacingAndGlyphs" '
                     f'xml:space="preserve">{typeset(line)}</text>')
    return "\n".join(parts + ["</g></g>"])


def main():
    lines = list(portrait())
    art = draw(lines)
    template = (HERE / "header.svg").read_text(encoding="utf-8")
    banner = template.replace("<!-- portrait -->", '<g transform="translate(645 0)">\n' + art + "\n</g>")
    large = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 420" '
             'width="840" height="840" role="img" aria-label="Shreyansh Jain in ASCII">\n'
             '<rect width="420" height="420" rx="12" fill="#070c1c"/>\n' + art + "\n</svg>\n")
    for name, contents in (("shreyansh.svg", banner), ("ascii.svg", large)):
        (OUT / name).write_text(contents, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
