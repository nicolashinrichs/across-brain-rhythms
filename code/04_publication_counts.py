"""
Stage 04 (v0.3): publication counts by cluster and year.

Reads data/processed/classified.json (output of Stage 03) and writes a
table of whole-paper counts per label (A_only, B_only, boundary) for
each publication year 2010-2025, with a printed check that the yearly
sums match the Stage 03 label totals.

Whole-paper counts are used at the cluster level; fractional counting
is used only in the institutional analysis (Stage 06).

Outputs:
  data/processed/publication_counts_by_year.csv

Years outside 2010-2025 (should not occur given the extraction filter,
but checked) are reported separately.
"""

import csv
import json
from collections import defaultdict
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLASSIFIED = PROJECT_ROOT / "data" / "processed" / "classified.json"
OUT_CSV = PROJECT_ROOT / "data" / "processed" / "publication_counts_by_year.csv"

YEAR_MIN = 2010
YEAR_MAX = 2025
LABELS = ["A_only", "B_only", "boundary"]


def main():
    with open(CLASSIFIED, "r", encoding="utf-8") as f:
        data = json.load(f)

    records = data["records"]
    prov = data.get("provenance", {})
    expected_totals = prov.get("label_counts", {})

    print(f"Loaded {len(records)} labeled papers from Stage 03.")

    # counts[year][label] -> int
    counts = defaultdict(lambda: defaultdict(int))
    out_of_range = []
    missing_year = []

    for rec in records:
        label = rec.get("label")
        year = rec.get("publication_year")

        if label not in LABELS:
            # Should be impossible after Stage 03, but fail loud if not.
            raise ValueError(
                f"Unexpected label {label!r} on "
                f"{rec.get('openalex_id', '(no id)')}"
            )

        if year is None:
            missing_year.append(rec.get("openalex_id"))
            continue
        if year < YEAR_MIN or year > YEAR_MAX:
            out_of_range.append((rec.get("openalex_id"), year))
            continue

        counts[year][label] += 1

    # --- Build the table ---
    print("\n--- Publication counts by year (whole-paper) ---")
    header = f"{'year':>6} | {'A_only':>8} | {'B_only':>8} | {'boundary':>9} | {'total':>7}"
    print(header)
    print("-" * len(header))

    label_totals = {lab: 0 for lab in LABELS}
    grand_total = 0
    rows = []
    for year in range(YEAR_MIN, YEAR_MAX + 1):
        a = counts[year]["A_only"]
        b = counts[year]["B_only"]
        bd = counts[year]["boundary"]
        row_total = a + b + bd
        label_totals["A_only"] += a
        label_totals["B_only"] += b
        label_totals["boundary"] += bd
        grand_total += row_total
        rows.append((year, a, b, bd, row_total))
        print(f"{year:>6} | {a:>8} | {b:>8} | {bd:>9} | {row_total:>7}")

    print("-" * len(header))
    print(f"{'TOTAL':>6} | {label_totals['A_only']:>8} | "
          f"{label_totals['B_only']:>8} | {label_totals['boundary']:>9} | "
          f"{grand_total:>7}")

    # --- Sanity / reconciliation ---
    print("\n--- Reconciliation vs Stage 03 ---")
    if missing_year:
        print(f"  Records with no publication_year: {len(missing_year)} "
              f"(excluded from table)")
    if out_of_range:
        print(f"  Records outside {YEAR_MIN}-{YEAR_MAX}: "
              f"{len(out_of_range)} (excluded from table)")
        for oaid, yr in out_of_range[:10]:
            print(f"    {yr}  {oaid}")

    all_ok = True
    for lab in LABELS:
        in_table = label_totals[lab]
        expected = expected_totals.get(lab)
        if expected is None:
            print(f"  {lab}: in-table={in_table} "
                  f"(no Stage 03 figure to compare)")
            continue
        # in-table may be < expected if some records had missing/OOR years
        excluded_for_lab = sum(
            1 for r in records
            if r.get("label") == lab and (
                r.get("publication_year") is None
                or not (YEAR_MIN <= r.get("publication_year", -1) <= YEAR_MAX)
            )
        )
        reconciled = in_table + excluded_for_lab
        status = "OK" if reconciled == expected else "MISMATCH"
        if status == "MISMATCH":
            all_ok = False
        print(f"  {lab}: in-table={in_table} + excluded="
              f"{excluded_for_lab} = {reconciled} "
              f"vs Stage03={expected} [{status}]")

    if not all_ok:
        print("\nRECONCILIATION MISMATCH. Not writing CSV.")
        print("Investigate before using these counts.")
        return
    print("  All labels reconcile (in-table + excluded = Stage 03 total).")

    # --- Write CSV ---
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["year", "A_only", "B_only", "boundary", "total"])
        for row in rows:
            w.writerow(row)
        w.writerow(["TOTAL", label_totals["A_only"],
                    label_totals["B_only"], label_totals["boundary"],
                    grand_total])

    print(f"\nWrote counts table to {OUT_CSV}")


if __name__ == "__main__":
    main()