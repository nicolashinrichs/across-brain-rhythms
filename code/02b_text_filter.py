"""
Stage 02b (protocol v0.4): text-match post-filter and PAC modality
requirement.

Reads:  data/interim/master_deduplicated_v2.json
Writes: data/interim/master_filtered_v2.json

Per-record processing:

1. Exclude records without an abstract in OpenAlex: 1,469 of the 6,337
   deduplicated records (23.2%) in the deposited run, a stated limitation
   (Supplementary Appendix A.1).

2. Re-evaluate Cluster A and Cluster B text-match on the literal
   title and the reconstructed abstract, with hyphen/space
   normalisation and English/American spelling variants.

3. PAC modality requirement: a paper whose only Cluster A match is
   "phase-amplitude coupling" must also name a neural-recording modality
   (Supplementary Appendix A.1).

4. Determine final cluster membership from the text-match results
   alone, not from initial_clusters from dedup: a paper that
   satisfies both the A and the B text-match rules is boundary,
   whichever extraction query (or both) returned it.
   initial_clusters is kept as provenance only.

   This implements the boundary-set definition in the v0.4
   amendment: "papers matching both queries" -> operationalised
   as "papers whose literal title+abstract satisfies both
   clusters' text-match rules" (since the OpenAlex extraction
   itself is not a clean text-match; see diagnose_text_match.py).

   Consequences:
   - A paper from a single-cluster extraction can be promoted to
     boundary if both text-match rules fire on its actual text.
   - A paper from one extraction can be re-classified to the
     other cluster if its initial match was concept-index
     contamination but the other cluster's text-match holds.

5. Records satisfying neither cluster are dropped.

Protocol v0.4 drops "two-brain", because the phrase also matches other
senses, such as "two brain regions". The deposited extraction of 4 June
2026 still queried it (see 01_extract_cluster_B_v2.py), so this stage is
where it is dropped.
"""

import json
import re
from collections import Counter
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT = PROJECT_ROOT / "data" / "interim" / "master_deduplicated_v2.json"
OUTPUT = PROJECT_ROOT / "data" / "interim" / "master_filtered_v2.json"


CLUSTER_A_SPECIFIC = [
    "rhythmic cognition", "neural entrainment",
    "phase-amplitude coupling", "communication through coherence",
]
PAC_TERM = "phase-amplitude coupling"
CLUSTER_A_BROAD = ["brain rhythms", "cortical oscillations"]
CLUSTER_A_COOCCUR = [
    "perception", "attention", "memory",
    "prediction", "entrainment", "coupling",
]

CLUSTER_B_TERMS = [
    "hyperscanning",
    "inter-brain coupling",
    "inter-brain synchrony",
    "interpersonal neural synchrony",
    "inter-brain network",
    "multi-brain network",
    "brain-to-brain coupling",
    "hyper-brain",
    "dual-EEG",
    "dual-brain",
    "neural synchronization",
    "neural synchronisation",
    "neural coupling",
    "interbrain synchrony",
]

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


def find_in(term, text_norm):
    return normalise(term) in text_norm


def cluster_a_evaluate(text_norm):
    specific_hits = [t for t in CLUSTER_A_SPECIFIC if find_in(t, text_norm)]
    broad_hits = [t for t in CLUSTER_A_BROAD if find_in(t, text_norm)]
    cooc_hits = [t for t in CLUSTER_A_COOCCUR if find_in(t, text_norm)]
    has_specific = len(specific_hits) > 0
    has_broad_path = len(broad_hits) > 0 and len(cooc_hits) > 0
    satisfied = has_specific or has_broad_path
    only_via_pac = (
        satisfied
        and specific_hits == [PAC_TERM]
        and not has_broad_path
    )
    return {
        "satisfied": satisfied,
        "specific_hits": specific_hits,
        "broad_hits": broad_hits,
        "cooc_hits": cooc_hits,
        "only_via_pac": only_via_pac,
    }


def cluster_b_evaluate(text_norm):
    hits = [t for t in CLUSTER_B_TERMS if find_in(t, text_norm)]
    return {"satisfied": len(hits) > 0, "hits": hits}


def has_modality(text_norm):
    return any(find_in(m, text_norm) for m in MODALITY_TERMS)


def main():
    with open(INPUT, "r", encoding="utf-8") as f:
        env_in = json.load(f)
    records = env_in["records"]
    print(f"Loaded {len(records)} unique papers from Stage 02_v2.")

    steps = Counter()
    out_records = []
    final_labels = Counter()
    transitions = Counter()

    for r in records:
        initial_clusters = tuple(r.get("clusters", []))
        full = r.get("_full") or {}
        title = r.get("title") or ""
        abstract = reconstruct_abstract(full.get("abstract_inverted_index"))

        if not abstract.strip():
            steps["dropped_no_abstract"] += 1
            transitions[(initial_clusters, "dropped_no_abstract")] += 1
            continue

        text_norm = normalise(title + " " + abstract)
        has_mod = has_modality(text_norm)

        a_eval = cluster_a_evaluate(text_norm)
        b_eval = cluster_b_evaluate(text_norm)

        a_pass = a_eval["satisfied"]
        if a_eval["only_via_pac"] and not has_mod:
            a_pass = False
            steps["a_dropped_pac_no_modality"] += 1

        b_pass = b_eval["satisfied"]

        # Final cluster membership: based purely on text-match,
        # independent of initial_clusters from dedup.
        passes = []
        if a_pass:
            passes.append("A")
        if b_pass:
            passes.append("B")

        if not passes:
            steps["dropped_text_filter"] += 1
            transitions[(initial_clusters, "dropped_text_filter")] += 1
            continue

        if len(passes) == 1:
            final_label = passes[0] + "_only"
        else:
            final_label = "boundary"

        final_labels[final_label] += 1
        transitions[(initial_clusters, final_label)] += 1

        rec_out = {
            "openalex_id": r.get("openalex_id"),
            "doi_normalized": r.get("doi_normalized"),
            "title": title,
            "publication_year": r.get("publication_year"),
            "type": r.get("type"),
            "dedup_key": r.get("dedup_key"),
            "dedup_key_type": r.get("dedup_key_type"),
            "initial_clusters": list(initial_clusters),
            "clusters": passes,
            "label": final_label,
            "text_filter_trace": {
                "a_satisfied_pre_pac": a_eval["satisfied"],
                "a_only_via_pac": a_eval["only_via_pac"],
                "a_pass_post_pac": a_pass,
                "b_pass": b_pass,
                "has_modality_in_text": has_mod,
                "a_specific_hits": a_eval["specific_hits"],
                "a_broad_hits": a_eval["broad_hits"],
                "a_cooc_hits": a_eval["cooc_hits"],
                "b_hits": b_eval["hits"],
            },
            "_full": full,
        }
        out_records.append(rec_out)

    print("\n--- Step counts ---")
    print(f"Records loaded                        : {len(records)}")
    print(f"Dropped: no abstract                  : {steps['dropped_no_abstract']}")
    print(f"Dropped: PAC-only A without modality  : "
          f"{steps['a_dropped_pac_no_modality']}  (within text filter)")
    print(f"Dropped: failed text filter entirely  : "
          f"{steps['dropped_text_filter']}")
    print(f"Survivors                             : {len(out_records)}")

    print("\n--- Final labels (post-filter) ---")
    for k in ("A_only", "B_only", "boundary"):
        print(f"  {k:>8}: {final_labels.get(k, 0)}")

    print("\n--- Transitions from initial dedup label to final ---")
    init_groups = {}
    for (init, final), n in transitions.items():
        init_groups.setdefault(init, []).append((final, n))
    for init in sorted(init_groups.keys()):
        total = sum(n for _, n in init_groups[init])
        print(f"  Initial {init} ({total} papers):")
        for final, n in sorted(init_groups[init], key=lambda x: -x[1]):
            print(f"    -> {final:<22} {n}")

    # Papers whose label changed between dedup and the text filter.
    a_to_boundary = transitions.get((("A",), "boundary"), 0)
    b_to_boundary = transitions.get((("B",), "boundary"), 0)
    a_to_b_only = transitions.get((("A",), "B_only"), 0)
    b_to_a_only = transitions.get((("B",), "A_only"), 0)
    print("\n--- Promotions and cross-relabellings ---")
    print(f"  ('A',)    -> boundary :  {a_to_boundary}   "
          f"(satisfied A and B text-match)")
    print(f"  ('B',)    -> boundary :  {b_to_boundary}   "
          f"(satisfied A and B text-match)")
    print(f"  ('A',)    -> B_only   :  {a_to_b_only}    "
          f"(A was concept-index only; B text-match passes)")
    print(f"  ('B',)    -> A_only   :  {b_to_a_only}    "
          f"(B was concept-index only; A text-match passes)")

    print("\n--- Sanity / reconciliation ---")
    summed = sum(final_labels.values())
    print(f"  Sum of final-label counts: {summed}")
    print(f"  len(out_records)         : {len(out_records)}")
    print(f"  Should be equal          : "
          f"{'OK' if summed == len(out_records) else 'MISMATCH'}")

    if summed != len(out_records):
        print("\nINTEGRITY CHECK FAILED. Not writing output.")
        return

    envelope = {
        "provenance": {
            "stage": "02b_text_filter_v2",
            "protocol_version": "v0.4 (amendment of v0.3)",
            "source": str(INPUT.name),
            "rules_applied": [
                "Exclusion of records without an abstract in OpenAlex",
                "Hyphen/space-normalised text-match against actual title+abstract",
                "English/American spelling variants",
                "PAC modality requirement: a paper whose only Cluster A "
                "match is 'phase-amplitude coupling' must also name a "
                "neural-recording modality",
                "Final cluster membership determined by the text match "
                "alone, independent of initial_clusters from dedup. A paper "
                "satisfying both A and B text-match rules is boundary, "
                "regardless of which extraction query returned it. "
                "Implements the v0.4 boundary-set definition: 'papers "
                "matching both queries' = 'papers whose literal title+"
                "abstract satisfies both clusters' text-match rules'.",
                "'two-brain' removed from the Cluster B term list in v0.4: "
                "the phrase also matches other senses, such as 'two brain "
                "regions'.",
            ],
            "modality_terms_in_pac_check": MODALITY_TERMS,
            "cluster_B_terms_v0_4": CLUSTER_B_TERMS,
            "step_counts": dict(steps),
            "final_label_counts": dict(final_labels),
            "total_records_in": len(records),
            "total_records_out": len(out_records),
            "downstream_note": "Stage 02c then applies the neural-recording "
                               "modality filter to all Cluster B and boundary "
                               "records. The numbers above precede that filter.",
        },
        "records": out_records,
    }
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2, ensure_ascii=False)

    print(f"\nWrote {len(out_records)} filtered records to {OUTPUT}")


if __name__ == "__main__":
    main()