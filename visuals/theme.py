"""Shared Matplotlib theme (Desert Sand / Olive Drab / Signal Yellow)."""
from __future__ import annotations

from types import SimpleNamespace

import matplotlib
from matplotlib.axes import Axes
from matplotlib.colors import LinearSegmentedColormap

from config import PALETTE

C = SimpleNamespace(**PALETTE)
MONO = "DejaVu Sans Mono"
LINE_COLORS = [C.olive, C.umber, C.olive_light, C.olive_dark, "#B08B5B"]  # yellow is reserved for highlights

HEAT_CMAP = LinearSegmentedColormap.from_list("dune_heat", [C.sand_card, C.sand_deep, C.olive_light, C.olive_dark])
OLIVE_CMAP = LinearSegmentedColormap.from_list("dune_olive", [C.olive_dark, C.olive, C.olive_light, C.sand_deep])


def apply_theme() -> None:
    """Install the theme into Matplotlib's global rcParams."""
    matplotlib.rcParams.update(
        {
            "figure.facecolor": C.sand_card,
            "figure.dpi": 110,
            "savefig.facecolor": C.sand_card,
            "axes.facecolor": C.sand_card,
            "axes.edgecolor": C.olive_light,
            "axes.labelcolor": C.text,
            "axes.titlecolor": C.olive_dark,
            "axes.titleweight": "bold",
            "axes.titlesize": 11,
            "axes.titlelocation": "left",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.color": C.olive_light,
            "grid.alpha": 0.35,
            "grid.linestyle": ":",
            "grid.linewidth": 0.7,
            "xtick.color": C.text,
            "ytick.color": C.text,
            "text.color": C.text,
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "legend.frameon": False,
            "legend.fontsize": 8,
            "lines.solid_capstyle": "round",
        }
    )


def style_axes(ax: Axes, grid: bool = True) -> None:
    """Apply per-axes style rules (no top/right spines, dotted grid)."""
    ax.set_facecolor(C.sand_card)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(C.olive_light)
    ax.tick_params(length=3, colors=C.text)
    ax.grid(grid, color=C.olive_light, alpha=0.35, linestyle=":", linewidth=0.7)
    ax.set_axisbelow(True)


def shades(k: int) -> list[tuple]:
    """k olive shades (dark -> light) for donut charts."""
    return [OLIVE_CMAP(i / max(k, 1)) for i in range(k)]
