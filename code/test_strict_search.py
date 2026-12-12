"""
Quick empirical test: do OpenAlex's title.search and abstract.search
parameters do literal text matching, or do they also include the
ML-derived concept/keyword index (like title_and_abstract.search
apparently does)?

Test subject: paper W4412440888 "Time Slows Down in the Future:
Aging and the Brain Rhythms of Language". The text-match diagnostic
showed this paper was returned by our Cluster B extraction for
"inter-brain coupling" but the literal phrase appears in neither
title nor abstract (index-only match).

If strict parameters do literal-text matching:
  - title.search="inter-brain coupling" should not return this paper
  - abstract.search="inter-brain coupling" should not return this paper
  - title_and_abstract.search="inter-brain coupling" should return it (control)

If they include the concept index:
  - Some or all of the above queries return the paper, meaning the
    parameter name does not reflect literal-text behaviour.

Read-only diagnostic. Makes at most a handful of small API calls.
"""

from utils import load_config, configure_pyalex
from pyalex import Works


TEST_PAPER_ID = "W4412440888"
TEST_TERM = "inter-brain coupling"


def paper_in_query(filter_dict, target_id):
    """
    Run a count-limited query and check whether the target paper is
    among the results. We use the filter combining the search parameter
    with openalex_id to test directly whether that specific paper would
    be returned by that search.
    """
    # The cleanest test: AND the search with a filter restricting to
    # the specific paper. If the paper matches the search, count == 1;
    # if it does not, count == 0.
    filters = dict(filter_dict)
    filters["openalex_id"] = "https://openalex.org/" + target_id
    return Works().filter(**filters).count()


def main():
    cfg = load_config()
    configure_pyalex(cfg["openalex_email"])

    print(f"Test paper: https://openalex.org/{TEST_PAPER_ID}")
    print(f"Test term : {TEST_TERM!r}")
    print()
    print("From diagnose_text_match.py: this paper was")
    print("returned by Cluster B extraction for the term above, but")
    print("the literal phrase does not appear in its title or abstract.")
    print()

    # First, confirm the paper exists in OpenAlex without any text filter.
    base_count = Works().filter(
        openalex_id="https://openalex.org/" + TEST_PAPER_ID
    ).count()
    print(f"Sanity check: paper retrievable by ID alone? "
          f"{'yes' if base_count == 1 else 'NO (something wrong)'}\n")
    if base_count != 1:
        print("Cannot run test; paper ID does not resolve. Stop.")
        return

    print("Running three filtered queries...\n")

    n1 = paper_in_query({"title.search": TEST_TERM}, TEST_PAPER_ID)
    print(f"1. title.search={TEST_TERM!r}")
    print(f"   Paper returned? {'YES' if n1 == 1 else 'no'}")

    n2 = paper_in_query({"abstract.search": TEST_TERM}, TEST_PAPER_ID)
    print(f"2. abstract.search={TEST_TERM!r}")
    print(f"   Paper returned? {'YES' if n2 == 1 else 'no'}")

    n3 = paper_in_query({"title_and_abstract.search": TEST_TERM},
                        TEST_PAPER_ID)
    print(f"3. title_and_abstract.search={TEST_TERM!r}  (control)")
    print(f"   Paper returned? {'YES' if n3 == 1 else 'no'}")

    print()
    print("Result:")
    if n1 == 0 and n2 == 0 and n3 == 1:
        print("  title.search and abstract.search match literal text only.")
    elif (n1 == 1 or n2 == 1) and n3 == 1:
        print("  title.search or abstract.search also match the concept index;")
        print("  a post-filter on title and abstract is needed.")
    elif n3 == 0:
        print("  Control failed: title_and_abstract.search no longer returns this")
        print("  paper (the index may have changed); the test is inconclusive.")
    else:
        print("  Unexpected combination; check the raw results.")


if __name__ == "__main__":
    main()