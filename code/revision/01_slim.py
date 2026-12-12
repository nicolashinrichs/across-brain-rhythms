"""Stream the full OpenAlex corpus files record by record and write slim copies.

Reads the full pipeline outputs in data/ (complete OpenAlex records, including
authorship and affiliation data):
  data/processed/classified_v2.json.gz        (2,199-record v0.4 corpus)
  data/interim/master_deduplicated_v2.json.gz (6,337-record v0.4 deduplicated set)
Writes into data/derived:
  slim_classified_v2.json.gz, slim_dedup_v2.json.gz

The slim files keep only the OpenAlex ID, year, type, DOI, title, abstract,
referenced works, cluster label and matched query terms; no author or
affiliation fields. The input files are pretty-printed with indent=2, so each
record starts at a line "    {" and ends at "    }" or "    },". Streaming keeps
memory to one record.
"""
import gzip, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data"  # the archived pipeline outputs in data/processed and data/interim
OUT = ROOT / "data/derived"


def stream_records(path):
    in_records = False
    buf = None
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if not in_records:
                if line.startswith('  "records": ['):
                    in_records = True
                continue
            if buf is None:
                if line.rstrip("\n") == "    {":
                    buf = [line]
                elif line.startswith("  ]"):
                    return
                continue
            buf.append(line)
            if line.rstrip("\n").rstrip(",") == "    }":
                yield json.loads("".join(buf).rstrip().rstrip(","))
                buf = None


def abstract_text(inv):
    if not inv:
        return ""
    pairs = sorted((p, w) for w, ps in inv.items() for p in ps)
    text = " ".join(w for _, w in pairs)
    return re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", "[e-mail-removed]", text)  # see README


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for r in stream_records(SRC / "processed/classified_v2.json.gz"):
        full = r.get("_full") or {}
        tr = r.get("text_filter_trace") or {}
        rows.append({
            "id": r["openalex_id"], "label": r["label"],
            "year": r.get("publication_year"), "type": (full.get("type") or "").lower(),
            "doi": r.get("doi_normalized"), "title": r.get("title") or "",
            "abstract": abstract_text(full.get("abstract_inverted_index")),
            "refs": full.get("referenced_works") or [],
            "b_hits": tr.get("b_hits", []), "a_specific_hits": tr.get("a_specific_hits", []),
            "a_broad_hits": tr.get("a_broad_hits", []),
        })
    with gzip.open(OUT / "slim_classified_v2.json.gz", "wt", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False)
    print("classified_v2 records:", len(rows))

    rows = []
    for r in stream_records(SRC / "interim/master_deduplicated_v2.json.gz"):
        full = r.get("_full") or {}
        has_abs = bool(abstract_text(full.get("abstract_inverted_index")).strip())
        rows.append({
            "id": r["openalex_id"], "year": r.get("publication_year"),
            "type": (full.get("type") or r.get("type") or "").lower(),
            "clusters": r.get("clusters", []), "has_abstract": has_abs,
            "title": r.get("title") or "",
            # references kept only for excluded (no-abstract) records, for the sensitivity check
            "refs": [] if has_abs else (full.get("referenced_works") or []),
        })
    with gzip.open(OUT / "slim_dedup_v2.json.gz", "wt", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False)
    print("dedup_v2 records:", len(rows))


if __name__ == "__main__":
    sys.exit(main())
