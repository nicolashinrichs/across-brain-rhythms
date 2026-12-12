"""
Diagnostic: project-wide title+abstract verification of protocol matches.

Re-evaluates every record in classified.json against the original
Cluster A and Cluster B term lists, using only the record's actual
title and reconstructed abstract. Reports, per cluster:

  - text_match    : protocol terms for the assigned cluster appear in
                    title or abstract per the protocol rules
  - no_text_match_with_abstract :
                    record has an abstract, yet no protocol term for
                    its cluster appears in title+abstract. These are
                    the records whose corpus membership most likely
                    comes from OpenAlex's ML-derived concept index.
  - no_text_match_no_abstract :
                    record has no abstract; absence of a term match is
                    not evidence of contamination, just of missing data.

Cluster B is also checked for the neural-recording modality constraint
(EEG/MEG/fNIRS/fMRI/ECoG/iEEG in title or abstract).

Read-only; prints a report.
"""

import json
import re
from collections import Counter
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLASSIFIED = PROJECT_ROOT / "data" / "processed" / "classified.json"

CLUSTER_A_SPECIFIC = [
    "rhythmic cognition", "neural entrainment",
    "phase-amplitude coupling", "communication through coherence",
]
CLUSTER_A_BROAD = ["brain rhythms", "cortical oscillations"]
CLUSTER_A_COOCCUR = [
    "perception", "attention", "memory",
    "prediction", "entrainment", "coupling",
]
CLUSTER_B_TERMS = [
    "hyperscanning", "two-brain", "inter-brain coupling",
    "inter-brain synchrony", "interpersonal neural synchrony",
    "inter-brain network", "multi-brain network",
]
MODALITY_TERMS = ["eeg", "meg", "fnirs", "fmri", "ecog", "ieeg"]


def reconstruct_abstract(inverted_index):
    if not inverted_index:
        return ""
    pairs = []
    for word, positions in inverted_index.items():
        for pos in positions:
            pairs.append((pos, word))
    pairs.sort()
    return " ".join(w for _, w in pairs)


def cluster_a_text_match(text):
    """True iff title+abstract satisfies the protocol v0.3 Cluster A rule."""
    for t in CLUSTER_A_SPECIFIC:
        if t in text:
            return True, ("specific", t)
    broad_hit = next((t for t in CLUSTER_A_BROAD if t in text), None)
    if broad_hit:
        cog_hit = next((t for t in CLUSTER_A_COOCCUR if t in text), None)
        if cog_hit:
            return True, ("broad+cooccur", f"{broad_hit}+{cog_hit}")
    return False, None


def cluster_b_text_match(text):
    """True iff title+abstract contains a Cluster B core term."""
    for t in CLUSTER_B_TERMS:
        if t in text:
            return True, t
    return False, None


def has_modality(text):
    return any(m in text for m in MODALITY_TERMS)


def main():
    with open(CLASSIFIED, "r", encoding="utf-8") as f:
        data = json.load(f)
    records = data["records"]
    print(f"Loaded {len(records)} labeled papers.\n")

    summary = {
        "A_only":   Counter(),
        "B_only":   Counter(),
        "boundary": Counter(),
    }
    a_term_counts = Counter()
    b_term_counts = Counter()
    b_modality_present = {"A_only": 0, "B_only": 0, "boundary": 0}

    # small samples of each category
    samples = {
        "A_no_text_with_abstract": [],
        "B_no_text_with_abstract": [],
        "boundary_failing_either_side": [],
        "B_label_missing_modality": [],
    }
    SAMPLE_CAP = 8

    for r in records:
        label = r["label"]
        full = r.get("_full") or {}
        title = (r.get("title") or "")
        abstract = reconstruct_abstract(full.get("abstract_inverted_index"))
        text = (title + " " + abstract).lower()
        has_abs = bool(abstract.strip())

        # Re-check both queries on this record's actual title+abstract.
        a_ok, a_info = cluster_a_text_match(text)
        b_ok, b_info = cluster_b_text_match(text)
        mod_ok = has_modality(text)

        # Record per-term hits for the cluster the paper is labelled as.
        if a_ok and a_info:
            a_term_counts[a_info[1]] += 1
        if b_ok and b_info:
            b_term_counts[b_info] += 1

        # Modality presence on B-labelled and boundary-labelled records.
        if label in ("B_only", "boundary") and mod_ok:
            b_modality_present[label] += 1
        if label in ("B_only", "boundary") and not mod_ok:
            if len(samples["B_label_missing_modality"]) < SAMPLE_CAP:
                samples["B_label_missing_modality"].append({
                    "id": r.get("openalex_id"),
                    "title": title,
                    "label": label,
                })

        # Bucket by what text-match the assigned label requires.
        if label == "A_only":
            if a_ok:
                summary["A_only"]["text_match"] += 1
            elif has_abs:
                summary["A_only"]["no_text_match_with_abstract"] += 1
                if len(samples["A_no_text_with_abstract"]) < SAMPLE_CAP:
                    samples["A_no_text_with_abstract"].append({
                        "id": r.get("openalex_id"), "title": title,
                    })
            else:
                summary["A_only"]["no_text_match_no_abstract"] += 1

        elif label == "B_only":
            if b_ok:
                summary["B_only"]["text_match"] += 1
            elif has_abs:
                summary["B_only"]["no_text_match_with_abstract"] += 1
                if len(samples["B_no_text_with_abstract"]) < SAMPLE_CAP:
                    samples["B_no_text_with_abstract"].append({
                        "id": r.get("openalex_id"), "title": title,
                    })
            else:
                summary["B_only"]["no_text_match_no_abstract"] += 1

        else:  # boundary -> must satisfy both
            if a_ok and b_ok:
                summary["boundary"]["text_match"] += 1
            elif has_abs:
                summary["boundary"]["no_text_match_with_abstract"] += 1
                if len(samples["boundary_failing_either_side"]) < SAMPLE_CAP:
                    samples["boundary_failing_either_side"].append({
                        "id": r.get("openalex_id"), "title": title,
                        "A_ok": a_ok, "B_ok": b_ok,
                    })
            else:
                summary["boundary"]["no_text_match_no_abstract"] += 1

    print("=" * 72)
    print("Per-cluster text-match status (against actual title+abstract)")
    print("=" * 72)
    for lab in ("A_only", "B_only", "boundary"):
        c = summary[lab]
        total = (c["text_match"]
                 + c["no_text_match_with_abstract"]
                 + c["no_text_match_no_abstract"])
        print(f"\n{lab}: total {total}")
        for k in ("text_match",
                  "no_text_match_with_abstract",
                  "no_text_match_no_abstract"):
            v = c.get(k, 0)
            pct = (v / total * 100) if total else 0
            print(f"  {k:>32}: {v:>5} ({pct:5.1f}%)")

    print("\n" + "=" * 72)
    print("Modality check on B-labelled and boundary records")
    print("=" * 72)
    for lab in ("B_only", "boundary"):
        c = summary[lab]
        total = (c["text_match"]
                 + c["no_text_match_with_abstract"]
                 + c["no_text_match_no_abstract"])
        with_mod = b_modality_present[lab]
        wo_mod = total - with_mod
        pct = (wo_mod / total * 100) if total else 0
        print(f"\n{lab}: total {total}")
        print(f"  with    modality in title+abstract: {with_mod}")
        print(f"  WITHOUT modality in title+abstract: {wo_mod} "
              f"({pct:5.1f}%); the modality filter would exclude")

    print("\n" + "=" * 72)
    print("Cluster-A term distribution (text-matched A_only papers)")
    print("=" * 72)
    for term, n in a_term_counts.most_common():
        print(f"  {n:>5}  {term}")

    print("\n" + "=" * 72)
    print("Cluster-B term distribution (text-matched B_only papers)")
    print("=" * 72)
    for term, n in b_term_counts.most_common():
        print(f"  {n:>5}  {term}")

    print("\n" + "=" * 72)
    print("Samples")
    print("=" * 72)
    for name, lst in samples.items():
        print(f"\n--- {name} (up to {SAMPLE_CAP}) ---")
        if not lst:
            print("  (none)")
        for s in lst:
            line = f"  {s.get('id')}  {s.get('title')}"
            if "A_ok" in s:
                line += f"   [A_ok={s['A_ok']} B_ok={s['B_ok']}]"
            print(line)


if __name__ == "__main__":
    main()