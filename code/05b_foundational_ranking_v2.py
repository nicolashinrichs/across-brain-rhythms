"""
Stage 05b-ii-a (protocol v0.4): foundational out-of-corpus
citation ranking, with integrated title resolution.

Reads:  data/processed/classified_v2.json
Writes: data/processed/foundational_citation_ranking_v2.json

Identifies which out-of-corpus works the v0.4 corpus reaches back to
(citing papers in the 2010-2025 window, cited works of any year), split
by citing label, and resolves the top entries to titles/year/authors
via the OpenAlex API.

Three ranked lists:
  - by_total       : ranked by total corpus citations to that work
  - b_leaning      : papers cited disproportionately by B (min support)
  - a_leaning      : papers cited disproportionately by A (min support)

"Out-of-corpus" = a cited OpenAlex ID that is not the openalex_id
of any in-corpus paper. Purely structural; no semantic judgement.

The ranking is deterministic and offline. Title resolution makes
batched API calls to OpenAlex; the ranking output is written first
so resolution failures don't lose the deterministic data.

Boundary excluded from the B-share ratio (n=28, still fragile).
"""

import json
from collections import defaultdict
from pathlib import Path

from utils import load_config, configure_pyalex
from pyalex import Works


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLASSIFIED = PROJECT_ROOT / "data" / "processed" / "classified_v2.json"
OUT = PROJECT_ROOT / "data" / "processed" / "foundational_citation_ranking_v2.json"

TOP_N_RESOLVE = 30   # top entries per list to resolve to titles
MIN_SUPPORT = 5      # for the share-based lists
PRINT_N = 30         # how many to print to terminal
BATCH_SIZE = 50      # OpenAlex accepts ~50 IDs per filter call comfortably


def build_rankings(records):
    in_corpus_ids = set()
    for r in records:
        oaid = r.get("openalex_id")
        if oaid:
            in_corpus_ids.add(oaid)

    cited_by = defaultdict(lambda: {"A_only": 0, "B_only": 0,
                                     "boundary": 0})
    for r in records:
        citing_label = r["label"]
        full = r.get("_full") or {}
        refs = full.get("referenced_works") or []
        for ref in set(refs):
            if ref in in_corpus_ids:
                continue
            cited_by[ref][citing_label] += 1

    rows = []
    for ref, c in cited_by.items():
        ab = c["A_only"] + c["B_only"]
        b_share = (c["B_only"] / ab) if ab > 0 else None
        rows.append({
            "cited_openalex_id": ref,
            "A_only": c["A_only"],
            "B_only": c["B_only"],
            "boundary": c["boundary"],
            "total": c["A_only"] + c["B_only"] + c["boundary"],
            "b_share_of_AB": b_share,
        })

    by_total = sorted(rows, key=lambda x: x["total"], reverse=True)
    b_leaning = sorted(
        [r for r in rows
         if (r["A_only"] + r["B_only"]) >= MIN_SUPPORT
         and r["b_share_of_AB"] is not None],
        key=lambda x: (x["b_share_of_AB"], x["B_only"]),
        reverse=True,
    )
    a_leaning = sorted(
        [r for r in rows
         if (r["A_only"] + r["B_only"]) >= MIN_SUPPORT
         and r["b_share_of_AB"] is not None],
        key=lambda x: (x["b_share_of_AB"], x["A_only"]),
    )

    return by_total, b_leaning, a_leaning, len(cited_by)


def resolve_titles(ids_to_resolve):
    """
    Batched OpenAlex fetch. Returns {openalex_id: {title, year,
    first_author, doi}}. Failures are recorded as None values.
    """
    out = {}
    unique_ids = list(set(ids_to_resolve))
    print(f"Resolving {len(unique_ids)} unique OpenAlex IDs to titles...")
    for i in range(0, len(unique_ids), BATCH_SIZE):
        batch = unique_ids[i:i + BATCH_SIZE]
        filter_value = "|".join(batch)
        try:
            results = list(Works().filter(openalex_id=filter_value).get(per_page=200))
        except Exception as e:
            print(f"  Batch starting at {i} FAILED: {e}")
            for oaid in batch:
                out[oaid] = None
            continue
        seen_in_batch = set()
        for w in results:
            oaid = w.get("id")
            if not oaid:
                continue
            seen_in_batch.add(oaid)
            authorships = w.get("authorships") or []
            first_author = ""
            if authorships:
                a = authorships[0].get("author") or {}
                first_author = a.get("display_name") or ""
            out[oaid] = {
                "title": w.get("display_name") or w.get("title") or "",
                "year": w.get("publication_year"),
                "first_author": first_author,
                "doi": w.get("doi"),
            }
        # IDs in the batch but not returned (deleted, merged, etc.)
        for oaid in batch:
            if oaid not in seen_in_batch and oaid not in out:
                out[oaid] = None
        print(f"  Batch {i // BATCH_SIZE + 1}: resolved "
              f"{sum(1 for v in out.values() if v is not None)} so far")
    return out


def show(title, ranked, resolved, n=PRINT_N):
    print(f"\n--- {title} (top {n}) ---")
    print(f"{'rank':>4} {'A':>5} {'B':>5} {'bnd':>4} "
          f"{'tot':>5} {'B-shr':>6}  title (year, first author)")
    for i, r in enumerate(ranked[:n], 1):
        bs = (f"{r['b_share_of_AB']:.2f}"
              if r["b_share_of_AB"] is not None else "  -  ")
        meta = resolved.get(r["cited_openalex_id"])
        if meta is None:
            label = f"[unresolved] {r['cited_openalex_id']}"
        else:
            yr = meta.get("year") or "?"
            au = (meta.get("first_author") or "?").split()[-1] if meta.get("first_author") else "?"
            ttl = meta.get("title") or "(no title)"
            if len(ttl) > 75:
                ttl = ttl[:72] + "..."
            label = f"{ttl} ({yr}, {au})"
        print(f"{i:>4} {r['A_only']:>5} {r['B_only']:>5} "
              f"{r['boundary']:>4} {r['total']:>5} {bs:>6}  {label}")


def main():
    cfg = load_config()
    configure_pyalex(cfg["openalex_email"])

    with open(CLASSIFIED, "r", encoding="utf-8") as f:
        data = json.load(f)
    records = data["records"]
    print(f"Loaded {len(records)} labeled papers from v0.4 classified.")

    by_total, b_leaning, a_leaning, n_distinct = build_rankings(records)
    print(f"Distinct out-of-corpus works cited: {n_distinct}")

    # Write the bare ranking first. If title resolution fails we still
    # have the deterministic data.
    bare_envelope = {
        "provenance": {
            "stage": "05b-ii-a_foundational_ranking_v2",
            "protocol_version": "v0.4 (amendment of v0.3)",
            "source": str(CLASSIFIED.name),
            "operationalisation": (
                "Out-of-corpus = cited OpenAlex ID not equal to any "
                "in-corpus paper's openalex_id. Purely structural."
            ),
            "min_support_for_share_lists": MIN_SUPPORT,
            "distinct_out_of_corpus_works": n_distinct,
            "titles_resolved": False,
        },
        "by_total": by_total,
        "b_leaning": b_leaning,
        "a_leaning": a_leaning,
        "resolved_titles": {},
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(bare_envelope, f, indent=2, ensure_ascii=False)
    print(f"\nWrote bare ranking (titles not yet resolved) to {OUT}")

    # Now resolve titles for the top entries across all three lists.
    ids_to_resolve = set()
    for lst in (by_total[:TOP_N_RESOLVE],
                b_leaning[:TOP_N_RESOLVE],
                a_leaning[:TOP_N_RESOLVE]):
        for r in lst:
            ids_to_resolve.add(r["cited_openalex_id"])

    print(f"\nResolving titles for top entries of all three lists...")
    resolved = resolve_titles(list(ids_to_resolve))

    bare_envelope["provenance"]["titles_resolved"] = True
    bare_envelope["resolved_titles"] = resolved
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(bare_envelope, f, indent=2, ensure_ascii=False)

    show("MOST-CITED out-of-corpus works", by_total, resolved)
    show(f"B-LEANING foundational (min {MIN_SUPPORT} A+B)", b_leaning, resolved)
    show(f"A-LEANING foundational (min {MIN_SUPPORT} A+B)", a_leaning, resolved)

    print(f"Wrote final ranking with titles to {OUT}")


if __name__ == "__main__":
    main()