"""
Stage 02 (protocol v0.4): deduplicate the v0.4 corpus pair.

Inputs:
  - Cluster A: original v0.3 file (cluster_A_core_<ts>.json, not v2;
    Cluster A vocabulary was not changed in the v0.4 amendment).
  - Cluster B: new v0.4 file (cluster_B_core_v2_<ts>.json).

Output:
  - data/interim/master_deduplicated_v2.json

Logic is identical to 02_deduplicate.py: DOI primary key (normalised),
composite fallback (surname|year|title-fingerprint). The v0.3 output
file (master_deduplicated.json) is not touched.

v0.3 outputs stay unchanged; v0.4 outputs go to parallel files with the
_v2 suffix.
"""

import json
import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"


def load_latest(pattern):
    """Load the most recent raw file matching a glob pattern."""
    matches = sorted(RAW_DIR.glob(pattern))
    if not matches:
        raise FileNotFoundError(f"No files matching {pattern} in {RAW_DIR}")
    latest = matches[-1]
    print(f"Loading {latest.name}")
    with open(latest, "r", encoding="utf-8") as f:
        envelope = json.load(f)
    return envelope["provenance"], envelope["results"]


def normalize_doi(doi):
    if not doi:
        return None
    d = doi.strip().lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi.org/"):
        if d.startswith(prefix):
            d = d[len(prefix):]
            break
    return d or None


def first_author_surname(record):
    authorships = record.get("authorships") or []
    if not authorships:
        return ""
    first = None
    for a in authorships:
        if a.get("author_position") == "first":
            first = a
            break
    if first is None:
        first = authorships[0]
    author = first.get("author") or {}
    family = author.get("family_name") or author.get("last_name")
    if family:
        return family.strip().lower()
    display = (author.get("display_name") or "").strip()
    if not display:
        return ""
    return display.split()[-1].lower()


def title_fingerprint(record):
    title = record.get("display_name") or record.get("title") or ""
    alnum = re.sub(r"[^a-z0-9]", "", title.lower())
    return alnum[:10]


def dedup_key(record):
    nd = normalize_doi(record.get("doi"))
    if nd:
        return nd, "doi"
    surname = first_author_surname(record)
    year = record.get("publication_year")
    fp = title_fingerprint(record)
    return f"{surname}|{year}|{fp}", "composite"


def index_corpus(results, cluster_label):
    index = {}
    stats = {"records": len(results), "doi_keys": 0,
             "composite_keys": 0, "within_corpus_collisions": 0}
    for r in results:
        key, ktype = dedup_key(r)
        if ktype == "doi":
            stats["doi_keys"] += 1
        else:
            stats["composite_keys"] += 1
        if key in index:
            stats["within_corpus_collisions"] += 1
            index[key]["_clusters"].add(cluster_label)
            continue
        slim = {
            "openalex_id": r.get("id"),
            "doi_normalized": normalize_doi(r.get("doi")),
            "title": r.get("display_name") or r.get("title"),
            "publication_year": r.get("publication_year"),
            "type": r.get("type"),
            "dedup_key": key,
            "dedup_key_type": ktype,
            "_clusters": {cluster_label},
            "_full": r,
        }
        index[key] = slim
    return index, stats


def main():
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)

    # Specific patterns: avoid matching cluster_A_core_v2 if one ever
    # exists, and ensure cluster_B_core picks only the v2 file.
    prov_a, results_a = load_latest("cluster_A_core_2*.json")
    prov_b, results_b = load_latest("cluster_B_core_v2_*.json")

    print("\n--- Building indices ---")
    index_a, stats_a = index_corpus(results_a, "A")
    index_b, stats_b = index_corpus(results_b, "B")

    print(f"\nCluster A: {stats_a}")
    print(f"Cluster B: {stats_b}")

    master = {}
    for key, rec in index_a.items():
        master[key] = rec
    for key, rec in index_b.items():
        if key in master:
            master[key]["_clusters"].add("B")
        else:
            master[key] = rec

    only_a = sum(1 for r in master.values() if r["_clusters"] == {"A"})
    only_b = sum(1 for r in master.values() if r["_clusters"] == {"B"})
    both = sum(1 for r in master.values() if r["_clusters"] == {"A", "B"})

    print("\n--- Merge result ---")
    print(f"Unique papers total:        {len(master)}")
    print(f"  Cluster A only:           {only_a}")
    print(f"  Cluster B only:           {only_b}")
    print(f"  Boundary (in both):       {both}")

    print("\n--- Sanity checks ---")
    print(f"only_a + only_b + both = {only_a + only_b + both} "
          f"(should equal unique total {len(master)})")
    raw_unique_a = len(index_a)
    raw_unique_b = len(index_b)
    print(f"Unique in A index: {raw_unique_a}, unique in B index: {raw_unique_b}")
    print(f"Expected unique total if no overlap: {raw_unique_a + raw_unique_b}")
    print(f"Actual unique total: {len(master)} "
          f"(difference = {raw_unique_a + raw_unique_b - len(master)} "
          f"= number of boundary papers, should match 'both' = {both})")

    # Compare boundary set against v0.3 for context
    print("\n--- Comparison vs v0.3 ---")
    print(f"v0.3 dedup result was: 2143 A_only, 2907 B_only, 9 boundary, "
          f"5059 unique")
    print(f"v0.4 dedup result is:  {only_a} A_only, {only_b} B_only, "
          f"{both} boundary, {len(master)} unique")
    print(f"  (v0.4 numbers reflect expanded Cluster B vocabulary only; "
          f"text-match post-filter and neural-recording modality filter still "
          f"to be applied downstream)")

    out_records = []
    for r in master.values():
        rec = dict(r)
        rec["clusters"] = sorted(rec.pop("_clusters"))
        out_records.append(rec)

    out_path = INTERIM_DIR / "master_deduplicated_v2.json"
    envelope = {
        "provenance": {
            "stage": "02_deduplicate_v2",
            "protocol_version": "v0.4 (amendment of v0.3)",
            "cluster_A_source_timestamp": prov_a["extraction_timestamp_utc"],
            "cluster_B_source_timestamp": prov_b["extraction_timestamp_utc"],
            "cluster_A_source": "v0.3 (unchanged vocabulary)",
            "cluster_B_source": "v0.4 (expanded vocabulary)",
            "unique_papers": len(master),
            "cluster_A_only": only_a,
            "cluster_B_only": only_b,
            "boundary": both,
            "dedup_method": "Protocol v0.3: normalised DOI as the primary "
                            "key, with a composite fallback key "
                            "(surname|year|title-fingerprint) for "
                            "records without a DOI. Unchanged in v0.4.",
            "downstream_note": "These counts precede the text filter "
                               "(Stage 02b) and the neural-recording "
                               "modality filter (Stage 02c). The final "
                               "v0.4 numbers come after both.",
        },
        "records": out_records,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2, ensure_ascii=False)

    print(f"\nWrote {len(out_records)} unique records to {out_path}")


if __name__ == "__main__":
    main()