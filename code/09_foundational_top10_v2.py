"""
Stage 09 (protocol v0.4): top 10 most-cited foundational papers per cluster.

Reads:  data/processed/foundational_citation_ranking_v2.json
Writes: data/processed/foundational_top10_v2.png

Renders a two-panel figure: top panel shows the 10 out-of-corpus
works most cited by Cluster A papers, bottom panel shows the 10
most cited by Cluster B papers. Each panel: horizontal bar chart
sorted by citation count, with labels formatted as
"<first author> <year>: <truncated title>".

Source data is the foundational citation ranking produced by Stage
05b-ii-a, which already resolved the top entries' titles via the
OpenAlex API. Papers without resolved metadata are skipped (the
script reports if any are skipped).
"""

import json
import textwrap
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT = PROJECT_ROOT / "data" / "processed" / "foundational_citation_ranking_v2.json"
OUT_PNG = PROJECT_ROOT / "data" / "processed" / "foundational_top10_v2.png"

TOP_N = 10
TITLE_TRUNCATE = 60


def truncate_title(title, n):
    if not title:
        return "(untitled)"
    if len(title) <= n:
        return title
    return title[:n - 1].rstrip() + "\u2026"


def author_last_name(first_author):
    if not first_author:
        return "?"
    parts = first_author.strip().split()
    return parts[-1] if parts else "?"


def build_label(rec, resolved):
    """Compose 'LastName YYYY: short title' label."""
    meta = resolved.get(rec["cited_openalex_id"])
    if not meta:
        return None  # no resolved metadata; skip
    name = author_last_name(meta.get("first_author") or "")
    year = meta.get("year") or "?"
    title = truncate_title(meta.get("title") or "", TITLE_TRUNCATE)
    return f"{name} {year}: {title}"


def top_n_for_cluster(by_total, resolved, cluster_key, n):
    """
    cluster_key: 'A_only' or 'B_only'. Returns up to n rows with
    resolved labels, sorted by that cluster's citation count desc.
    """
    sorted_rows = sorted(by_total, key=lambda r: r[cluster_key],
                         reverse=True)
    out = []
    skipped = []
    for rec in sorted_rows:
        if rec[cluster_key] <= 0:
            break  # no more positive counts in this cluster
        label = build_label(rec, resolved)
        if label is None:
            skipped.append(rec["cited_openalex_id"])
            continue
        out.append((rec, label))
        if len(out) >= n:
            break
    return out, skipped


def main():
    with open(INPUT, "r", encoding="utf-8") as f:
        data = json.load(f)
    by_total = data["by_total"]
    resolved = data.get("resolved_titles", {})

    print(f"Loaded {len(by_total)} out-of-corpus cited works.")
    print(f"Resolved titles available for {len(resolved)} works.")

    a_top, a_skipped = top_n_for_cluster(by_total, resolved, "A_only", TOP_N)
    b_top, b_skipped = top_n_for_cluster(by_total, resolved, "B_only", TOP_N)

    print(f"\nCluster A top {TOP_N}: built {len(a_top)} rows, "
          f"skipped {len(a_skipped)} unresolved.")
    for rec, label in a_top:
        print(f"  A={rec['A_only']:>4} | {label}")

    print(f"\nCluster B top {TOP_N}: built {len(b_top)} rows, "
          f"skipped {len(b_skipped)} unresolved.")
    for rec, label in b_top:
        print(f"  B={rec['B_only']:>4} | {label}")

    if a_skipped or b_skipped:
        print(f"\nNote: skipped {len(a_skipped) + len(b_skipped)} "
              "candidate entries lacking resolved metadata. The script "
              "took the next-ranked resolvable entries to fill to 10.")

    # ---- Render ----
    fig, axes = plt.subplots(2, 1, figsize=(11, 9))
    A_COLOR = "#4A7BB7"
    B_COLOR = "#D7894A"

    for ax, top, color, cluster_label, count_key in (
        (axes[0], a_top, A_COLOR, "Cluster A (rhythmic cognition)", "A_only"),
        (axes[1], b_top, B_COLOR, "Cluster B (hyperscanning)", "B_only"),
    ):
        labels = [lbl for _, lbl in top]
        counts = [rec[count_key] for rec, _ in top]
        # Reverse so highest count is on top of the chart
        labels = labels[::-1]
        counts = counts[::-1]
        ypos = np.arange(len(counts))

        ax.barh(ypos, counts, color=color, edgecolor="black",
                linewidth=0.4, alpha=0.85)
        ax.set_yticks(ypos)
        ax.set_yticklabels(labels, fontsize=8.5)
        ax.set_xlabel("Citation count from cluster", fontsize=10)
        ax.set_title(f"{cluster_label}: top {len(counts)} "
                     f"out-of-corpus citations",
                     fontsize=11, fontweight="bold")
        ax.grid(axis="x", linestyle=":", linewidth=0.4,
                color="#cccccc", zorder=0)
        ax.set_axisbelow(True)

        # Annotate counts at end of each bar
        for i, c in enumerate(counts):
            ax.text(c + max(counts) * 0.01, i, str(c),
                    va="center", ha="left", fontsize=8.5,
                    color="#333333")

        # A little headroom for the annotations
        ax.set_xlim(0, max(counts) * 1.10)

    plt.tight_layout()
    plt.savefig(OUT_PNG, dpi=200, bbox_inches="tight")
    print(f"\nSaved figure to {OUT_PNG}")


if __name__ == "__main__":
    main()