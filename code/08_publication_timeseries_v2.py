"""
Stage 08 (protocol v0.4): stacked time-series of publication counts.

Reads:  data/processed/publication_counts_by_year_v2.csv
Writes: data/processed/publication_counts_stacked_v2.png

Single-panel stacked area chart, three series (A_only bottom,
B_only middle, boundary top), years 2010-2025. Shows the
combined corpus growth and each cluster's contribution to it
across the window.
"""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_CSV = PROJECT_ROOT / "data" / "processed" / "publication_counts_by_year_v2.csv"
OUTPUT_PNG = PROJECT_ROOT / "data" / "processed" / "publication_counts_stacked_v2.png"


# Series colours: A_only orange-brown, B_only teal-blue, boundary grey-purple.
COLOR_A = "#D67E2D"
COLOR_B = "#3B7A8C"
COLOR_BOUNDARY = "#8A6B8E"


def main():
    years = []
    a_vals = []
    b_vals = []
    bnd_vals = []

    with open(INPUT_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["year"] == "TOTAL":
                continue
            years.append(int(row["year"]))
            a_vals.append(int(row["A_only"]))
            b_vals.append(int(row["B_only"]))
            bnd_vals.append(int(row["boundary"]))

    print(f"Loaded {len(years)} years of publication counts.")
    print(f"Total A_only: {sum(a_vals)}, B_only: {sum(b_vals)}, "
          f"boundary: {sum(bnd_vals)}")

    fig, ax = plt.subplots(figsize=(10, 6))

    # Stack A at the bottom, B in the middle, boundary on top.
    ax.stackplot(
        years,
        a_vals, b_vals, bnd_vals,
        labels=["Cluster A only (rhythmic cognition)",
                "Cluster B only (hyperscanning)",
                "Boundary"],
        colors=[COLOR_A, COLOR_B, COLOR_BOUNDARY],
        edgecolor="white", linewidth=0.6, alpha=0.92,
    )

    ax.set_xlim(years[0], years[-1])
    ax.set_ylim(bottom=0)

    ax.set_xlabel("Publication year", fontsize=11)
    ax.set_ylabel("Number of papers", fontsize=11)
    ax.set_title(
        "Publications per year by cluster (v0.4 corpus)\n"
        f"{sum(a_vals) + sum(b_vals) + sum(bnd_vals)} papers across "
        f"{years[0]}\u2013{years[-1]}",
        fontsize=12,
    )

    ax.legend(loc="upper left", fontsize=10, frameon=False)
    ax.grid(True, axis="y", linestyle=":", linewidth=0.5,
            color="#cccccc", alpha=0.7)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Year ticks every 1 or 2 years depending on range
    step = 1 if (years[-1] - years[0]) <= 16 else 2
    ax.set_xticks(years[::step])
    ax.tick_params(axis="both", labelsize=10)

    plt.tight_layout()
    plt.savefig(OUTPUT_PNG, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figure to {OUTPUT_PNG}")


if __name__ == "__main__":
    main()