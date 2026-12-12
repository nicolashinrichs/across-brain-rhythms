"""
Stage 05b-ii-a (v0.3): out-of-corpus citation ranking (offline).

Ranks the works outside the corpus that corpus papers cite, by the
number of citing papers, split by citing label (citing papers inside
the window, cited works of any year). "Out of corpus" means a cited
OpenAlex ID that is not the openalex_id of any corpus paper; no
semantic judgement is applied. Bare OpenAlex IDs only; titles are
resolved only for v0.4, by 05b_foundational_ranking_v2.py.

Reads:  data/processed/classified.json
Writes: data/processed/foundational_citation_ranking.json
"""

import json
from collections import defaultdict
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLASSIFIED = PROJECT_ROOT / "data" / "processed" / "classified.json"
OUT = PROJECT_ROOT / "data" / "processed" / "foundational_citation_ranking.json"

TOP_N_PRINT = 30


def main():
    with open(CLASSIFIED, "r", encoding="utf-8") as f:
        data = json.load(f)
    records = data["records"]
    print(f"Loaded {len(records)} labeled papers.")

    in_corpus_ids = set()
    for r in records:
        oaid = r.get("openalex_id")
        if oaid:
            in_corpus_ids.add(oaid)

    # For each out-of-corpus cited ID: count distinct citing papers
    # per label. (Distinct papers, not raw citation events; a paper
    # citing the same work twice should count once.)
    cited_by = defaultdict(lambda: {"A_only": 0, "B_only": 0,
                                     "boundary": 0})

    for r in records:
        citing_label = r["label"]
        full = r.get("_full") or {}
        refs = full.get("referenced_works") or []
        # dedupe refs within this paper
        for ref in set(refs):
            if ref in in_corpus_ids:
                continue  # in-corpus -> handled by 05b-i, not here
            cited_by[ref][citing_label] += 1

    print(f"Distinct out-of-corpus works cited: {len(cited_by)}")

    rows = []
    for ref, c in cited_by.items():
        total = c["A_only"] + c["B_only"] + c["boundary"]
        # B share among A and B citations; boundary papers (n=9) are too few
        # for a ratio
        ab = c["A_only"] + c["B_only"]
        b_share = (c["B_only"] / ab) if ab > 0 else None
        rows.append({
            "cited_openalex_id": ref,
            "A_only": c["A_only"],
            "B_only": c["B_only"],
            "boundary": c["boundary"],
            "total": total,
            "b_share_of_AB": b_share,
        })

    by_total = sorted(rows, key=lambda x: x["total"], reverse=True)

    # "B-leaning foundational": cited by many B papers, by proportion,
    # with a minimum support so single-citation noise doesn't top it.
    MIN_SUPPORT = 5
    b_leaning = sorted(
        [r for r in rows
         if (r["A_only"] + r["B_only"]) >= MIN_SUPPORT
         and r["b_share_of_AB"] is not None],
        key=lambda x: (x["b_share_of_AB"], x["B_only"]),
        reverse=True,
    )
    a_leaning = sorted(
        [r for r in rows
         if (r["A_only"] + r["B_only"]) >= MIN_SUPPORT
         and r["b_share_of_AB"] is not None],
        key=lambda x: (x["b_share_of_AB"], x["A_only"]),
    )

    def show(title, ranked):
        print(f"\n--- {title} (top {TOP_N_PRINT}) ---")
        print(f"{'rank':>4} {'A':>5} {'B':>5} {'bnd':>4} "
              f"{'tot':>5} {'B-shr':>6}  cited_id")
        for i, r in enumerate(ranked[:TOP_N_PRINT], 1):
            bs = (f"{r['b_share_of_AB']:.2f}"
                  if r["b_share_of_AB"] is not None else "  -  ")
            print(f"{i:>4} {r['A_only']:>5} {r['B_only']:>5} "
                  f"{r['boundary']:>4} {r['total']:>5} {bs:>6}  "
                  f"{r['cited_openalex_id']}")

    show("MOST-CITED out-of-corpus works (by total corpus citations)",
         by_total)
    show(f"B-LEANING foundational (min {MIN_SUPPORT} A+B citations, "
         f"by B-share)", b_leaning)
    show(f"A-LEANING foundational (min {MIN_SUPPORT} A+B citations, "
         f"by A-share)", a_leaning)

    print("\nBare OpenAlex IDs; titles are not resolved for v0.3.")

    envelope = {
        "provenance": {
            "stage": "05b-ii-a_foundational_ranking",
            "operationalisation": (
                "Out-of-corpus = cited OpenAlex ID not equal to any "
                "in-corpus paper's openalex_id. Purely structural; no "
                "semantic judgement. Citing papers lie in the 2010-2025 "
                "window; cited works may be of any year."
            ),
            "min_support_for_share_lists": MIN_SUPPORT,
            "distinct_out_of_corpus_works": len(cited_by),
        },
        "by_total": by_total,
        "b_leaning": b_leaning,
        "a_leaning": a_leaning,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2, ensure_ascii=False)
    print(f"\nWrote ranking to {OUT}")


if __name__ == "__main__":
    main()