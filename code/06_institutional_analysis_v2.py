"""
Stage 06 (protocol v0.4): institutional analysis.

Reads:  data/processed/classified_v2.json
Writes: data/processed/institutional_analysis_v2.csv
        data/processed/institutional_analysis_v2.json

Fractional counting at the institutional level: for each paper, the
distinct set of institutions appearing across all authorships is
identified; each institution gets 1/N_institutions credit (fractional
counting as in Gauffriau et al., 2008).

Each institution accumulates three separate fractional credits:
  - A_only credit  (from A_only papers it appears on)
  - B_only credit  (from B_only papers it appears on)
  - boundary credit (from boundary papers; a category of its own, not split between A and B)

Institution identity is taken from OpenAlex's authorships[].institutions[]
records (disambiguated by OpenAlex). OpenAlex's disambiguation is
imperfect; this is reported as a stated limitation in the paper.

Output CSV columns:
  institution_id, institution_name, country_code,
  A_only_credit, B_only_credit, boundary_credit, total_credit,
  A_share_of_AB, n_papers_distinct

Reconciliation: total fractional credit across institutions, per
label, must equal the count of papers in that label that have at
least one institution attached. Papers with zero attached
institutions are reported but excluded.
"""

import csv
import json
from collections import defaultdict
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLASSIFIED = PROJECT_ROOT / "data" / "processed" / "classified_v2.json"
OUT_CSV = PROJECT_ROOT / "data" / "processed" / "institutional_analysis_v2.csv"
OUT_JSON = PROJECT_ROOT / "data" / "processed" / "institutional_analysis_v2.json"

LABELS = ["A_only", "B_only", "boundary"]


def extract_institution_set(record):
    """
    Return a list of (institution_id, display_name, country_code)
    for the distinct set of institutions on this paper. Deduplicated
    by institution_id. Institutions with no id are skipped.
    """
    full = record.get("_full") or {}
    authorships = full.get("authorships") or []
    seen = {}
    for a in authorships:
        institutions = a.get("institutions") or []
        for inst in institutions:
            iid = inst.get("id")
            if not iid:
                continue
            if iid not in seen:
                seen[iid] = (
                    inst.get("display_name") or "",
                    inst.get("country_code") or "",
                )
    return [(iid, name, cc) for iid, (name, cc) in seen.items()]


def main():
    with open(CLASSIFIED, "r", encoding="utf-8") as f:
        data = json.load(f)
    records = data["records"]
    print(f"Loaded {len(records)} labeled papers from classified_v2.")

    # institution_id -> dict with name, country, and per-label credit + paper sets
    inst = {}

    papers_with_no_inst = {"A_only": 0, "B_only": 0, "boundary": 0}
    papers_with_inst = {"A_only": 0, "B_only": 0, "boundary": 0}

    for r in records:
        label = r.get("label")
        inst_set = extract_institution_set(r)

        if not inst_set:
            papers_with_no_inst[label] += 1
            continue

        papers_with_inst[label] += 1
        share = 1.0 / len(inst_set)
        for iid, name, cc in inst_set:
            if iid not in inst:
                inst[iid] = {
                    "id": iid,
                    "name": name,
                    "country": cc,
                    "credit": {"A_only": 0.0, "B_only": 0.0, "boundary": 0.0},
                    "papers": {"A_only": set(), "B_only": set(),
                                "boundary": set()},
                }
            inst[iid]["credit"][label] += share
            oaid = r.get("openalex_id") or r.get("dedup_key")
            inst[iid]["papers"][label].add(oaid)

    print(f"\nDistinct institutions across the corpus: {len(inst)}\n")

    # --- Reconciliation ---
    # Sum of fractional credit per label across institutions should equal
    # the number of papers in that label that had at least one institution.
    print("--- Reconciliation (sum of fractional credit = papers with institutions) ---")
    all_ok = True
    for lab in LABELS:
        total_credit = sum(rec["credit"][lab] for rec in inst.values())
        expected = papers_with_inst[lab]
        ok = abs(total_credit - expected) < 1e-6
        all_ok = all_ok and ok
        status = "OK" if ok else "MISMATCH"
        print(f"  {lab}: sum_credit={total_credit:.4f}  "
              f"papers_with_inst={expected}  [{status}]")
        if papers_with_no_inst[lab]:
            print(f"    (excluded: {papers_with_no_inst[lab]} "
                  f"{lab} papers with no institutions in OpenAlex)")
    if not all_ok:
        print("\nRECONCILIATION MISMATCH. Not writing output.")
        return

    # --- Build ranked rows ---
    rows = []
    for rec in inst.values():
        a = rec["credit"]["A_only"]
        b = rec["credit"]["B_only"]
        bd = rec["credit"]["boundary"]
        total = a + b + bd
        ab = a + b
        a_share = (a / ab) if ab > 0 else None
        n_distinct = len(rec["papers"]["A_only"]) + len(rec["papers"]["B_only"]) + len(rec["papers"]["boundary"])
        rows.append({
            "institution_id": rec["id"],
            "institution_name": rec["name"],
            "country_code": rec["country"],
            "A_only_credit": round(a, 4),
            "B_only_credit": round(b, 4),
            "boundary_credit": round(bd, 4),
            "total_credit": round(total, 4),
            "A_share_of_AB": (round(a_share, 4)
                              if a_share is not None else None),
            "n_papers_distinct": n_distinct,
        })

    by_total = sorted(rows, key=lambda x: x["total_credit"], reverse=True)

    def show_top(title, sorted_rows, n=20):
        print(f"\n--- {title} (top {n}) ---")
        print(f"{'rank':>4} {'A':>7} {'B':>7} {'bnd':>5} "
              f"{'tot':>7}  {'cc':>3}  institution")
        for i, r in enumerate(sorted_rows[:n], 1):
            print(f"{i:>4} {r['A_only_credit']:>7.2f} "
                  f"{r['B_only_credit']:>7.2f} {r['boundary_credit']:>5.2f} "
                  f"{r['total_credit']:>7.2f}  "
                  f"{r['country_code'] or '?':>3}  {r['institution_name']}")

    show_top("Most-contributing institutions overall", by_total, n=20)

    a_leading = sorted(
        [r for r in rows if r["A_only_credit"] >= 1.0],
        key=lambda x: x["A_only_credit"], reverse=True,
    )
    b_leading = sorted(
        [r for r in rows if r["B_only_credit"] >= 1.0],
        key=lambda x: x["B_only_credit"], reverse=True,
    )
    show_top("Top Cluster A contributors (>=1 fractional)", a_leading, n=15)
    show_top("Top Cluster B contributors (>=1 fractional)", b_leading, n=15)

    # Cross-field contributors: institutions with both A and B credit
    cross_field = [r for r in rows
                   if r["A_only_credit"] > 0 and r["B_only_credit"] > 0]
    cross_field_sorted = sorted(
        cross_field, key=lambda x: x["total_credit"], reverse=True,
    )
    print(f"\n--- Cross-field institutions (with both A>0 and B>0): "
          f"{len(cross_field)} of {len(rows)} ---")
    show_top("Cross-field institutions by total contribution",
             cross_field_sorted, n=20)

    # --- Aggregate disjointness metric ---
    # How many institutions specialise (one cluster dominates) vs
    # how many are cross-field?
    only_A = sum(1 for r in rows
                 if r["A_only_credit"] > 0 and r["B_only_credit"] == 0)
    only_B = sum(1 for r in rows
                 if r["B_only_credit"] > 0 and r["A_only_credit"] == 0)
    both_AB = len(cross_field)
    no_AB_only_bnd = sum(1 for r in rows
                         if r["A_only_credit"] == 0
                         and r["B_only_credit"] == 0)
    print(f"\n--- Disjointness summary ---")
    print(f"  Institutions contributing only to A_only:    {only_A}")
    print(f"  Institutions contributing only to B_only:    {only_B}")
    print(f"  Institutions contributing to both A and B:   {both_AB}")
    print(f"  Institutions only on boundary papers:        {no_AB_only_bnd}")
    print(f"  Total distinct institutions:                 {len(rows)}")

    # --- Write CSV ---
    fieldnames = ["institution_id", "institution_name", "country_code",
                  "A_only_credit", "B_only_credit", "boundary_credit",
                  "total_credit", "A_share_of_AB", "n_papers_distinct"]
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in by_total:
            w.writerow(r)
    print(f"\nWrote CSV to {OUT_CSV}")

    # --- Write JSON provenance ---
    envelope = {
        "provenance": {
            "stage": "06_institutional_analysis_v2",
            "protocol_version": "v0.4 (amendment of v0.3)",
            "source": str(CLASSIFIED.name),
            "counting_method": (
                "Paper-level fractional counting (Gauffriau et al., "
                "2008): each paper gives 1/N credit to each of its N "
                "distinct institutions (across all authorships)"
            ),
            "boundary_handling": (
                "Boundary papers contribute only to boundary credit "
                "(separate column), not split between A and B"
            ),
            "institution_source": (
                "OpenAlex authorships[].institutions[] disambiguated "
                "identifiers; the disambiguation is imperfect, a "
                "limitation stated in Supplementary Appendix A.1"
            ),
            "papers_with_no_institutions": papers_with_no_inst,
            "papers_with_institutions": papers_with_inst,
            "distinct_institutions": len(rows),
            "cross_field_institutions": both_AB,
        },
        "rows": by_total,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2, ensure_ascii=False)
    print(f"Wrote JSON provenance to {OUT_JSON}")


if __name__ == "__main__":
    main()