"""
Stage 05b-i (v0.3): in-corpus citation matrix.

In-corpus 3x3 citation matrix (rows = citing label, cols = cited label),
produced three ways per the protocol's reviews-separate requirement:
  - articles_only   (citing paper type != "review")
  - reviews_only    (citing paper type == "review")
  - combined        (all)

Split rule: OpenAlex `type` field, exactly as used by the extraction
inclusion filter. type == "review" -> reviews; else -> articles.

Scope: in-corpus citations only; citations to works outside the corpus
are Stage 05b-ii-a (05b_foundational_ranking.py).

Prints the B_only paper that cites the most A_only papers, with those
papers, so the B-to-A direction can be checked by hand against OpenAlex.

Reads:  data/processed/classified.json
Writes: data/processed/citation_matrix.json
"""

import json
from collections import defaultdict
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLASSIFIED = PROJECT_ROOT / "data" / "processed" / "classified.json"
OUT = PROJECT_ROOT / "data" / "processed" / "citation_matrix.json"

LABELS = ["A_only", "B_only", "boundary"]


def is_review(record):
    """Split rule: OpenAlex type field. type == 'review' -> review."""
    full = record.get("_full") or {}
    return (full.get("type") or "").lower() == "review"


def empty_matrix():
    return {citing: {cited: 0 for cited in LABELS} for citing in LABELS}


def print_matrix(name, m):
    print(f"\n--- {name} ---")
    print(f"{'citing\\cited':>14} | "
          + " | ".join(f"{c:>9}" for c in LABELS))
    print("-" * 56)
    for citing in LABELS:
        print(f"{citing:>14} | "
              + " | ".join(f"{m[citing][c]:>9}" for c in LABELS))


def main():
    with open(CLASSIFIED, "r", encoding="utf-8") as f:
        data = json.load(f)
    records = data["records"]
    print(f"Loaded {len(records)} labeled papers.")

    id_to_label = {}
    for r in records:
        oaid = r.get("openalex_id")
        if oaid:
            id_to_label[oaid] = r["label"]

    m_articles = empty_matrix()
    m_reviews = empty_matrix()
    m_combined = empty_matrix()

    # For hand-verification: track, per B_only paper, its A_only citations.
    b_paper_a_cites = defaultdict(list)  # openalex_id -> [cited A ids]
    b_paper_meta = {}                    # openalex_id -> (title, type)

    for r in records:
        citing_label = r["label"]
        full = r.get("_full") or {}
        refs = full.get("referenced_works") or []
        review = is_review(r)

        for ref in refs:
            cited_label = id_to_label.get(ref)
            if cited_label is None:
                continue  # out-of-corpus -> Stage 05b-ii, not here
            m_combined[citing_label][cited_label] += 1
            if review:
                m_reviews[citing_label][cited_label] += 1
            else:
                m_articles[citing_label][cited_label] += 1

            if citing_label == "B_only" and cited_label == "A_only":
                oaid = r.get("openalex_id")
                b_paper_a_cites[oaid].append(ref)
                b_paper_meta[oaid] = (
                    r.get("title"),
                    (full.get("type") or "?"),
                )

    print_matrix("COMBINED (all citing papers)", m_combined)
    print_matrix("ARTICLES ONLY (type != review)", m_articles)
    print_matrix("REVIEWS ONLY (type == review)", m_reviews)

    # --- B->A and A->B counts, all three ways ---
    def ba_ab(m):
        return m["B_only"]["A_only"], m["A_only"]["B_only"]

    print("\n--- Cross-cluster counts (B_only->A_only : A_only->B_only) ---")
    for name, m in (("combined", m_combined),
                    ("articles_only", m_articles),
                    ("reviews_only", m_reviews)):
        ba, ab = ba_ab(m)
        if ab == 0 and ba == 0:
            r_txt = "both zero"
        elif ab == 0:
            r_txt = f"A->B is zero (B->A = {ba})"
        else:
            r_txt = f"{ba/ab:.2f} : 1"
        print(f"  {name:>14}: B->A={ba:>5}  A->B={ab:>5}   ratio {r_txt}")

    bn = sum(1 for r in records if r["label"] == "boundary")
    print(f"\nBoundary set n={bn}: report boundary cells as raw counts only.")

    # --- hand-verification trace ---
    print("\n=== Hand-verification trace ===")
    if not b_paper_a_cites:
        print("No B_only->A_only citations found; check the ID matching.")
    else:
        # Pick the B_only paper with the most A_only citations.
        trace_id = max(b_paper_a_cites, key=lambda k: len(b_paper_a_cites[k]))
        title, ptype = b_paper_meta[trace_id]
        cited_ids = b_paper_a_cites[trace_id]
        print(f"Trace paper (B_only, the one citing the most A_only):")
        print(f"  Title : {title}")
        print(f"  Type  : {ptype}")
        print(f"  OAID  : {trace_id}")
        print(f"  It cites {len(cited_ids)} in-corpus A_only papers.")
        print(f"\n  Check by hand: open {trace_id} on openalex.org and confirm that")
        print(f"  3-4 of these {len(cited_ids)} A_only papers are in its reference list:")
        for cid in cited_ids[:12]:
            ct = next((rr.get("title") for rr in records
                       if rr.get("openalex_id") == cid), "?")
            print(f"    {cid}")
            print(f"      {ct}")
        if len(cited_ids) > 12:
            print(f"    ... and {len(cited_ids) - 12} more")

    # --- Write output ---
    envelope = {
        "provenance": {
            "stage": "05b-i_citation_matrix",
            "scope": "in-corpus only; foundational/out-of-corpus is 05b-ii",
            "split_rule": "OpenAlex type field; type==review -> reviews",
            "source": "data/processed/classified.json",
            "boundary_n": bn,
            "caveat": "Boundary row/col cells fragile (small n).",
        },
        "matrices": {
            "combined": m_combined,
            "articles_only": m_articles,
            "reviews_only": m_reviews,
        },
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2, ensure_ascii=False)
    print(f"\nWrote matrices to {OUT}")
    print("\nCheck the trace above by hand before using the matrix.")


if __name__ == "__main__":
    main()