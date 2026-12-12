"""
Manual-validation aid for the boundary set.

Loads data/interim/master_deduplicated.json, finds the papers tagged
as boundary (clusters == ["A", "B"]), and for each one prints:
  - title, year, DOI, OpenAlex ID
  - reconstructed abstract
  - which Cluster A protocol terms appear in title+abstract
  - which Cluster B protocol terms appear in title+abstract

Read-only. The matched terms are recomputed here for checking each
paper by hand; they are not the deduplication or classification logic.
"""

import json
import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INTERIM = PROJECT_ROOT / "data" / "interim" / "master_deduplicated.json"


# Protocol v0.3 terms, lowercased for matching.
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


def reconstruct_abstract(inverted_index):
    if not inverted_index:
        return ""
    pairs = []
    for word, positions in inverted_index.items():
        for pos in positions:
            pairs.append((pos, word))
    pairs.sort()
    return " ".join(w for _, w in pairs)


def find_terms(text, terms):
    """Return the subset of `terms` that appear in lowercased text."""
    return [t for t in terms if t in text]


def cluster_a_match_explanation(text):
    """Explain how (whether) text matches Cluster A's two-part query."""
    specific_hits = find_terms(text, CLUSTER_A_SPECIFIC)
    broad_hits = find_terms(text, CLUSTER_A_BROAD)
    cooccur_hits = find_terms(text, CLUSTER_A_COOCCUR)
    lines = []
    if specific_hits:
        lines.append(f"    A1 specific phrases: {specific_hits}")
    if broad_hits:
        if cooccur_hits:
            lines.append(f"    A2 broad term(s) {broad_hits} "
                         f"WITH cognition term(s) {cooccur_hits}")
        else:
            lines.append(f"    A2 broad term(s) {broad_hits} "
                         f"but NO cognition co-occurrence term "
                         f"(would NOT satisfy Cluster A alone)")
    if not lines:
        lines.append("    (no Cluster A terms found in title+abstract)")
    return lines


def cluster_b_match_explanation(text):
    hits = find_terms(text, CLUSTER_B_TERMS)
    if hits:
        return [f"    Cluster B terms: {hits}"]
    return ["    (no Cluster B terms found in title+abstract)"]


def main():
    with open(INTERIM, "r", encoding="utf-8") as f:
        data = json.load(f)

    boundary = [r for r in data["records"]
                if r.get("clusters") == ["A", "B"]]

    print(f"Boundary papers: {len(boundary)}\n")
    print("=" * 70)

    for i, rec in enumerate(boundary, 1):
        full = rec.get("_full", {})
        title = rec.get("title") or "(no title)"
        year = rec.get("publication_year")
        doi = rec.get("doi_normalized") or "(no DOI)"
        oa_id = rec.get("openalex_id")
        key_type = rec.get("dedup_key_type")

        abstract = reconstruct_abstract(full.get("abstract_inverted_index"))
        search_text = (title + " " + abstract).lower()

        print(f"\n[{i}/{len(boundary)}]  ({year})  matched-on: {key_type}")
        print(f"TITLE: {title}")
        print(f"DOI:   {doi}")
        print(f"OAID:  {oa_id}")
        print("\nWhy it matched CLUSTER A:")
        for line in cluster_a_match_explanation(search_text):
            print(line)
        print("Why it matched CLUSTER B:")
        for line in cluster_b_match_explanation(search_text):
            print(line)
        print("\nABSTRACT:")
        if abstract:
            print("  " + abstract.strip())
        else:
            print("  (no abstract; judge from the title)")
        print("\n" + "=" * 70)

    print("\nFor each paper: does it belong to both literatures, or does one")
    print("cluster match only incidentally (a broad Cluster A term without a")
    print("cognition term, or a Cluster B term in a non-hyperscanning sense)?")


if __name__ == "__main__":
    main()