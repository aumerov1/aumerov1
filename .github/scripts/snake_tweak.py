"""Post-process a Platane/snk SVG: keep the snake on the grid and pause before every loop."""

import re
import sys
from pathlib import Path

CELL = 16
DURATION = re.compile(r"(\d+)ms")
KEYFRAMES = re.compile(r"@keyframes [\w-]+\{(?:[^{}]*\{[^{}]*\})*\}")
SELECTOR = re.compile(r"(?<=[{}])([\d.%,]+)\{")
CELL_RECT = re.compile(r'<rect class="c[^"]*" x="([\d.]+)" y="([\d.]+)"')
TRANSLATE = re.compile(r"translate\((-?[\d.]+)px,(-?[\d.]+)px\)")
VIEWBOX = re.compile(r'viewBox="(-?[\d.]+) (-?[\d.]+) ([\d.]+) ([\d.]+)" width="[^"]*" height="[^"]*"')


def clamp_to_grid(svg: str) -> str:
    cells = [(float(x), float(y)) for x, y in CELL_RECT.findall(svg)]
    viewbox = VIEWBOX.search(svg)
    if not cells or not viewbox:
        raise SystemExit("unrecognised snk SVG layout")
    # translate(0,0) puts the snake on the top-left cell.
    max_x = max(x for x, _ in cells) - min(x for x, _ in cells)
    max_y = max(y for _, y in cells) - min(y for _, y in cells)

    def clamp(m: re.Match) -> str:
        x = min(max(float(m[1]), 0), max_x)
        y = min(max(float(m[2]), 0), max_y)
        return f"translate({x:g}px,{y:g}px)"

    # Trim the off-grid margins above and beside the grid, but keep the progress bar below it.
    width = max_x + CELL
    height = float(viewbox[2]) + float(viewbox[4])
    svg = TRANSLATE.sub(clamp, svg)
    return VIEWBOX.sub(f'viewBox="0 0 {width:g} {height:g}" width="{width:g}" height="{height:g}"', svg, count=1)


def add_pause(svg: str, pause_ms: int) -> str:
    durations = set(DURATION.findall(svg))
    if len(durations) != 1:
        raise SystemExit(f"expected one shared animation duration, found {durations or 'none'}")
    old = int(durations.pop())
    new = old + pause_ms

    def shift(percent: str) -> str:
        return f"{(pause_ms + float(percent) / 100 * old) / new * 100:.3f}".rstrip("0").rstrip(".") + "%"

    def fix_selector(m: re.Match) -> str:
        stops = []
        for stop in m[1].split(","):
            value = stop.rstrip("%")
            # Hold the 0% frame through the pause instead of interpolating into it.
            stops += ["0%", shift(value)] if float(value) == 0 else [shift(value)]
        return ",".join(stops) + "{"

    svg = KEYFRAMES.sub(lambda m: SELECTOR.sub(fix_selector, m[0]), svg)
    return svg.replace(f"{old}ms", f"{new}ms")


if __name__ == "__main__":
    pause = int(sys.argv[1])
    for path in map(Path, sys.argv[2:]):
        path.write_text(add_pause(clamp_to_grid(path.read_text()), pause))
