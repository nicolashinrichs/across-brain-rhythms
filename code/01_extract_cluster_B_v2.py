"""
Stage 01 (protocol v0.4): extract Cluster B with the amended term list.

Protocol v0.4 adds six terms to the v0.3 list, plus "interbrain synchrony"
as a variant of "inter-brain synchrony".
British and American spellings and hyphen and space variants are listed
explicitly, because OpenAlex does not normalise them consistently.

The deposited extraction (cluster_B_core_v2_20260604T113725Z.json.gz,
4 June 2026) sent 28 phrases: the 26 below and two variants of the v0.3
term "two-brain". Protocol v0.4 then dropped "two-brain", and
02b_text_filter.py does not match it, so the corpus rests on the
twelve terms in the 26 phrases below. A new run sends only these 26.

v0.3 terms kept:
  hyperscanning, inter-brain coupling, inter-brain synchrony,
  interpersonal neural synchrony, inter-brain network, multi-brain network

v0.4 additions:
  brain-to-brain coupling, hyper-brain, dual-EEG, dual-brain,
  neural synchronization / synchronisation, neural coupling,
  interbrain synchrony

The v0.3 raw file (cluster_B_core_20260515T172343Z.json.gz) is kept
unchanged next to this one.

Output: data/raw/cluster_B_core_v2_*.json
"""

from utils import (
    load_config,
    configure_pyalex,
    fetch_works,
    save_raw_results,
)


# v0.3 terms other than "two-brain", with hyphen/space variants.
# (Inter-brain variants intentional: OpenAlex normalisation inconsistent.)
ORIGINAL_TERMS_EXPANDED = [
    "hyperscanning",
    "inter-brain coupling", "interbrain coupling", "inter brain coupling",
    "inter-brain synchrony", "inter brain synchrony",
    "interpersonal neural synchrony",
    "inter-brain network", "interbrain network", "inter brain network",
    "multi-brain network", "multibrain network", "multi brain network",
]

# v0.4 new terms with hyphen/space + en-US/en-GB variants enumerated.
NEW_TERMS_EXPANDED = [
    "brain-to-brain coupling", "brain to brain coupling",
    "hyper-brain", "hyperbrain", "hyper brain",
    "dual-EEG", "dual EEG",
    "dual-brain", "dual brain",
    "neural synchronization", "neural synchronisation",
    "neural coupling",
    "interbrain synchrony",  # complements "inter-brain synchrony" above
]

ALL_TERMS = ORIGINAL_TERMS_EXPANDED + NEW_TERMS_EXPANDED


def build_search_string():
    """OR-join all term variants as quoted phrases."""
    return "|".join(f'"{t}"' for t in ALL_TERMS)


def main():
    cfg = load_config()
    configure_pyalex(cfg["openalex_email"])

    search_string = build_search_string()
    print(f"Cluster B v0.4 extraction")
    print(f"  Original terms (with variants): {len(ORIGINAL_TERMS_EXPANDED)}")
    print(f"  New v0.4 terms (with variants): {len(NEW_TERMS_EXPANDED)}")
    print(f"  Total phrases in query: {len(ALL_TERMS)}")

    filters = {
        "title_and_abstract.search": search_string,
        "from_publication_date": "2010-01-01",
        "to_publication_date": "2025-12-31",
        "type": "article|review",
        "language": "en",
    }

    results = fetch_works(
        filters,
        description="Cluster B v0.4 query (expanded vocabulary), 2010-2025",
    )

    filepath = save_raw_results(
        name="cluster_B_core_v2",
        results=results,
        query_description=(
            "OpenAlex /works filtered by title_and_abstract.search with "
            f"{len(ALL_TERMS)} quoted phrases (the v0.3 terms other than two-brain, "
            "with hyphen/space variants, plus v0.4 additions: "
            "brain-to-brain coupling, hyper-brain, dual-EEG, dual-brain, "
            "neural synchronization/synchronisation, neural coupling, "
            "interbrain synchrony). Publication_date 2010-01-01 to "
            "2025-12-31, type article|review, language en. "
            "Cluster B core query of protocol v0.4."
        ),
    )

    print(f"\nSaved to: {filepath}")
    print(f"Total records: {len(results)}")
    print("\nOpenAlex's title_and_abstract.search also matches its concept index;")
    print("02b_text_filter.py keeps only literal title and abstract matches.")


if __name__ == "__main__":
    main()