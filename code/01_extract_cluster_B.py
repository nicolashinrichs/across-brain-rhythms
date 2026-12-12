"""
Stage 01 (v0.3): extract Cluster B (multi-brain neuroscience).

Implements the Cluster B core query of protocol v0.3:
seven OR-joined terms (hyperscanning, two-brain, inter-brain coupling,
inter-brain synchrony, interpersonal neural synchrony, inter-brain network,
multi-brain network), restricted to 2010-2025, English, articles + reviews.

Saves results to data/raw/ with provenance metadata. No deduplication or
cluster assignment is performed here; that happens in 02_deduplicate.py
and 03_classify.py.
"""

from utils import (
    load_config,
    configure_pyalex,
    fetch_works,
    save_raw_results,
)


CLUSTER_B_TERMS = [
    "hyperscanning",
    "two-brain",
    "inter-brain coupling",
    "inter-brain synchrony",
    "interpersonal neural synchrony",
    "inter-brain network",
    "multi-brain network",
]


def build_cluster_b_search_string():
    """Join the seven Cluster B terms with OR for OpenAlex search."""
    return "|".join(f'"{term}"' for term in CLUSTER_B_TERMS)


def main():
    cfg = load_config()
    configure_pyalex(cfg["openalex_email"])

    search_string = build_cluster_b_search_string()

    filters = {
        "title_and_abstract.search": search_string,
        "from_publication_date": "2010-01-01",
        "to_publication_date": "2025-12-31",
        "type": "article|review",
        "language": "en",
    }

    results = fetch_works(
        filters,
        description="Cluster B core query (multi-brain neuroscience), 2010-2025",
    )

    filepath = save_raw_results(
        name="cluster_B_core",
        results=results,
        query_description=(
            "OpenAlex /works filtered by title_and_abstract.search="
            f"{search_string}, publication_date 2010-01-01 to 2025-12-31, "
            "type article|review, language en. Cluster B core query of "
            "protocol v0.3."
        ),
    )

    print(f"\nSaved to: {filepath}")
    print(f"Total records: {len(results)}")


if __name__ == "__main__":
    main()