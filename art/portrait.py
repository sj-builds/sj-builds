"""Generate both GitHub portraits with Python 3.10+ and Pillow.

Run python art/portrait.py from the repository root. Pillow only decodes the
source JPEG. The SVG embeds those same bytes so GitHub needs no external fonts,
scripts, image hosts or network requests for the animation.
"""

from base64 import b64encode
from html import escape
from math import exp
from pathlib import Path
from random import Random

from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
SOURCE = HERE / "portrait.jpg"
COLS, ROWS = 124, 100
# Map the two layers through a single square region of the input photograph.
LEFT, TOP, SIDE = 44, 0, 360
FRAME, SIZE = 24, 372
RAMP = ("..", ".,", ":'", "-;", "i!", "r/", "t+", "uz", "co", "en",
        "ks", "OX", "HA", "NM", "W8", "%%", "#@", "@@")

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



def light_table(pixels, size):
    """Summed luminance for fast, constant-time patch averages."""
    table = [[0.0] * (size + 1)]
    for y in range(size):
        row, total = [0.0], 0
        for x in range(size):
            r, g, b = pixels[x, y]
            total += .26 * r + .62 * g + .12 * b
            row.append(total + table[-1][x + 1])
        table.append(row)
    return table


def sample(table, x, y, radius):
    last = len(table) - 1
    a, b = max(x - radius, 0), max(y - radius, 0)
    c, d = min(x + radius + 1, last), min(y + radius + 1, last)
    return (table[d][c] - table[d][a] - table[b][c] + table[b][a]) / ((c-a) * (d-b))


def portrait():
    rng = Random(27)
    with Image.open(SOURCE) as photo:
        if photo.size != (460, 460) or photo.mode != "RGB":
            raise ValueError("The silhouette is calibrated for the supplied 460px RGB portrait.")
        table = light_table(photo.load(), photo.width)

    for row in range(ROWS):
        y = int(TOP + (row + .5) * SIDE / ROWS)
        left, right = silhouette(y)
        cells = []
        for col in range(COLS):
            x = int(LEFT + (col + .5) * SIDE / COLS)
            if not left <= x <= right:
                cells.append((" ", 0))
                continue

            # Preserve tiny glints in the eyes without oversharpening the skin.
            fine = sample(table, x, y, 1)
            local = sample(table, x, y, 4)
            broad = sample(table, x, y, 11)
            detail = .54 * (fine - local) + .32 * (fine - broad)
            level = (fine + detail - 27) / 216
            if y < 135 and fine < 60:
                level = .22 + (fine - 10) / 88 + (fine - local) / 64
            if y > 318 and fine < 63:
                level = .15 + (fine - 18) / 120 + (fine - local) / 80
            if y > 315 and fine > 194:
                level *= .85
            # A slim cool rim keeps the dark hair distinct from the background.
            edge = min(x - left, right - x, y - 10)
            level = max(level, .58 * exp(-edge / 4.2))
            level = min(1, max(0, level + rng.uniform(-.012, .012)))
            glyph = rng.choice(RAMP[round(level * (len(RAMP) - 1))])
            cells.append((glyph, round(level * 11)))
        yield cells


def typeset(rows):
    """Batch the glyphs by tone. Explicit positions keep every letter on its cell."""
    shades = (".12", ".24", ".37", ".48", ".57", ".66", ".74", ".81",
              ".88", ".94", ".98", "1")
    width, height = 4 * SIZE / COLS, 4 * SIZE / ROWS
    groups = [[] for _ in shades]
    for index, row in enumerate(rows):
        y = round((index + .87) * height)
        for col, (letter, tone) in enumerate(row):
            if letter != " ":
                groups[tone].append((round(col * width), y, letter))
    lines = []
    for alpha, group in zip(shades, groups):
        if not group:
            continue
        xs, ys, chars = zip(*group)
        x = " ".join(map(str, xs))
        y = " ".join(map(str, ys))
        letters = escape("".join(chars), quote=False)
        lines.append(f'<text x="{x}" y="{y}" opacity="{alpha}">{letters}</text>')
    return "\n".join(lines)


def pixel_wave():
    """One moving gradient drives every square in both directions."""
    step = 6
    count = (SIZE + step - 1) // step
    origin = FRAME - (count * step - SIZE) // 2
    rng = Random(7243)
    batches = {}
    for row in range(count):
        y = origin + row * step
        for col in range(count):
            x = origin + col * step
            shift = 4 * rng.randint(-6, 6)
            # Offset the local gradient coordinates, then compensate in the
            # geometry so all tiles still meet on the same exact pixel grid.
            square = f"M{x} {y-shift}h{step}v{step}h-{step}Z"
            batches.setdefault(shift, []).append(square)

    return "\n".join(
        f'<path transform="translate(0 {shift})" d="{"".join(paths)}"/>'
        for shift, paths in sorted(batches.items())
    )


# One timing curve controls both edges of the mask and the highlight.
PASS = 6
TRAVEL = 660
CENTER = FRAME + SIZE / 2
FEATHER = 180
CURVE = ".38 .29 .62 .71"


def wave():
    """Two soft edges with zero slope as they reach each solid portrait."""
    stops = []
    span = TRAVEL + FEATHER
    # 24 samples per edge approximate a smoothstep without a visible knee.
    for reverse in (False, True):
        for i in range(25):
            u = i / 24
            blend = u * u * (3 - 2 * u)
            distance = (TRAVEL if reverse else 0) + u * FEATHER
            opacity = 1 - blend if reverse else blend
            stops.append(f'<stop offset="{distance/span:.6f}" stop-color="white" '
                         f'stop-opacity="{opacity:.6f}"/>')
    return "\n".join(stops)


STYLE = """
.ascii text{font:700 20px Consolas,"Liberation Mono",monospace;fill:url(#ice);
  font-variant-ligatures:none;text-rendering:geometricPrecision;stroke:url(#ice);stroke-width:.44}
@media(prefers-reduced-motion:reduce){.ascii .beam{display:none}}
"""


def draw(rows):
    ratio = SIZE / SIDE
    jpeg = b64encode(SOURCE.read_bytes()).decode("ascii")
    # Work at 4x scale to keep subpixel character placement consistent.
    letters = typeset(rows)
    # Align the middle of each fade with the beam. Both edges are outside
    # the frame during reset, including the maximum per-tile jitter.
    start = CENTER - TRAVEL / 2
    end = CENTER + TRAVEL / 2
    assert start + FEATHER / 2 + 24 < FRAME
    return f"""<g class="ascii">
<defs>
<style>{STYLE}</style>
<linearGradient id="ice" gradientUnits="userSpaceOnUse" x1="74" x2="1414" y1="0" y2="0">
  <stop stop-color="#54e6ff"/><stop offset=".34" stop-color="#dffaff"/>
  <stop offset=".62" stop-color="#fcfbff"/><stop offset="1" stop-color="#ae94ff"/>
</linearGradient>
<radialGradient id="shadow"><stop offset=".67" stop-color="#050c1c"/>
  <stop offset="1" stop-color="#050c1c" stop-opacity="0"/></radialGradient>
<clipPath id="framePhoto"><rect x="{FRAME}" y="{FRAME}" width="{SIZE}" height="{SIZE}" rx="20"/></clipPath>
<linearGradient id="wave" gradientUnits="userSpaceOnUse" x1="0" y1="{start-TRAVEL-FEATHER/2}" x2="0" y2="{start+FEATHER/2}">
{wave()}
  <animateTransform attributeName="gradientTransform" type="translate" calcMode="spline"
    values="0 0;0 {TRAVEL};0 {2*TRAVEL}" keyTimes="0;0.5;1" keySplines="{CURVE};{CURVE}"
    dur="{2*PASS}s" repeatCount="indefinite"/>
</linearGradient>
<linearGradient id="glow" x1="0" y1="0" x2="0" y2="1">
  <stop stop-color="#8fa7ff" stop-opacity="0"/>
  <stop offset=".22" stop-color="#87baff" stop-opacity=".022"/>
  <stop offset=".4" stop-color="#65dfff" stop-opacity=".078"/>
  <stop offset=".5" stop-color="#8fefff" stop-opacity=".102"/>
  <stop offset=".6" stop-color="#65dfff" stop-opacity=".078"/>
  <stop offset=".78" stop-color="#87baff" stop-opacity=".022"/>
  <stop offset="1" stop-color="#8fa7ff" stop-opacity="0"/>
</linearGradient>
<mask id="exposure" maskUnits="userSpaceOnUse" mask-type="alpha" x="0" y="0" width="420" height="420">
<g fill="url(#wave)" shape-rendering="crispEdges">
{pixel_wave()}
</g>
</mask>
</defs>
<ellipse fill="url(#shadow)" cx="210" cy="210" rx="247" ry="279"/>
<g clip-path="url(#framePhoto)">
<g transform="translate({FRAME} {FRAME}) scale(.25)">
{letters}
</g>
<g class="photo" mask="url(#exposure)">
<image x="{FRAME-LEFT*ratio:.4f}" y="{FRAME-TOP*ratio:.4f}" width="{460*ratio:.4f}" height="{460*ratio:.4f}"
  xlink:href="data:image/jpeg;base64,{jpeg}"/>
</g>
<rect class="beam" x="0" y="-76" width="420" height="152" fill="url(#glow)">
  <animateTransform attributeName="transform" type="translate" calcMode="spline"
    values="0 {start};0 {end}" keyTimes="0;1" keySplines="{CURVE}"
    dur="{PASS}s" repeatCount="indefinite"/>
</rect>
</g>
<path stroke="#71e6ff" fill="none" stroke-width="1.5" d="M43 17H17V43 M377 17H403V43 M43 403H17V377 M377 403H403V377"/>
</g>"""


def main():
    lines = list(portrait())
    art = draw(lines)
    template = (HERE / "header.svg").read_text(encoding="utf-8")
    banner = template.replace("<!-- portrait -->", '<g transform="translate(645 0)">\n' + art + "\n</g>")
    large = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 420 420" '
             'width="840" height="840" role="img" aria-label="Shreyansh Jain in ASCII and in his original photo">\n'
             '<rect width="420" height="420" rx="12" fill="#070c1c"/>\n' + art + "\n</svg>\n")
    for name, contents in (("shreyansh.svg", banner), ("ascii.svg", large)):
        (OUT / name).write_text(contents, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
