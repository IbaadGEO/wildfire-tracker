"""Draw the method figure in light and dark versions. Run from the repo root: python docs/method_figure.py"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

PINK = "#E8447A"
STEPS = [
    ("Hotspots", "VIIRS S-NPP 375 m\n4 countries\n2023 and 2024"),
    ("Daily clusters", "DBSCAN each day\n1.5 km apart\n3 hotspots or more"),
    ("Fire events", "join clusters\nwithin 1.5 km\nand 2 days"),
    ("Day one", "size, power, passes,\nnight share, and\nNASA POWER weather"),
    ("Label", "375 m cells burnt\nover the whole\nevent's life"),
    ("Rank new fires", "train on 2023\ntest on 2024\ntop 10% alert budget"),
]


def draw(ink, bg, path):
    fig, ax = plt.subplots(figsize=(13, 2.8))
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)
    ax.set_xlim(0, len(STEPS) * 2)
    ax.set_ylim(0, 2.2)
    ax.axis("off")
    for i, (title, body) in enumerate(STEPS):
        x = i * 2 + 0.1
        edge = PINK if i in (3, 4) else ink
        ax.add_patch(FancyBboxPatch((x, 0.2), 1.7, 1.8, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    fc=bg, ec=edge, lw=1.8))
        ax.text(x + 0.85, 1.55, title, ha="center", va="center", color=edge, fontsize=10.5, fontweight="bold")
        ax.text(x + 0.85, 0.85, body, ha="center", va="center", color=ink, fontsize=8.5, linespacing=1.4)
        if i < len(STEPS) - 1:
            ax.annotate("", xy=(x + 2.0, 1.1), xytext=(x + 1.75, 1.1),
                        arrowprops={"arrowstyle": "-|>", "color": ink, "lw": 1.4})
    ax.text(len(STEPS), 0.0, "Pink: the model only sees the day-one snapshot; the label comes from what happened after.",
            ha="center", va="bottom", color=ink, fontsize=8.5, style="italic")
    fig.savefig(path, format="svg", facecolor=bg, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    out = Path("docs/media")
    out.mkdir(parents=True, exist_ok=True)
    draw("#3A1C2B", "#ffffff", out / "method.svg")
    draw("#f3e6ec", "#0d1117", out / "method-dark.svg")
