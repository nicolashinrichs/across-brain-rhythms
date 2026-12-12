"""
Stage 05b-i (protocol v0.4): in-corpus citation matrix.

Reads:  data/processed/classified_v2.json
Writes: data/processed/citation_matrix_v2.json

3x3 matrix (rows = citing label, cols = cited label) for the
v0.4 corpus, produced three ways:
  - articles_only   (citing paper type != "review")
  - reviews_only    (citing paper type == "review")
  - combined        (all)

Scope: in-corpus citations only; out-of-corpus citations are
Stage 05b-ii-a (05b_foundational_ranking_v2.py).

Prints the B_only paper that cites the most A_only papers, with those
papers, so the B-to-A direction can be checked by hand against its
reference list (Supplementary Appendix A.1).

The v0.3 matrix (citation_matrix.json) is kept unchanged for comparison.
"""

import json
from collections import defaultdict
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLASSIFIED = PROJECT_ROOT / "data" / "processed" / "classified_v2.json"
OUT = PROJECT_ROOT / "data" / "processed" / "citation_matrix_v2.json"

LABELS = ["A_only", "B_only", "boundary"]


def is_review(record):
    """Split rule: OpenAlex type field, same as v0.3."""
    full = record.get("_full") or {}
    return (full.get("type") or "").lower() == "review"


def empty_matrix():
    return {citing: {cited: 0 for cited in LABELS} for citing in LABELS}


def print_matrix(name, m):
    print(f"\n--- {name} ---")
    header = f"{'citing\\cited':>14} | " + " | ".join(f"{c:>9}" for c in LABELS)
    print(header)
    print("-" * len(header))
    for citing in LABELS:
        print(f"{citing:>14} | " + " | ".join(f"{m[citing][c]:>9}" for c in LABELS))


def main():
    with open(CLASSIFIED, "r", encoding="utf-8") as f:
        data = json.load(f)
    records = data["records"]
    print(f"Loaded {len(records)} labeled papers (v0.4 corpus).")

    id_to_label = {}
    for r in records:
        oaid = r.get("openalex_id")
        if oaid:
            id_to_label[oaid] = r["label"]

    m_articles = empty_matrix()
    m_reviews = empty_matrix()
    m_combined = empty_matrix()

    # For hand-verification
    b_paper_a_cites = defaultdict(list)
    b_paper_meta = {}

    for r in records:
        citing_label = r["label"]
        full = r.get("_full") or {}
        refs = full.get("referenced_works") or []
        review = is_review(r)

        for ref in refs:
            cited_label = id_to_label.get(ref)
            if cited_label is None:
                continue  # out-of-corpus, handled by 05b-ii-a v2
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

    print("\n--- v0.3 counts, for comparison ---")
    print("    combined        B->A=259  A->B=130   ratio 1.99 : 1")
    print("    articles_only   B->A=220  A->B=100   ratio 2.20 : 1")
    print("    reviews_only    B->A= 39  A->B= 30   ratio 1.30 : 1")

    bn = sum(1 for r in records if r["label"] == "boundary")
    print(f"\nBoundary set n={bn}: report boundary cells as raw counts only.")

    print("\n=== Hand-verification trace (v0.4 corpus) ===")
    if not b_paper_a_cites:
        print("No B_only -> A_only citations found; check the ID matching.")
    else:
        trace_id = max(b_paper_a_cites, key=lambda k: len(b_paper_a_cites[k]))
        title, ptype = b_paper_meta[trace_id]
        cited_ids = b_paper_a_cites[trace_id]
        print(f"Trace paper (B_only, citing the most A_only):")
        print(f"  Title : {title}")
        print(f"  Type  : {ptype}")
        print(f"  OAID  : {trace_id}")
        print(f"  Cites {len(cited_ids)} in-corpus A_only papers.")
        print(f"\n  Check by hand: open {trace_id} and confirm that 3-4 of the")
        print(f"  A_only papers below are in its reference list.")
        for cid in cited_ids[:12]:
            ct = next((rr.get("title") for rr in records
                       if rr.get("openalex_id") == cid), "?")
            print(f"    {cid}")
            print(f"      {ct}")
        if len(cited_ids) > 12:
            print(f"    ... and {len(cited_ids) - 12} more")

    envelope = {
        "provenance": {
            "stage": "05b-i_citation_matrix_v2",
            "protocol_version": "v0.4 (amendment of v0.3)",
            "scope": "in-corpus only; out-of-corpus is 05b-ii-a v2",
            "split_rule": "OpenAlex type field; type==review -> reviews",
            "source": "data/processed/classified_v2.json",
            "boundary_n": bn,
            "caveat": f"Boundary row/col cells fragile (small n={bn}).",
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