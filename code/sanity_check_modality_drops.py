"""
Check of Stage 02c (protocol v0.4): a random sample of
B_only papers dropped by Stage 02c (neural-recording modality filter).

Reads:  data/interim/master_filtered_v2.json (output of 02b)
        data/interim/master_filtered_v2_section23.json (output of 02c)

Identifies B_only records that were in the 02b output but not in the
02c output (those dropped for lacking a modality term: 518 in the
deposited run). Draws a fixed-seed random sample of 20 and prints, per paper:

  - title, year, OpenAlex ID
  - which Cluster B term(s) matched in title+abstract per Stage 02b
  - the reconstructed abstract

Read-only. Helps decide whether the modality filter is operating as
intended (catching theoretical / review / non-empirical papers) or
over-excluding (dropping empirical hyperscanning work whose abstract
happens to omit the modality term).
"""

import json
import random
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_02B = PROJECT_ROOT / "data" / "interim" / "master_filtered_v2.json"
INPUT_02C = PROJECT_ROOT / "data" / "interim" / "master_filtered_v2_section23.json"

SEED = 42
SAMPLE_N = 20


def reconstruct_abstract(inverted_index):
    if not inverted_index:
        return ""
    pairs = []
    for w, ps in inverted_index.items():
        for p in ps:
            pairs.append((p, w))
    pairs.sort()
    return " ".join(w for _, w in pairs)


def main():
    with open(INPUT_02B, "r", encoding="utf-8") as f:
        env_b = json.load(f)
    with open(INPUT_02C, "r", encoding="utf-8") as f:
        env_c = json.load(f)

    records_b = env_b["records"]
    records_c = env_c["records"]
    kept_ids = {r.get("openalex_id") for r in records_c}

    # Find B_only records in 02b that were dropped (not in 02c)
    dropped_b_only = []
    for r in records_b:
        if r.get("label") != "B_only":
            continue
        if r.get("openalex_id") in kept_ids:
            continue
        dropped_b_only.append(r)

    print(f"B_only papers dropped by Stage 02c (no modality term): "
          f"{len(dropped_b_only)}")
    print(f"Random sample of {SAMPLE_N} (seed {SEED}):\n")

    rng = random.Random(SEED)
    sample = rng.sample(dropped_b_only, k=min(SAMPLE_N, len(dropped_b_only)))

    for i, r in enumerate(sample, 1):
        oaid = r.get("openalex_id")
        title = r.get("title") or "(no title)"
        year = r.get("publication_year")
        trace = r.get("text_filter_trace") or {}
        b_hits = trace.get("b_hits", [])
        full = r.get("_full") or {}
        abstract = reconstruct_abstract(full.get("abstract_inverted_index"))

        print("=" * 78)
        print(f"[{i}/{SAMPLE_N}] ({year}) {title}")
        print(f"  {oaid}")
        print(f"  Matched Cluster B via: {b_hits}")
        print(f"  Abstract:")
        if abstract.strip():
            print(f"    {abstract}")
        else:
            print(f"    (no abstract; this should not occur, "
                  f"as 02b excludes papers without one)")
        print()

    print("=" * 78)
    print("\nFor each paper, judge:")
    print("  A. Empirical hyperscanning study whose modality is just")
    print("     not in the abstract (filter over-excludes here).")
    print("  B. Theoretical / review / commentary paper about hyperscanning")
    print("     (filter correctly excludes).")
    print("  C. Behavioural / non-neural study using B vocabulary loosely")
    print("     (filter correctly excludes).")
    print("  D. Something else (note what).")
    print()
    print("The split shows whether the modality filter removes empirical")
    print("hyperscanning studies.")


if __name__ == "__main__":
    main()