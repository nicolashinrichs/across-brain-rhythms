"""
Stage 01: extract Cluster A (rhythmic cognition).

Implements the Cluster A query of protocol v0.3 (Supplementary Appendix A.1).

The protocol describes Cluster A as a two-part query joined by OR:
  - A1: four specific phrases (rhythmic cognition, neural entrainment,
        phase-amplitude coupling, communication through coherence),
        OR-joined.
  - A2: two broad terms (brain rhythms, cortical oscillations) co-occurring
        with at least one of six cognition terms (perception, attention,
        memory, prediction, entrainment, coupling).

Because OpenAlex's title_and_abstract.search does not accept
parenthesised-OR-with-AND syntax, A2 is implemented as 12 sub-queries
(2 broad terms x 6 cognition terms), then unioned with A1 results and
deduplicated by OpenAlex ID. The set of papers returned is equivalent
to the protocol query as written.

Saves results to data/raw/ with provenance metadata. No within-cluster
deduplication beyond OpenAlex ID and no cluster assignment is performed
here; that happens in 02_deduplicate.py and 03_classify.py.
"""

from utils import (
    load_config,
    configure_pyalex,
    fetch_works,
    save_raw_results,
)


SPECIFIC_PHRASES = [
    "rhythmic cognition",
    "neural entrainment",
    "phase-amplitude coupling",
    "communication through coherence",
]

BROAD_TERMS = ["brain rhythms", "cortical oscillations"]

COOCCURRENCE_TERMS = [
    "perception",
    "attention",
    "memory",
    "prediction",
    "entrainment",
    "coupling",
]

BASE_FILTERS = {
    "from_publication_date": "2010-01-01",
    "to_publication_date": "2025-12-31",
    "type": "article|review",
    "language": "en",
}


def build_a1_search():
    """OR-join the four specific phrases for sub-query A1."""
    return "|".join(f'"{t}"' for t in SPECIFIC_PHRASES)


def run_subquery(search_string, label):
    """Fetch all results for one sub-query and return them as a list."""
    filters = {**BASE_FILTERS, "title_and_abstract.search": search_string}
    return fetch_works(filters, description=label)


def main():
    cfg = load_config()
    configure_pyalex(cfg["openalex_email"])

    all_results = []
    seen_ids = set()

    def add_unique(results):
        """Append only results whose OpenAlex ID we have not seen yet."""
        for r in results:
            rid = r.get("id")
            if rid and rid not in seen_ids:
                seen_ids.add(rid)
                all_results.append(r)

    # A1: specific phrases
    a1_results = run_subquery(
        build_a1_search(),
        "Cluster A / A1 (specific phrases)",
    )
    add_unique(a1_results)
    print(f"  After A1: {len(all_results)} unique records\n")

    # A2: each broad term ANDed with each cognition term
    for broad in BROAD_TERMS:
        for cog in COOCCURRENCE_TERMS:
            search = f'"{broad}" {cog}'
            label = f"Cluster A / A2 ('{broad}' AND '{cog}')"
            sub_results = run_subquery(search, label)
            add_unique(sub_results)
            print(f"  Running total: {len(all_results)} unique records\n")

    filepath = save_raw_results(
        name="cluster_A_core",
        results=all_results,
        query_description=(
            "OpenAlex /works, Cluster A core query of protocol v0.3. "
            "Implemented as 13 sub-queries (A1: 4 specific phrases OR-joined; "
            "A2: 2 broad terms x 6 cognition terms = 12 AND sub-queries) "
            "unioned and deduplicated by OpenAlex ID. "
            "Filters: publication_date 2010-01-01 to 2025-12-31, "
            "type article|review, language en."
        ),
    )

    print(f"\nSaved to: {filepath}")
    print(f"Total unique records: {len(all_results)}")


if __name__ == "__main__":
    main()