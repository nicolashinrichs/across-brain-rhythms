"""
Stage 03 (protocol v0.4): check the labels and write the classified file.

In v0.4 each record already carries its final `label` from Stages 02b
and 02c (in v0.3, 03_classify.py assigned labels from the `clusters`
lists). This stage checks that every record has exactly one valid label
and that the counts match those recorded by Stage 02c, then writes the
classified file that Stages 04 to 07 read. It writes nothing if a check
fails.

Input:  data/interim/master_filtered_v2_section23.json (output of 02c)
Output: data/processed/classified_v2.json
"""

import json
from collections import Counter
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT = PROJECT_ROOT / "data" / "interim" / "master_filtered_v2_section23.json"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT = PROCESSED_DIR / "classified_v2.json"

VALID_LABELS = {"A_only", "B_only", "boundary"}


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    with open(INPUT, "r", encoding="utf-8") as f:
        env_in = json.load(f)
    records = env_in["records"]
    prov_in = env_in.get("provenance", {})
    total = len(records)
    print(f"Loaded {total} records from Stage 02c output.")

    # --- Re-affirm labels and count ---
    counts = Counter()
    unlabeled = []
    invalid_label = []

    for rec in records:
        label = rec.get("label")
        if not label:
            unlabeled.append(rec.get("openalex_id"))
            continue
        if label not in VALID_LABELS:
            invalid_label.append((rec.get("openalex_id"), label))
            continue
        counts[label] += 1

    print("\n--- Label counts ---")
    for lab in ("A_only", "B_only", "boundary"):
        print(f"  {lab:>8}: {counts.get(lab, 0)}")

    # --- Partition integrity ---
    print("\n--- Integrity check ---")
    summed = counts["A_only"] + counts["B_only"] + counts["boundary"]
    print(f"  Sum of labels:        {summed}")
    print(f"  Total records:        {total}")
    print(f"  Records unlabeled:    {len(unlabeled)}")
    print(f"  Records bad label:    {len(invalid_label)}")

    ok = (summed == total) and not unlabeled and not invalid_label
    if not ok:
        print("\nINTEGRITY CHECK FAILED. Not writing output.")
        if unlabeled:
            print(f"  Unlabeled OAIDs (first 5): {unlabeled[:5]}")
        if invalid_label:
            print(f"  Invalid labels (first 5): {invalid_label[:5]}")
        return
    print("  PASSED: every record has exactly one valid label; "
          "buckets sum to total.")

    # --- Cross-check vs Stage 02c provenance ---
    expected = prov_in.get("final_label_counts", {})
    if expected:
        print("\n--- Cross-check vs Stage 02c provenance ---")
        any_mismatch = False
        for lab in ("A_only", "B_only", "boundary"):
            here = counts.get(lab, 0)
            there = expected.get(lab, 0)
            status = "OK" if here == there else "MISMATCH"
            if status == "MISMATCH":
                any_mismatch = True
            print(f"  {lab}: stage03={here}  stage02c={there}  [{status}]")
        if any_mismatch:
            print("\nCROSS-CHECK MISMATCH. Not writing output.")
            print("Stage 02c and Stage 03 disagree; investigate.")
            return
        print("  All match Stage 02c.")
    else:
        print("\nNote: Stage 02c did not record final_label_counts; "
              "skipping cross-check.")

    # --- Write output ---
    envelope = {
        "provenance": {
            "stage": "03_classify_v2",
            "protocol_version": "v0.4 (amendment of v0.3)",
            "source": str(INPUT.name),
            "role": (
                "Checks the labels and passes the records through "
                "unchanged. In v0.4 the per-record label is assigned "
                "upstream by the text filter (Stage 02b) and the "
                "neural-recording modality filter (Stage 02c); this "
                "stage checks the partition and writes the classified "
                "file that later stages read."
            ),
            "total_papers": total,
            "label_counts": dict(counts),
            "upstream_dedup_provenance": {
                "cluster_A_source": "v0.3 extraction (unchanged vocabulary)",
                "cluster_B_source": "v0.4 extraction (expanded vocabulary; "
                                    "'two-brain' dropped by the text filter)",
            },
            "label_definition": (
                "Protocol v0.4: A_only / B_only / boundary, after "
                "no-abstract exclusion, hyphen/space and en-US/en-GB "
                "normalisation, PAC modality requirement (when PAC is "
                "the only Cluster A match), relabelling of boundary "
                "papers without a modality term as A_only, and the "
                "neural-recording modality filter."
            ),
        },
        "records": records,
    }
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2, ensure_ascii=False)
    print(f"\nWrote {total} labeled records to {OUTPUT}")


if __name__ == "__main__":
    main()