"""
Stage 02c (protocol v0.4): neural-recording modality filter, applied
to all Cluster B and boundary records.

Protocol v0.3 requires, and v0.4 keeps, that Cluster B papers mention a
neural recording modality term in title or abstract (Supplementary
Appendix A.1). The filter was not implemented in v0.3; this stage
implements it between the text-match filter (02b) and
classification (03).

Modality terms (v0.4; the same list as the PAC check in Stage 02b):
abbreviations, spelled-out forms, NIRS and sEEG/stereo-EEG.

Per-record processing:
  - If record is A_only: pass through unchanged. Modality is not
    required for Cluster A.
  - If record is B_only and has a modality term in title+abstract:
    keep, label unchanged.
  - If record is B_only and lacks a modality term: drop from corpus
    entirely.
  - If record is boundary and has a modality term: keep, label
    unchanged.
  - If record is boundary and lacks a modality term: strip B
    membership; relabel as A_only.
    The paper is still a legitimate Cluster A match (it passed
    the 02b text-match for A); it just no longer counts as B.

Reads:  data/interim/master_filtered_v2.json
Writes: data/interim/master_filtered_v2_section23.json
"""

import json
import re
from collections import Counter
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT = PROJECT_ROOT / "data" / "interim" / "master_filtered_v2.json"
OUTPUT = PROJECT_ROOT / "data" / "interim" / "master_filtered_v2_section23.json"


MODALITY_TERMS = [
    "eeg", "electroencephalography",
    "meg", "magnetoencephalography",
    "fnirs", "nirs", "functional near-infrared spectroscopy",
    "near-infrared spectroscopy",
    "fmri", "functional magnetic resonance imaging",
    "ecog", "electrocorticography",
    "ieeg", "intracranial eeg", "seeg", "stereo-eeg",
    "stereo eeg",
]


def reconstruct_abstract(inverted_index):
    if not inverted_index:
        return ""
    pairs = []
    for w, ps in inverted_index.items():
        for p in ps:
            pairs.append((p, w))
    pairs.sort()
    return " ".join(w for _, w in pairs)


def normalise(s):
    return re.sub(r"[\s\-]+", "", (s or "").lower())


def has_modality(text_norm):
    return any(normalise(m) in text_norm for m in MODALITY_TERMS)


def main():
    with open(INPUT, "r", encoding="utf-8") as f:
        env_in = json.load(f)
    records = env_in["records"]
    print(f"Loaded {len(records)} records from Stage 02b output.")

    out_records = []
    transitions = Counter()
    final_labels = Counter()

    for r in records:
        label = r.get("label")
        title = r.get("title") or ""
        full = r.get("_full") or {}
        abstract = reconstruct_abstract(full.get("abstract_inverted_index"))
        text_norm = normalise(title + " " + abstract)
        mod_present = has_modality(text_norm)

        if label == "A_only":
            # The modality filter does not apply to Cluster A.
            transitions[("A_only", "A_only_unchanged")] += 1
            final_labels["A_only"] += 1
            out_records.append(r)
            continue

        if label == "B_only":
            if mod_present:
                transitions[("B_only", "B_only_kept")] += 1
                final_labels["B_only"] += 1
                out_records.append(r)
            else:
                transitions[("B_only", "dropped_no_modality")] += 1
            continue

        if label == "boundary":
            if mod_present:
                transitions[("boundary", "boundary_kept")] += 1
                final_labels["boundary"] += 1
                out_records.append(r)
            else:
                # Strip B membership; relabel as A_only.
                # We rewrite the record's label and clusters fields.
                relabeled = dict(r)
                relabeled["clusters"] = ["A"]
                relabeled["label"] = "A_only"
                # Add a note in the trace so this transition is auditable
                trace = dict(relabeled.get("text_filter_trace") or {})
                trace["section23_relabeled_from_boundary"] = True
                relabeled["text_filter_trace"] = trace
                transitions[("boundary", "relabeled_A_only")] += 1
                final_labels["A_only"] += 1
                out_records.append(relabeled)
            continue

        # Should not occur, but fail loud if it does
        raise ValueError(f"Unexpected label {label!r} in input")

    print("\n--- Step counts ---")
    print(f"Records loaded                          : {len(records)}")
    for (init, fate), n in sorted(transitions.items()):
        print(f"  {init:>10} -> {fate:<28} {n}")
    print(f"Survivors                               : {len(out_records)}")

    print("\n--- Final labels (after the modality filter) ---")
    for k in ("A_only", "B_only", "boundary"):
        print(f"  {k:>8}: {final_labels.get(k, 0)}")

    print("\n--- Sanity / reconciliation ---")
    summed = sum(final_labels.values())
    print(f"  Sum of final-label counts: {summed}")
    print(f"  len(out_records)         : {len(out_records)}")
    ok = summed == len(out_records)
    print(f"  Should be equal          : {'OK' if ok else 'MISMATCH'}")

    if not ok:
        print("\nINTEGRITY CHECK FAILED. Not writing output.")
        return

    # Cross-check: A_only count should equal
    #   (A_only_unchanged) + (relabeled_A_only)
    a_unchanged = transitions.get(("A_only", "A_only_unchanged"), 0)
    a_from_boundary = transitions.get(("boundary", "relabeled_A_only"), 0)
    a_expected = a_unchanged + a_from_boundary
    a_actual = final_labels["A_only"]
    print(f"  A_only check: unchanged {a_unchanged} + "
          f"relabeled-from-boundary {a_from_boundary} = {a_expected} "
          f"vs final {a_actual} "
          f"({'OK' if a_expected == a_actual else 'MISMATCH'})")
    if a_expected != a_actual:
        print("\nA_only RECONCILIATION FAILED. Not writing output.")
        return

    envelope = {
        "provenance": {
            "stage": "02c_section23_filter_v2",
            "protocol_version": "v0.4 (amendment of v0.3)",
            "source": str(INPUT.name),
            "rules_applied": [
                "Neural-recording modality requirement on all Cluster B "
                "and boundary records",
                "Modality term list broadened: abbreviations + spelled-out "
                "forms + NIRS + sEEG/stereo-EEG (consistent with PAC check)",
                "Boundary papers lacking modality: strip B membership, "
                "relabel as A_only (paper still satisfies A's text-match "
                "from Stage 02b)",
            ],
            "modality_terms": MODALITY_TERMS,
            "step_counts": {f"{i}->{f}": n
                            for (i, f), n in transitions.items()},
            "final_label_counts": dict(final_labels),
            "total_records_in": len(records),
            "total_records_out": len(out_records),
        },
        "records": out_records,
    }
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2, ensure_ascii=False)

    print(f"\nWrote {len(out_records)} records to {OUTPUT}")


if __name__ == "__main__":
    main()