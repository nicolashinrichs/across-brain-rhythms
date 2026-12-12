"""
Quick read-only sample: A_only papers whose only Cluster A match is
"phase-amplitude coupling" (no other specific phrase, no broad+cog path).

Prints a fixed random sample of 30 titles, to judge how many are
rhythmic-cognition papers and how many are clinical neurophysiology,
basic neuroscience or signal-processing papers.

Read-only. No dataset modified.
Reads: data/processed/classified.json
"""

import json
import random
import re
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

PAC = "phase-amplitude coupling"
SAMPLE_N = 30
SEED = 42  # fixed so the sample is reproducible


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


def main():
    with open(CLASSIFIED, "r", encoding="utf-8") as f:
        data = json.load(f)

    pac_only = []
    for r in data["records"]:
        if r.get("label") != "A_only":
            continue
        title = r.get("title") or ""
        full = r.get("_full") or {}
        abstract = reconstruct_abstract(full.get("abstract_inverted_index"))
        text_norm = normalise(title + " " + abstract)

        # PAC must appear (hyphen/space-normalised)
        if normalise(PAC) not in text_norm:
            continue

        # No other Cluster A specific phrase
        others_present = any(
            normalise(t) in text_norm
            for t in CLUSTER_A_SPECIFIC if t != PAC
        )
        if others_present:
            continue

        # No broad+cognition path either
        broad_hit = any(normalise(t) in text_norm for t in CLUSTER_A_BROAD)
        cog_hit = any(normalise(t) in text_norm for t in CLUSTER_A_COOCCUR)
        if broad_hit and cog_hit:
            continue

        pac_only.append({
            "id": r.get("openalex_id"),
            "title": title,
            "year": r.get("publication_year"),
        })

    print(f"A_only papers whose ONLY Cluster A match is "
          f"'phase-amplitude coupling': {len(pac_only)}")
    print(f"(of {sum(1 for r in data['records'] if r.get('label') == 'A_only')} "
          f"A_only papers total)\n")

    rng = random.Random(SEED)
    sample = rng.sample(pac_only, k=min(SAMPLE_N, len(pac_only)))

    print(f"Random sample of {len(sample)} titles (seed {SEED}):\n")
    for i, p in enumerate(sample, 1):
        print(f"{i:>2}. [{p['year']}] {p['title']}")
        print(f"    {p['id']}")
    print()
    print("For each title: rhythmic cognition, clinical neurophysiology, basic")
    print("neuroscience, or methods without a cognitive question?")


if __name__ == "__main__":
    main()