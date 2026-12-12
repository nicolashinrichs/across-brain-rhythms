"""
Stage 02: Deduplication across the Cluster A and Cluster B corpora.

Deduplication rule of protocol v0.3 (Supplementary Appendix A.1):
  - Primary key: DOI, normalised (strip https://doi.org/ prefix, lowercased).
  - Fallback key (records lacking a DOI): composite of
      first-author surname + publication year + title fingerprint
    where:
      * surname  = OpenAlex structured family name if present,
                   else last whitespace-separated token of the
                   author display name
      * fingerprint = first 10 alphanumeric chars of the title,
                      lowercased, whitespace removed

Output: data/interim/master_deduplicated.json
Each unique paper appears once, tagged with source clusters
("A", "B", or both). Final A-only / B-only / boundary assignment
is done in 03_classify.py.

Two choices fill gaps in the protocol's description of this rule without
departing from it:
  - DOI normalisation: strip the URL prefix, lowercase.
  - Surname: structured family name, else the last token of the name.
"""

import json
import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"


def load_latest(prefix):
    """Load the most recent raw file matching a prefix. Returns (provenance, results)."""
    matches = sorted(RAW_DIR.glob(f"{prefix}_*.json"))
    if not matches:
        raise FileNotFoundError(f"No files matching {prefix}_*.json in {RAW_DIR}")
    latest = matches[-1]
    print(f"Loading {latest.name}")
    with open(latest, "r", encoding="utf-8") as f:
        envelope = json.load(f)
    return envelope["provenance"], envelope["results"]


def normalize_doi(doi):
    """Strip the URL prefix and lowercase. Returns None if no DOI."""
    if not doi:
        return None
    d = doi.strip().lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi.org/"):
        if d.startswith(prefix):
            d = d[len(prefix):]
            break
    return d or None


def first_author_surname(record):
    """
    Extract first-author surname.
    Prefer OpenAlex structured family name; fall back to the last
    whitespace-separated token of the author display name.
    Returns "" if no author information is available.
    """
    authorships = record.get("authorships") or []
    if not authorships:
        return ""
    # First author = authorship with author_position == "first",
    # else the first list element as a fallback.
    first = None
    for a in authorships:
        if a.get("author_position") == "first":
            first = a
            break
    if first is None:
        first = authorships[0]

    author = first.get("author") or {}
    # OpenAlex sometimes exposes structured names; check common keys.
    family = author.get("family_name") or author.get("last_name")
    if family:
        return family.strip().lower()

    display = (author.get("display_name") or "").strip()
    if not display:
        return ""
    return display.split()[-1].lower()


def title_fingerprint(record):
    """First 10 alphanumeric chars of the title, lowercased, no whitespace."""
    title = record.get("display_name") or record.get("title") or ""
    alnum = re.sub(r"[^a-z0-9]", "", title.lower())
    return alnum[:10]


def dedup_key(record):
    """
    Return (key, key_type).
    key_type is "doi" when a normalised DOI exists, else "composite".
    """
    nd = normalize_doi(record.get("doi"))
    if nd:
        return nd, "doi"
    surname = first_author_surname(record)
    year = record.get("publication_year")
    fp = title_fingerprint(record)
    composite = f"{surname}|{year}|{fp}"
    return composite, "composite"


def index_corpus(results, cluster_label):
    """
    Build a dict: dedup_key -> merged record.
    Records within a corpus that collide on key are merged (first wins,
    collision counted). Returns (index, stats).
    """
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
            # keep the first occurrence; record the cluster either way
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
            "_full": r,  # keep the full OpenAlex record for later stages
        }
        index[key] = slim
    return index, stats


def main():
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)

    prov_a, results_a = load_latest("cluster_A_core")
    prov_b, results_b = load_latest("cluster_B_core")

    print("\n--- Building indices ---")
    index_a, stats_a = index_corpus(results_a, "A")
    index_b, stats_b = index_corpus(results_b, "B")

    print(f"\nCluster A: {stats_a}")
    print(f"Cluster B: {stats_b}")

    # Merge: union of keys across the two indices.
    master = {}
    for key, rec in index_a.items():
        master[key] = rec
    boundary_keys = set()
    for key, rec in index_b.items():
        if key in master:
            # Same paper present in both corpora -> boundary candidate.
            master[key]["_clusters"].add("B")
            boundary_keys.add(key)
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

    # Sanity checks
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

    # Show a sample of boundary papers for eyeball verification
    print("\n--- Sample boundary papers (up to 15) ---")
    shown = 0
    for r in master.values():
        if r["_clusters"] == {"A", "B"}:
            print(f"  [{r['publication_year']}] {r['dedup_key_type']} | "
                  f"{r['title']}")
            shown += 1
            if shown >= 15:
                break
    if both == 0:
        print("  (none)")

    # Serialise. Convert sets to sorted lists for JSON.
    out_records = []
    for r in master.values():
        rec = dict(r)
        rec["clusters"] = sorted(rec.pop("_clusters"))
        out_records.append(rec)

    out_path = INTERIM_DIR / "master_deduplicated.json"
    envelope = {
        "provenance": {
            "stage": "02_deduplicate",
            "cluster_A_source_timestamp": prov_a["extraction_timestamp_utc"],
            "cluster_B_source_timestamp": prov_b["extraction_timestamp_utc"],
            "unique_papers": len(master),
            "cluster_A_only": only_a,
            "cluster_B_only": only_b,
            "boundary": both,
            "dedup_method": "Protocol v0.3: normalised DOI as the primary "
                            "key, with a composite fallback key "
                            "(surname|year|title-fingerprint) for "
                            "records without a DOI.",
        },
        "records": out_records,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2, ensure_ascii=False)

    print(f"\nWrote {len(out_records)} unique records to {out_path}")


if __name__ == "__main__":
    main()