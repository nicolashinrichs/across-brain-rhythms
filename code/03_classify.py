"""
Stage 03: Final cluster assignment.

Reads data/interim/master_deduplicated.json (output of Stage 02), where
each unique paper already carries a "clusters" list of {"A"}, {"B"}, or
{"A","B"} (serialised as sorted lists). Assigns one final label per
paper and writes the classified dataset.

Label mapping (protocol v0.3):
    ["A"]       -> "A_only"     (Cluster A only)
    ["B"]       -> "B_only"     (Cluster B only)
    ["A", "B"]  -> "boundary"   (matched both core queries)

Records matching neither cluster do not exist here by construction
(both source corpora contain only matches).

This script performs an independent partition-integrity check before
writing: every record receives exactly one label, the three buckets
sum to the total, and no record is left unlabelled. This is the last
verification point before any analysis consumes the data.

Output: data/processed/classified.json
"""

import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INTERIM = PROJECT_ROOT / "data" / "interim" / "master_deduplicated.json"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


LABEL_MAP = {
    ("A",): "A_only",
    ("B",): "B_only",
    ("A", "B"): "boundary",
}


def classify_one(record):
    """
    Return the final label for a record based on its clusters list.
    Raises ValueError on any unexpected clusters value, so a data
    problem stops the run here, before any analysis reads the data.
    """
    clusters = record.get("clusters")
    if clusters is None:
        raise ValueError(
            f"Record has no 'clusters' field: "
            f"{record.get('openalex_id', '(no id)')}"
        )
    key = tuple(sorted(clusters))
    if key not in LABEL_MAP:
        raise ValueError(
            f"Unexpected clusters value {clusters} on record "
            f"{record.get('openalex_id', '(no id)')}"
        )
    return LABEL_MAP[key]


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    with open(INTERIM, "r", encoding="utf-8") as f:
        data = json.load(f)

    records = data["records"]
    total = len(records)
    print(f"Loaded {total} unique papers from Stage 02 output.")

    counts = {"A_only": 0, "B_only": 0, "boundary": 0}
    for rec in records:
        label = classify_one(rec)
        rec["label"] = label
        counts[label] += 1

    # --- Independent partition-integrity check ---
    print("\n--- Label counts ---")
    print(f"  A_only:   {counts['A_only']}")
    print(f"  B_only:   {counts['B_only']}")
    print(f"  boundary: {counts['boundary']}")

    summed = counts["A_only"] + counts["B_only"] + counts["boundary"]
    print("\n--- Integrity check ---")
    print(f"  Sum of labels:        {summed}")
    print(f"  Total records:        {total}")

    labeled = sum(1 for r in records if r.get("label"))
    print(f"  Records with a label: {labeled}")

    ok = (summed == total) and (labeled == total)
    if not ok:
        print("\nINTEGRITY CHECK FAILED. Not writing output.")
        print("Investigate before proceeding to any analysis.")
        return
    print("  PASSED: every record has exactly one label; "
          "buckets sum to total.")

    # Cross-check against Stage 02's reported figures, if present.
    prov_in = data.get("provenance", {})
    expected = {
        "A_only": prov_in.get("cluster_A_only"),
        "B_only": prov_in.get("cluster_B_only"),
        "boundary": prov_in.get("boundary"),
    }
    if all(v is not None for v in expected.values()):
        print("\n--- Cross-check vs Stage 02 provenance ---")
        for k in ("A_only", "B_only", "boundary"):
            match = "OK" if counts[k] == expected[k] else "MISMATCH"
            print(f"  {k}: stage03={counts[k]} "
                  f"stage02={expected[k]} [{match}]")
        if any(counts[k] != expected[k]
               for k in ("A_only", "B_only", "boundary")):
            print("\nCROSS-CHECK MISMATCH. Not writing output.")
            print("Stage 02 and Stage 03 disagree; investigate.")
            return
        print("  All match Stage 02.")

    out_path = PROCESSED_DIR / "classified.json"
    envelope = {
        "provenance": {
            "stage": "03_classify",
            "source": "data/interim/master_deduplicated.json",
            "cluster_A_source_timestamp":
                prov_in.get("cluster_A_source_timestamp"),
            "cluster_B_source_timestamp":
                prov_in.get("cluster_B_source_timestamp"),
            "total_papers": total,
            "label_counts": counts,
            "label_definition": (
                "Protocol v0.3: A_only / B_only / boundary "
                "(boundary = matched both core queries)."
            ),
        },
        "records": records,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2, ensure_ascii=False)

    print(f"\nWrote {total} labeled records to {out_path}")


if __name__ == "__main__":
    main()