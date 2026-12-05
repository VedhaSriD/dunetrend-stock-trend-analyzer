"""Generate assets/contour_bg.svg (topographic contour pattern) and logo.svg."""
from __future__ import annotations

import math
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def contour_svg(width: int = 1200, height: int = 800, rings: int = 16) -> str:
    paths = []
    for cx, cy, phase, base in ((300, 260, 0.4, 28), (900, 560, 1.7, 24), (620, 120, 2.9, 18)):
        for k in range(1, rings + 1):
            r0 = base * k
            pts = []
            for step in range(121):
                t = 2 * math.pi * step / 120
                r = r0 * (1 + 0.10 * math.sin(3 * t + phase + k * 0.05) + 0.05 * math.sin(5 * t + 2 * phase))
                pts.append(f"{cx + r * math.cos(t):.1f},{cy + r * 0.72 * math.sin(t):.1f}")
            paths.append(f'<polyline points="{" ".join(pts)}"/>')
    body = "".join(paths)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" preserveAspectRatio="xMidYMid slice">'
        f'<g fill="none" stroke="#5E6B2F" stroke-opacity="0.16" stroke-width="1.2">{body}</g></svg>'
    )


LOGO = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" rx="14" fill="#5E6B2F"/>'
    '<path d="M6 46 C16 30 24 30 32 40 C40 50 48 44 58 24 L58 58 L6 58 Z" fill="#EDC9AF"/>'
    '<polyline points="8,40 20,28 30,34 42,20 56,14" fill="none" stroke="#F6E8D6" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="56" cy="14" r="5" fill="#FFC400" stroke="#434D20" stroke-width="1.5"/></svg>'
)


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "contour_bg.svg").write_text(contour_svg(), encoding="utf-8")
    (ASSETS / "logo.svg").write_text(LOGO, encoding="utf-8")
    print("assets written")


if __name__ == "__main__":
    main()
