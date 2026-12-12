"""
Stage 08 (protocol v0.4): citation flow visualisation.

Reads:  data/processed/citation_matrix_v2.json
Writes: data/processed/citation_flow_v2.png

Renders a Sankey-style figure showing the six off-diagonal flows
between A_only, B_only, and boundary in the articles-only citation
matrix. Within-cluster diagonals are reported numerically below the
figure but not drawn as ribbons (they dominate the off-diagonals
visually).

Three nodes on each side. Ribbon thickness proportional to count.
Left column = citing cluster; right column = cited cluster. A flow
from left-A to right-B encodes "A_only papers citing B_only papers."
"""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT = PROJECT_ROOT / "data" / "processed" / "citation_matrix_v2.json"
OUT_PNG = PROJECT_ROOT / "data" / "processed" / "citation_flow_v2.png"

LABELS = ["A_only", "B_only", "boundary"]
LABEL_DISPLAY = {
    "A_only": "Cluster A\n(rhythmic cognition)",
    "B_only": "Cluster B\n(hyperscanning)",
    "boundary": "Boundary",
}
NODE_COLORS = {
    "A_only": "#4A7BB7",      # blue
    "B_only": "#D7894A",      # orange-brown
    "boundary": "#6B6B6B",    # neutral grey
}


def cubic_ribbon(ax, x0, y0a, y0b, x1, y1a, y1b, color, alpha=0.55):
    """
    Draw a filled cubic-Bezier ribbon between two vertical edges.
    Edge 0 is at x=x0 spanning y0a..y0b; edge 1 is at x=x1 spanning
    y1a..y1b. Both edges run top-to-bottom (y0a > y0b, y1a > y1b).
    """
    # Top curve: from (x0, y0a) to (x1, y1a)
    mid = (x0 + x1) / 2.0
    n = 60
    t = np.linspace(0, 1, n)
    # Cubic Bezier with horizontal handles at the midpoint
    top_x = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * mid \
        + 3 * (1 - t) * t ** 2 * mid + t ** 3 * x1
    top_y = (1 - t) ** 3 * y0a + 3 * (1 - t) ** 2 * t * y0a \
        + 3 * (1 - t) * t ** 2 * y1a + t ** 3 * y1a
    bot_x = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * mid \
        + 3 * (1 - t) * t ** 2 * mid + t ** 3 * x1
    bot_y = (1 - t) ** 3 * y0b + 3 * (1 - t) ** 2 * t * y0b \
        + 3 * (1 - t) * t ** 2 * y1b + t ** 3 * y1b
    # Build a single polygon: top curve forward, bottom curve reversed.
    xs = np.concatenate([top_x, bot_x[::-1]])
    ys = np.concatenate([top_y, bot_y[::-1]])
    poly = mpatches.Polygon(np.column_stack([xs, ys]),
                            closed=True, facecolor=color,
                            edgecolor="none", alpha=alpha, zorder=2)
    ax.add_patch(poly)


def main():
    with open(INPUT, "r", encoding="utf-8") as f:
        data = json.load(f)
    m = data["matrices"]["articles_only"]
    print("Articles-only citation matrix (loaded):")
    for citing in LABELS:
        for cited in LABELS:
            print(f"  {citing} -> {cited:>9}: {m[citing][cited]:>6}")

    # Off-diagonal flows only
    flows = []
    for citing in LABELS:
        for cited in LABELS:
            if citing == cited:
                continue
            flows.append({
                "src": citing,
                "dst": cited,
                "count": m[citing][cited],
            })
    # Drop zeros for visual cleanliness
    flows = [f for f in flows if f["count"] > 0]
    flows_sorted_by_size = sorted(flows, key=lambda f: -f["count"])

    print("\nOff-diagonal flows (the only ones drawn):")
    for f in flows_sorted_by_size:
        print(f"  {f['src']:>9} -> {f['dst']:>9}: {f['count']}")

    # ----- Layout -----
    # Two columns of nodes. Each node's height proportional to its
    # total off-diagonal flow (out on left side, in on right side).
    out_total = {lab: sum(f["count"] for f in flows if f["src"] == lab)
                 for lab in LABELS}
    in_total = {lab: sum(f["count"] for f in flows if f["dst"] == lab)
                for lab in LABELS}

    # Each side's node heights normalised so the sum spans roughly
    # 0.7 of the figure's vertical range, with gaps between nodes.
    total_per_side = sum(out_total.values())
    HEIGHT_BUDGET = 0.78
    GAP = 0.04
    USABLE = HEIGHT_BUDGET - 2 * GAP   # two gaps between three nodes
    scale_left = USABLE / total_per_side
    scale_right = USABLE / sum(in_total.values())

    NODE_W = 0.05
    X_LEFT = 0.20
    X_RIGHT = 0.80
    Y_TOP = 0.92

    # Left nodes (citing side)
    left_nodes = {}
    y = Y_TOP
    for lab in LABELS:
        h = out_total[lab] * scale_left
        left_nodes[lab] = (X_LEFT, y, NODE_W, h)
        y -= h + GAP

    # Right nodes (cited side)
    right_nodes = {}
    y = Y_TOP
    for lab in LABELS:
        h = in_total[lab] * scale_right
        right_nodes[lab] = (X_RIGHT, y, NODE_W, h)
        y -= h + GAP

    # For each node, distribute its outgoing/incoming flows along its
    # edge in order. Sort flows for each source by destination order,
    # for each destination by source order, so ribbons don't cross
    # unnecessarily.
    src_offsets = {lab: 0.0 for lab in LABELS}
    dst_offsets = {lab: 0.0 for lab in LABELS}

    # Sort flows by source-then-destination index for stable stacking
    label_idx = {lab: i for i, lab in enumerate(LABELS)}
    flows_stacked = sorted(flows, key=lambda f: (label_idx[f["src"]],
                                                  label_idx[f["dst"]]))

    fig, ax = plt.subplots(figsize=(11, 7))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    for lab, (x, y, w, h) in left_nodes.items():
        rect = mpatches.Rectangle((x, y - h), w, h,
                                   facecolor=NODE_COLORS[lab],
                                   edgecolor="black", linewidth=0.5,
                                   zorder=3)
        ax.add_patch(rect)
        # Label to the left
        ax.text(x - 0.015, y - h / 2, LABEL_DISPLAY[lab],
                ha="right", va="center", fontsize=10)
    for lab, (x, y, w, h) in right_nodes.items():
        rect = mpatches.Rectangle((x, y - h), w, h,
                                   facecolor=NODE_COLORS[lab],
                                   edgecolor="black", linewidth=0.5,
                                   zorder=3)
        ax.add_patch(rect)
        # Label to the right
        ax.text(x + w + 0.015, y - h / 2, LABEL_DISPLAY[lab],
                ha="left", va="center", fontsize=10)

    for f in flows_stacked:
        src, dst, count = f["src"], f["dst"], f["count"]
        h_left = count * scale_left
        h_right = count * scale_right

        x0, y0_top, w0, _ = left_nodes[src]
        x0_edge = x0 + w0  # right edge of left node
        y0a = y0_top - src_offsets[src]      # top of this ribbon
        y0b = y0a - h_left                    # bottom of this ribbon
        src_offsets[src] += h_left

        x1, y1_top, _, _ = right_nodes[dst]
        x1_edge = x1                          # left edge of right node
        y1a = y1_top - dst_offsets[dst]
        y1b = y1a - h_right
        dst_offsets[dst] += h_right

        # ribbon in the source colour, faded
        cubic_ribbon(ax, x0_edge, y0a, y0b, x1_edge, y1a, y1b,
                     NODE_COLORS[src], alpha=0.45)

        # Label the ribbon at its source end (near the left node),
        # offset slightly to the right so it sits just inside the
        # ribbon. Source-side labelling avoids midpoint crossings
        # between symmetric flows (A->B vs B->A, etc.).
        label_x = x0_edge + 0.025
        label_y = (y0a + y0b) / 2
        # Annotate "→destination" alongside the count to disambiguate
        # multiple flows leaving the same source.
        dst_short = {"A_only": "A", "B_only": "B",
                     "boundary": "bnd"}[dst]
        ax.text(label_x, label_y, f"\u2192{dst_short}: {count}",
                ha="left", va="center", fontsize=9,
                bbox=dict(boxstyle="round,pad=0.25",
                          facecolor="white",
                          edgecolor="#bbbbbb", linewidth=0.4,
                          alpha=0.92),
                zorder=4)

    ax.text(X_LEFT + NODE_W / 2, 0.97, "Citing",
            ha="center", va="bottom", fontsize=11, fontweight="bold")
    ax.text(X_RIGHT + NODE_W / 2, 0.97, "Cited",
            ha="center", va="bottom", fontsize=11, fontweight="bold")
    ax.text(0.5, 0.99,
            "Cross-cluster citation flow (articles only, v0.4)",
            ha="center", va="top", fontsize=13, fontweight="bold")
    ax.text(0.5, 0.05,
            "Within-cluster citations (not shown): "
            f"A→A {m['A_only']['A_only']}, "
            f"B→B {m['B_only']['B_only']}, "
            f"boundary→boundary {m['boundary']['boundary']}",
            ha="center", va="top", fontsize=9, style="italic",
            color="#555555")

    plt.subplots_adjust(left=0.02, right=0.98, top=0.96, bottom=0.04)
    plt.savefig(OUT_PNG, dpi=200, bbox_inches="tight")
    print(f"\nSaved citation-flow figure to {OUT_PNG}")


if __name__ == "__main__":
    main()