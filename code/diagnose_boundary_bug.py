"""
Diagnostic (v0.3): test two explanations for the 9 boundary papers.

Hypotheses to test on each of the 9 boundary papers:

  H1 (composite-key collision): two distinct DOI-less papers from
      Cluster A and Cluster B happened to hash to the same composite
      dedup key (surname|year|title-fingerprint) and got merged. The
      "boundary" tag is then an artefact of the merge, not a real
      both-queries match. Signature: dedup_key_type == "composite"
      AND multiple distinct OpenAlex IDs in the raw files map to that
      key, split across the two corpora.

  H2 (modality filter never applied): the protocol requires Cluster
      B papers to mention a neural recording modality (EEG/MEG/fNIRS/
      fMRI/ECoG/iEEG). If a paper is in the boundary set yet has no
      modality term in its title or abstract, the filter wasn't run.

This script does not modify any data. It re-reads the raw cluster files
plus the merged master and dumps, per boundary paper:

  - dedup key, key type
  - all raw records (from A and B) that produce the same key
  - modality-term check on the merged record's title+abstract
  - cluster-A and cluster-B query-term matches in title+abstract
    (independent re-check; protocol v0.3 vocabulary)

Read-only; prints a report.

Reads:
  data/raw/cluster_A_core_*.json   (most recent)
  data/raw/cluster_B_core_*.json   (most recent)
  data/interim/master_deduplicated.json
"""

import json
import re
from collections import defaultdict
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
INTERIM = PROJECT_ROOT / "data" / "interim" / "master_deduplicated.json"


# --- Protocol v0.3 vocabulary ---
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


# --- Same dedup helpers as 02_deduplicate.py (kept in sync intentionally) ---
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


def reconstruct_abstract(inverted_index):
    if not inverted_index:
        return ""
    pairs = []
    for word, positions in inverted_index.items():
        for pos in positions:
            pairs.append((pos, word))
    pairs.sort()
    return " ".join(w for _, w in pairs)


def load_latest(prefix):
    matches = sorted(RAW_DIR.glob(f"{prefix}_*.json"))
    if not matches:
        raise FileNotFoundError(f"No files matching {prefix}_*.json")
    with open(matches[-1], "r", encoding="utf-8") as f:
        return json.load(f)["results"]


def found(text, terms):
    return [t for t in terms if t in text]


def explain_a(text):
    spec = found(text, CLUSTER_A_SPECIFIC)
    broad = found(text, CLUSTER_A_BROAD)
    cooc = found(text, CLUSTER_A_COOCCUR)
    bits = []
    if spec:
        bits.append("specific: " + ", ".join(spec))
    if broad and cooc:
        bits.append(f"broad {broad} with cognition {cooc}")
    elif broad and not cooc:
        bits.append(f"broad {broad} WITHOUT cognition co-occurrence "
                    f"(should NOT satisfy Cluster A)")
    if not bits:
        bits.append("NO Cluster A terms in title+abstract")
    return "; ".join(bits)


def explain_b(text):
    hits = found(text, CLUSTER_B_TERMS)
    return ", ".join(hits) if hits else "NO Cluster B terms in title+abstract"


def explain_modality(text):
    hits = found(text, MODALITY_TERMS)
    return ", ".join(hits) if hits else (
        "NO neural-recording modality term in title+abstract "
        "(the modality filter would exclude it)"
    )


def main():
    print("Loading raw corpora and merged master...")
    raw_a = load_latest("cluster_A_core")
    raw_b = load_latest("cluster_B_core")
    with open(INTERIM, "r", encoding="utf-8") as f:
        master_env = json.load(f)
    master = master_env["records"]
    print(f"  Cluster A raw: {len(raw_a)} records")
    print(f"  Cluster B raw: {len(raw_b)} records")
    print(f"  Master:        {len(master)} unique\n")

    # Index raw records by dedup key, separately per corpus.
    raw_index = {"A": defaultdict(list), "B": defaultdict(list)}
    for r in raw_a:
        k, kt = dedup_key(r)
        raw_index["A"][k].append((r, kt))
    for r in raw_b:
        k, kt = dedup_key(r)
        raw_index["B"][k].append((r, kt))

    boundary = [m for m in master if m.get("clusters") == ["A", "B"]]
    print(f"Boundary set in master: {len(boundary)} papers\n")

    h1_hits = 0
    h2_hits = 0

    for idx, m in enumerate(boundary, 1):
        key = m["dedup_key"]
        ktype = m["dedup_key_type"]
        title = m.get("title") or "(no title)"
        full = m.get("_full") or {}
        abstract = reconstruct_abstract(full.get("abstract_inverted_index"))
        text = (title + " " + abstract).lower()

        raw_a_matches = raw_index["A"].get(key, [])
        raw_b_matches = raw_index["B"].get(key, [])
        a_ids = sorted({r.get("id") for r, _ in raw_a_matches if r.get("id")})
        b_ids = sorted({r.get("id") for r, _ in raw_b_matches if r.get("id")})
        all_ids = sorted(set(a_ids) | set(b_ids))

        print("=" * 78)
        print(f"[{idx}/{len(boundary)}] {title}")
        print(f"  dedup_key      : {key}")
        print(f"  dedup_key_type : {ktype}")
        print(f"  raw A records sharing this key: {len(raw_a_matches)} "
              f"(distinct OAIDs: {len(a_ids)})")
        print(f"  raw B records sharing this key: {len(raw_b_matches)} "
              f"(distinct OAIDs: {len(b_ids)})")
        print(f"  distinct OAIDs across A and B for this key: {len(all_ids)}")

        # H1 evidence: composite key collision (different OAIDs across A and B)
        is_h1 = (ktype == "composite" and len(a_ids) >= 1
                 and len(b_ids) >= 1 and set(a_ids) != set(b_ids))
        if is_h1:
            h1_hits += 1
            print("  -> H1: possible composite-key collision; the A-side and B-side")
            print("     OpenAlex IDs differ, so different papers may share one key.")
            for oa in a_ids:
                rec = next(r for r, _ in raw_a_matches if r.get("id") == oa)
                print(f"       A: {oa}")
                print(f"          {rec.get('display_name')}")
                print(f"          DOI: {rec.get('doi')}")
            for oa in b_ids:
                rec = next(r for r, _ in raw_b_matches if r.get("id") == oa)
                print(f"       B: {oa}")
                print(f"          {rec.get('display_name')}")
                print(f"          DOI: {rec.get('doi')}")

        # H2 evidence: missing modality term
        mod = explain_modality(text)
        if mod.startswith("NO neural-recording"):
            h2_hits += 1

        # Independent protocol-term re-check on the merged record
        print(f"  Cluster A terms (title+abstract): {explain_a(text)}")
        print(f"  Cluster B terms (title+abstract): {explain_b(text)}")
        print(f"  Modality term (title+abstract)  : {mod}")
        print()

    print("=" * 78)
    print(f"SUMMARY")
    print(f"  Boundary papers with H1 composite-collision signature: "
          f"{h1_hits} / {len(boundary)}")
    print(f"  Boundary papers with H2 missing-modality signature:    "
          f"{h2_hits} / {len(boundary)}")
    print("\nH1: different papers merged on one composite key.")
    print("H2: papers the modality filter would remove from Cluster B.")
    print("A paper can meet both.")


if __name__ == "__main__":
    main()