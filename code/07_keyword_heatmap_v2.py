"""
Stage 07 (protocol v0.4): keyword evolution heatmap, per cluster.

Reads:  data/processed/classified_v2.json
Writes: data/processed/keyword_heatmap_cluster_A.png
        data/processed/keyword_heatmap_cluster_B.png
        data/processed/keyword_frequencies_per_10k.csv

Adapts Duarte's Cosyne keyword-evolution method to the v0.4
bibliometric corpus. For each cluster (A_only and B_only):
  - For each year 2010-2025, concatenate title + reconstructed
    abstract of all papers in that cluster-year.
  - For each keyword, count literal occurrences in the combined
    text (hyphen/space and English/American normalisation matching
    the v0.4 pipeline).
  - Normalise per 10,000 words.
  - Row-normalise each keyword's trajectory to its own maximum
    across years.
  - Render as heatmap, YlOrBr colormap, keywords on y, years on x.

Rows where fewer than MIN_DISTINCT_PAPERS distinct papers in the
cluster mention the keyword anywhere in title+abstract across the
window are blanked (rendered grey, "no data"), because row
normalisation would otherwise turn a single paper into a dark cell.

Keyword ordering identical on both figures so they are directly
comparable: grouped by category, within-category sorted by
first-appearance year aggregated across both clusters.

Boundary papers excluded (analysis is per-cluster).
"""

import csv
import json
import re
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLASSIFIED = PROJECT_ROOT / "data" / "processed" / "classified_v2.json"
OUT_DIR = PROJECT_ROOT / "data" / "processed"
OUT_PNG_A = OUT_DIR / "keyword_heatmap_cluster_A.png"
OUT_PNG_B = OUT_DIR / "keyword_heatmap_cluster_B.png"
OUT_CSV = OUT_DIR / "keyword_frequencies_per_10k.csv"

YEAR_MIN = 2010
YEAR_MAX = 2025


# Keywords organised by category. Each entry: (display_label, [match_variants], category).
# Variants are matched as literal substrings after hyphen/space + en-US/en-GB
# normalisation, identical to the v0.4 text-filter logic.
KEYWORDS = [
    # ---- Cluster A signature ----
    ("rhythmic cognition", ["rhythmic cognition"], "A_sig"),
    ("neural entrainment", ["neural entrainment"], "A_sig"),
    ("phase-amplitude coupling", ["phase-amplitude coupling",
                                   "phase amplitude coupling"], "A_sig"),
    ("communication through coherence",
     ["communication through coherence"], "A_sig"),
    ("brain rhythms", ["brain rhythms"], "A_sig"),
    ("cortical oscillations", ["cortical oscillations"], "A_sig"),

    # ---- Cluster B signature ----
    ("hyperscanning", ["hyperscanning"], "B_sig"),
    ("inter-brain coupling", ["inter-brain coupling",
                               "inter brain coupling",
                               "interbrain coupling"], "B_sig"),
    ("inter-brain synchrony", ["inter-brain synchrony",
                                "inter brain synchrony",
                                "interbrain synchrony"], "B_sig"),
    ("interpersonal neural synchrony",
     ["interpersonal neural synchrony"], "B_sig"),
    ("brain-to-brain coupling", ["brain-to-brain coupling",
                                  "brain to brain coupling"], "B_sig"),
    ("neural synchronization", ["neural synchronization",
                                 "neural synchronisation"], "B_sig"),
    ("neural coupling", ["neural coupling"], "B_sig"),
    ("dual-brain", ["dual-brain", "dual brain"], "B_sig"),
    ("dual-EEG", ["dual-EEG", "dual EEG"], "B_sig"),
    ("hyper-brain", ["hyper-brain", "hyper brain"], "B_sig"),

    # ---- Modalities ----
    ("EEG", ["eeg", "electroencephalography"], "modality"),
    ("MEG", ["meg", "magnetoencephalography"], "modality"),
    ("fMRI", ["fmri", "functional magnetic resonance imaging"], "modality"),
    ("fNIRS", ["fnirs", "nirs", "functional near-infrared spectroscopy",
                "near-infrared spectroscopy"], "modality"),
    ("ECoG", ["ecog", "electrocorticography"], "modality"),
    ("iEEG", ["ieeg", "intracranial eeg", "seeg",
              "stereo-eeg", "stereo eeg"], "modality"),

    # ---- Cognitive constructs ----
    ("attention", ["attention"], "cognitive"),
    ("memory", ["memory"], "cognitive"),
    ("perception", ["perception"], "cognitive"),
    ("prediction", ["prediction"], "cognitive"),
    ("predictive coding", ["predictive coding"], "cognitive"),

    # ---- Social neuroscience ----
    ("social interaction", ["social interaction"], "social"),
    ("second-person neuroscience", ["second-person neuroscience",
                                     "second person neuroscience"], "social"),
    ("joint action", ["joint action"], "social"),
    ("cooperation", ["cooperation"], "social"),
    ("mother-infant", ["mother-infant", "mother infant"], "social"),
]

# Display order of categories (top to bottom in the heatmap)
CATEGORY_ORDER = ["A_sig", "B_sig", "modality", "cognitive", "social"]

# Threshold: keywords mentioned by fewer than this many distinct papers
# in the cluster have their row blanked in that cluster's heatmap.
MIN_DISTINCT_PAPERS = 3


def normalise(s):
    return re.sub(r"[\s\-]+", "", (s or "").lower())


def reconstruct_abstract(inverted_index):
    if not inverted_index:
        return ""
    pairs = []
    for w, ps in inverted_index.items():
        for p in ps:
            pairs.append((p, w))
    pairs.sort()
    return " ".join(w for _, w in pairs)


def count_term_in_text(variants, text_norm):
    """Total occurrences of any variant of this term in normalised text."""
    total = 0
    for v in variants:
        vn = normalise(v)
        if not vn:
            continue
        total += text_norm.count(vn)
    return total


def main():
    with open(CLASSIFIED, "r", encoding="utf-8") as f:
        data = json.load(f)
    records = data["records"]
    print(f"Loaded {len(records)} labeled papers from classified_v2.")

    # Per (cluster, year): keyword counts + total word count.
    counts = defaultdict(lambda: defaultdict(int))
    word_totals = defaultdict(int)
    paper_totals = defaultdict(int)
    # Per (cluster, keyword): set of distinct paper ids mentioning it
    papers_per_kw = defaultdict(set)

    years = list(range(YEAR_MIN, YEAR_MAX + 1))

    for r in records:
        label = r.get("label")
        if label not in ("A_only", "B_only"):
            continue  # boundary excluded
        year = r.get("publication_year")
        if year is None or year < YEAR_MIN or year > YEAR_MAX:
            continue
        full = r.get("_full") or {}
        title = r.get("title") or ""
        abstract = reconstruct_abstract(full.get("abstract_inverted_index"))
        text = title + " " + abstract
        text_norm = normalise(text)

        word_count = len(text.split())
        word_totals[(label, year)] += word_count
        paper_totals[(label, year)] += 1

        oaid = r.get("openalex_id") or r.get("dedup_key") or id(r)
        for kw_label, variants, _cat in KEYWORDS:
            n = count_term_in_text(variants, text_norm)
            if n:
                counts[(label, year)][kw_label] += n
                papers_per_kw[(label, kw_label)].add(oaid)

    # Per-10k-words frequency
    freq = {}
    for (cluster, year), wt in word_totals.items():
        for kw_label, _v, _c in KEYWORDS:
            c = counts[(cluster, year)].get(kw_label, 0)
            per10k = (c * 10000.0 / wt) if wt > 0 else 0.0
            freq[(cluster, year, kw_label)] = per10k

    # Keyword ordering: category groups, within-category by first-appearance
    # year aggregated across both clusters.
    first_year_combined = {}
    for kw_label, _v, _c in KEYWORDS:
        first = None
        for y in years:
            total = (counts[("A_only", y)].get(kw_label, 0)
                     + counts[("B_only", y)].get(kw_label, 0))
            if total > 0:
                first = y
                break
        first_year_combined[kw_label] = first if first is not None else YEAR_MAX + 1

    by_category = defaultdict(list)
    for kw_label, _v, cat in KEYWORDS:
        by_category[cat].append(kw_label)
    ordered_keywords = []
    for cat in CATEGORY_ORDER:
        block = sorted(by_category[cat],
                       key=lambda k: (first_year_combined[k], k))
        ordered_keywords.extend(block)

    def build_matrix(cluster):
        m_raw = np.zeros((len(ordered_keywords), len(years)), dtype=float)
        for i, kw in enumerate(ordered_keywords):
            for j, y in enumerate(years):
                m_raw[i, j] = freq.get((cluster, y, kw), 0.0)
        # Initialise normalised matrix with NaN so blanked rows render
        # as a distinct "no data" colour.
        m_norm = np.full_like(m_raw, np.nan)
        n_blanked = 0
        for i, kw in enumerate(ordered_keywords):
            n_distinct = len(papers_per_kw.get((cluster, kw), set()))
            if n_distinct < MIN_DISTINCT_PAPERS:
                n_blanked += 1
                continue
            row_max = m_raw[i].max()
            if row_max > 0:
                m_norm[i] = m_raw[i] / row_max
        print(f"  {cluster}: {n_blanked} keywords below "
              f"{MIN_DISTINCT_PAPERS}-distinct-papers threshold; "
              f"rows blanked.")
        return m_raw, m_norm

    print("\n--- Building per-cluster matrices ---")
    m_a_raw, m_a = build_matrix("A_only")
    m_b_raw, m_b = build_matrix("B_only")

    # Write CSV (raw per-10k values, both clusters)
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        header = ["keyword", "category", "cluster"] + [str(y) for y in years]
        w.writerow(header)
        kw_to_cat = {kw_label: cat for kw_label, _v, cat in KEYWORDS}
        for cluster, m_raw in (("A_only", m_a_raw), ("B_only", m_b_raw)):
            for i, kw in enumerate(ordered_keywords):
                row = [kw, kw_to_cat[kw], cluster] + [
                    f"{m_raw[i, j]:.4f}" for j in range(len(years))
                ]
                w.writerow(row)
    print(f"\nWrote per-10k frequency CSV to {OUT_CSV}")

    def render(matrix_norm, cluster_name, out_path):
        fig, ax = plt.subplots(figsize=(11, 10))
        cmap = plt.cm.YlOrBr.copy()
        cmap.set_bad(color="#e8e8e8", alpha=1.0)
        im = ax.imshow(matrix_norm, aspect="auto", cmap=cmap,
                       vmin=0, vmax=1, interpolation="nearest")

        ax.set_xticks(np.arange(len(years)))
        ax.set_xticklabels(years, rotation=45, ha="right", fontsize=9)
        ax.set_yticks(np.arange(len(ordered_keywords)))
        ax.set_yticklabels(ordered_keywords, fontsize=8)

        ax.set_xticks(np.arange(-0.5, len(years), 1), minor=True)
        ax.set_yticks(np.arange(-0.5, len(ordered_keywords), 1), minor=True)
        ax.grid(which="minor", color="#ffffff", linewidth=0.5)
        ax.tick_params(which="minor", bottom=False, left=False)

        running = 0
        for cat in CATEGORY_ORDER[:-1]:
            running += len(by_category[cat])
            ax.axhline(running - 0.5, color="#444444",
                       linewidth=0.8, alpha=0.7)

        ax.set_title(
            f"Keyword evolution: Cluster {cluster_name} "
            f"({YEAR_MIN}\u2013{YEAR_MAX})\n"
            f"Frequency per 10,000 words in title+abstract, "
            f"row-normalised by maximum",
            fontsize=11,
        )
        cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
        cbar.set_label("Relative frequency (row-normalised)",
                       fontsize=9)
        cbar.ax.tick_params(labelsize=8)

        plt.subplots_adjust(left=0.22, right=0.95, top=0.92, bottom=0.10)
        plt.savefig(out_path, dpi=200, bbox_inches="tight")
        plt.close(fig)
        print(f"Saved {out_path}")

    render(m_a, "A (rhythmic cognition)", OUT_PNG_A)
    render(m_b, "B (hyperscanning)", OUT_PNG_B)

    print("\n--- Corpus sizes (papers per cluster-year) ---")
    print(f"{'year':>5} {'A_papers':>9} {'A_words':>9} "
          f"{'B_papers':>9} {'B_words':>9}")
    for y in years:
        a_p = paper_totals[("A_only", y)]
        a_w = word_totals[("A_only", y)]
        b_p = paper_totals[("B_only", y)]
        b_w = word_totals[("B_only", y)]
        print(f"{y:>5} {a_p:>9} {a_w:>9} {b_p:>9} {b_w:>9}")


if __name__ == "__main__":
    main()