"""Add a still pause at the start of every loop of a Platane/snk SVG."""

import re
import sys
from pathlib import Path

DURATION = re.compile(r"(\d+)ms")
KEYFRAMES = re.compile(r"@keyframes [\w-]+\{(?:[^{}]*\{[^{}]*\})*\}")
SELECTOR = re.compile(r"(?<=[{}])([\d.%,]+)\{")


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
        path.write_text(add_pause(path.read_text(), pause))
