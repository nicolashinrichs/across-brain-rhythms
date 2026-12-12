"""
Stage 06b (protocol v0.4): bipartite scatter visualisation of
institutional A-vs-B fractional credit.

Reads:  data/processed/institutional_analysis_v2.json
Writes: data/processed/institutional_scatter_v2.png

Plots cross-field institutions (those with both A_only > 0 and
B_only > 0) on a log-log scatter: A_only_credit on x, B_only_credit
on y. Includes a faint dashed diagonal (A=B reference line).
Institutions with total credit >= 2 are plotted; those with total
credit >= 10 are numbered, with their names in a key.

Single-cluster institutions (899 A-only + 660 B-only) are not
plotted; they would lie on the axes and dilute the cross-field
question this scatter is answering. Supplementary Table S1 gives
their numbers.
"""

import json
from pathlib import Path

import matplotlib.pyplot as plt


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT = PROJECT_ROOT / "data" / "processed" / "institutional_analysis_v2.json"
OUTPUT_PNG = PROJECT_ROOT / "data" / "processed" / "institutional_scatter_v2.png"

PLOT_THRESHOLD = 2.0   # plot institutions with total_credit >= this
LABEL_THRESHOLD = 10.0  # label institutions with total_credit >= this


def main():
    with open(INPUT, "r", encoding="utf-8") as f:
        data = json.load(f)
    rows = data["rows"]

    # Cross-field only, above plot threshold
    cross = [r for r in rows
             if r["A_only_credit"] > 0
             and r["B_only_credit"] > 0
             and r["total_credit"] >= PLOT_THRESHOLD]
    print(f"Cross-field institutions plotted (>= {PLOT_THRESHOLD} total): "
          f"{len(cross)}")

    xs = [r["A_only_credit"] for r in cross]
    ys = [r["B_only_credit"] for r in cross]

    fig, ax = plt.subplots(figsize=(11, 8))

    # All cross-field points, light grey
    ax.scatter(xs, ys, s=20, alpha=0.5, color="#888888",
               edgecolor="none", zorder=2)

    # Highlight labelled points (>= LABEL_THRESHOLD), numbered.
    # Sort by total_credit descending so the largest contributor is "1".
    labelled = sorted(
        [r for r in cross if r["total_credit"] >= LABEL_THRESHOLD],
        key=lambda x: x["total_credit"], reverse=True,
    )
    if labelled:
        lxs = [r["A_only_credit"] for r in labelled]
        lys = [r["B_only_credit"] for r in labelled]
        ax.scatter(lxs, lys, s=50, color="#2E75B6",
                   edgecolor="black", linewidth=0.5, zorder=3)
        for i, r in enumerate(labelled, 1):
            ax.annotate(
                str(i),
                xy=(r["A_only_credit"], r["B_only_credit"]),
                xytext=(5, 3),
                textcoords="offset points",
                fontsize=9, fontweight="bold",
                color="#1A4F7A",
                zorder=4,
            )
    print(f"Institutions labelled (>= {LABEL_THRESHOLD} total): "
          f"{len(labelled)}")

    ax.set_xscale("log")
    ax.set_yscale("log")

    # Diagonal A=B reference, spans the visible range
    xmin = min(xs) * 0.8
    xmax = max(xs) * 1.2
    ymin = min(ys) * 0.8
    ymax = max(ys) * 1.2
    lo = min(xmin, ymin)
    hi = max(xmax, ymax)
    ax.plot([lo, hi], [lo, hi], "--",
            color="#cccccc", linewidth=1, zorder=1,
            label="A credit = B credit")

    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)

    ax.set_xlabel("Cluster A (rhythmic cognition) fractional credit",
                  fontsize=11)
    ax.set_ylabel("Cluster B (hyperscanning) fractional credit",
                  fontsize=11)
    ax.set_title(
        "Cross-field institutional contribution (v0.4 corpus)\n"
        f"{len(cross)} institutions with credit in both clusters and total credit of at least "
        f"{PLOT_THRESHOLD:g}, log-log scale",
        fontsize=12,
    )

    ax.grid(True, which="both", linestyle=":", linewidth=0.4,
            color="#dddddd", zorder=0)
    ax.legend(loc="lower right", fontsize=9, frameon=False)

    # Key mapping numbers to institution names.
    if labelled:
        legend_lines = [
            f"{i}. {r['institution_name']}"
            f"  ({r['country_code'] or '?'};"
            f" A={r['A_only_credit']:.1f}, B={r['B_only_credit']:.1f})"
            for i, r in enumerate(labelled, 1)
        ]
        legend_text = "\n".join(legend_lines)
        # Anchor inside the axes, lower-left region (where the plot
        # has empty space below the diagonal at low A and low B).
        ax.text(
            0.02, 0.02, legend_text,
            transform=ax.transAxes,
            fontsize=8, family="monospace",
            verticalalignment="bottom",
            horizontalalignment="left",
            bbox=dict(boxstyle="round,pad=0.5",
                      facecolor="white",
                      edgecolor="#cccccc", linewidth=0.5),
            zorder=5,
        )

    plt.subplots_adjust(left=0.08, right=0.95, top=0.92, bottom=0.10)
    plt.tight_layout()
    plt.savefig(OUTPUT_PNG, dpi=200, bbox_inches="tight")
    print(f"\nSaved scatter to {OUTPUT_PNG}")


if __name__ == "__main__":
    main()