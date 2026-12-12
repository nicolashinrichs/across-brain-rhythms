# Reproducing the analysis

This file covers the extraction pipeline in `code/`. The numbers and figures in the paper come from `code/revision/`, which reads the `.json.gz` files directly and calls no API, and from `code/figures/`, which reads no data. See `README.md`.

## Environment

- Python 3.12 for the pipeline in `code/` (developed on 3.12.4).
- Install dependencies:

      python -m venv .venv
      source .venv/bin/activate        # Windows: .venv\Scripts\activate
      pip install -r requirements.txt

  `requirements.txt` lists the direct dependencies. `requirements-lock.txt` is
  the full `pip freeze` of the pipeline environment (the stages in `code/`).
  The scripts in `code/revision/` and `code/figures/` ran with Python 3.9.6,
  numpy 2.0.2, scipy 1.13.1, matplotlib 3.9.4 and opencv-python 5.0.0.93
  (see `README.md`).

## One-time setup

1. Expand the bundled data (the scripts read uncompressed JSON):

       bash scripts/decompress_data.sh

   This gunzips every `data/**/*.json.gz` in place, keeping the `.gz`
   originals. It expands to roughly 1.4 GB.

2. Set the OpenAlex "polite pool" contact email. Only the extraction and
   title-resolution stages and the diagnostic `test_strict_search.py` call
   the API:

       cp .env.example .env
       # edit .env and set OPENALEX_EMAIL=you@example.com

## Run order

The bundled `data/` already contains every intermediate and output, so any
single stage can be re-run against the committed inputs. To rebuild the v0.4
results from scratch, run in order:

    python code/01_extract_cluster_A.py
    python code/01_extract_cluster_B_v2.py
    python code/02_deduplicate_v2.py
    python code/02b_text_filter.py
    python code/02c_section23_filter.py
    python code/03_classify_v2.py
    python code/04_publication_counts_v2.py
    python code/05b_citation_matrix_v2.py
    python code/05b_foundational_ranking_v2.py
    python code/06_institutional_analysis_v2.py
    python code/06b_institutional_scatter_v2.py
    python code/07_keyword_heatmap_v2.py
    python code/08_citation_flow_v2.py
    python code/08_publication_timeseries_v2.py
    python code/09_foundational_top10_v2.py

The original v0.3 path is `01_extract_cluster_A.py`, `01_extract_cluster_B.py`,
`02_deduplicate.py`, `03_classify.py`, `04_publication_counts.py`,
`05b_citation_matrix.py` and `05b_foundational_ranking.py`. It has no text
filter (02b), no modality filter (02c) and no stages 06 to 09.

Stages `01_extract_*` and `05b_foundational_ranking_v2.py` call the OpenAlex API.
The remaining stages are offline and deterministic against the committed data.

## Notes

- Figures are written to `data/processed/` as PNG. Value axes start at zero,
  except in the log-log institutional scatter.
- Each `data/raw/*.json` records its query, or a description of it, and
  its extraction time in a `provenance` block. `01_extract_cluster_B_v2.py`
  sends the 26-phrase v0.4 query; the extraction of 4 June 2026 also
  queried "two-brain", which the text filter drops. OpenAlex updates
  continuously, so exact counts may drift on re-extraction.
- The v0.4 pipeline (run order above) is the documented path. The v0.3
  scripts are kept with their outputs. Their deduplication step and
  `diagnose_boundary_bug.py` load the last `cluster_B_core_*.json` in name
  order, which is the v0.4 file, so to re-run them keep only the v0.3 raw
  Cluster B snapshot (`cluster_B_core_20260515*.json`) in `data/raw/`.
