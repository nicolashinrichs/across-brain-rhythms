# Across-Brain Rhythms: code and data

Code and data for the review article "Across-Brain Rhythms" by Nicolás Hinrichs, Merle Fairhurst, Benjamin Rieger, Konrad Lehmann, Dimitris Bolis, Agustín Ibáñez and Leonhard Schilbach (Neuroscience & Biobehavioral Reviews, submitted).

The repository holds the bibliometric analysis behind Fig. 1, Supplementary Fig. S1, Supplementary Table S1 and the precision audit in Supplementary Appendix A.1. It compares the literatures on rhythmic cognition (Cluster A) and on hyperscanning (Cluster B) from 2010 to 2025. It also holds the code that draws Fig. 2 and the graphical abstract. No new data were collected. All records come from OpenAlex. Cluster A was extracted on 15 May 2026 and Cluster B on 4 June 2026, following a written protocol (v0.3) amended as v0.4 on 15 June 2026 (methods in Supplementary Appendix A.1). The reported corpus (v0.4) is 2,199 papers: 1,208 Cluster A only, 963 Cluster B only and 28 boundary.

## Pipeline

The original extraction pipeline was built by Benjamin Rieger. Scripts in `code/` are numbered by stage and share `code/utils.py` (OpenAlex query and provenance helpers). The v0.4 path, whose results the paper reports, runs `01_extract_cluster_A.py`, `02b_text_filter.py`, `02c_section23_filter.py` and the `_v2` scripts, in the order given in `REPRODUCING.md`. The scripts `01_extract_cluster_B.py`, `02_deduplicate.py`, `03_classify.py`, `04_publication_counts.py`, `05b_citation_matrix.py` and `05b_foundational_ranking.py` implement v0.3 and are kept with their outputs.

| Stage | Script | Does |
|-------|--------|------|
| 01 | `01_extract_cluster_A.py`, `01_extract_cluster_B*.py` | OpenAlex extraction per cluster |
| 02 | `02_deduplicate*.py` | DOI and composite-key deduplication |
| 02b | `02b_text_filter.py` | literal title/abstract text-match filter, PAC modality rule |
| 02c | `02c_section23_filter.py` | neural-recording modality filter |
| 03 | `03_classify*.py` | A-only / B-only / boundary partition |
| 04 | `04_publication_counts*.py` | counts by cluster and year |
| 05b-i | `05b_citation_matrix*.py` | in-corpus citation-flow matrix |
| 05b-ii-a | `05b_foundational_ranking*.py` | out-of-corpus foundational citation ranking |
| 06 | `06_institutional_analysis_v2.py`, `06b_institutional_scatter_v2.py` | institutional contribution (fractional credit) |
| 07 | `07_keyword_heatmap_v2.py` | keyword frequency heatmaps |
| 08 | `08_citation_flow_v2.py`, `08_publication_timeseries_v2.py` | flow and time-series figures |
| 09 | `09_foundational_top10_v2.py` | top foundational works figure |

Diagnostic scripts (`diagnose_boundary_bug.py`, `diagnose_text_match.py`,
`sample_pac_only.py`, `sanity_check_modality_drops.py`, `test_strict_search.py`,
`validate_boundary.py`) write nothing; they are the checks behind the v0.4
amendment of the protocol.

## Repository layout

- `code/` the original pipeline.
- `code/revision/` the analyses behind the reported numbers, Fig. 1 and Supplementary Fig. S1 (see below).
- `code/figures/` scripts that draw Fig. 2 and the graphical abstract; `code/figures/assets/` holds the drawing in Fig. 2a.
- `data/derived/`, `data/archived/` inputs and outputs of `code/revision/`.
- `data/raw/` OpenAlex extraction snapshots (gzipped JSON, with embedded query provenance).
- `data/interim/` deduplicated and filtered intermediates (gzipped JSON).
- `data/processed/` classified corpus, citation matrix, rankings, institutional analysis, figures, summary tables.
- `scripts/decompress_data.sh` one-time helper to expand the gzipped data.

Large JSON files are gzip-compressed (about 9x) so every file stays under
common size limits. The pipeline scripts in `code/` read the uncompressed
`.json`, so run the decompress step once before re-running them (see
`REPRODUCING.md`). The scripts in `code/revision/` read the `.json.gz` files
directly.

## Reproducing

See `REPRODUCING.md` for the extraction pipeline in `code/`. The numbers and figures in the paper come from the scripts in the next section.

## Analyses and figures in the paper

```
code/revision/01_slim.py               full records in data/processed and data/interim -> slim records in data/derived
code/revision/02_revision_analyses.py  the main-query bibliometric numbers; writes data/derived/results.json, the figure-data CSVs and the precision-audit sheet
code/revision/03_figures.py            Fig. 1 and Supplementary Fig. S1
code/revision/04_sensitivity_no_generic_terms.py  every result recomputed without the generic Cluster B terms "neural synchronisation" and "neural coupling", with the precision-audit results and the papers without institution records
code/figures/fig2.py                   Fig. 2 (a, drawing of a conversation; b, augmented Forman-Ricci curvature of two toy graphs; c, levels across partners)
code/figures/fig2b_graphs.py           the toy graphs of Fig. 2b and their curvature (imported by fig2.py and graphical_abstract.py; writes no file)
code/figures/graphical_abstract.py     the graphical abstract
```

- `data/derived/results.json` holds the main-query numbers reported in the text, Supplementary Appendix A.1 and Supplementary Table S1. Three groups are stored instead in `data/derived/sensitivity_no_generic.json`, next to the stricter-query results: the precision-audit results (72 of 100, 4 of 27, 68 of 73), the papers without institution records (133 A and 65 B, 198 in all) and the two top-ten lists of cited works. The CSV files hold the data plotted in Fig. 1 and Supplementary Fig. S1.
- `data/derived/precision-audit-sheet.csv` is the random sample of 100 Cluster B papers rated for the precision audit (Supplementary Appendix A.1), with one rater's ratings (N.H.) and a one-line reason for each paper.
- `data/derived/sensitivity_no_generic.json` and `sensitivity-no-generic-terms.md` give the precision computed from the audit sheet and every result under the main query and under the stricter query without "neural synchronisation" and "neural coupling". They also list the conclusions that hold under both. `sensitivity_institutional_credit.csv` gives each institution's credit under both queries.
- `data/archived/` holds copies of seven pipeline outputs from `data/processed/`, which `code/revision/` reads; `02_revision_analyses.py` checks its own counts against them before computing anything new.
- In the slim records, e-mail addresses written as name@domain that OpenAlex had included in abstract text are replaced by `[e-mail-removed]`; this changes no reported number. One abstract (W2405165624) lists four addresses in the grouped form {names}@domain, which this rule does not catch. The full OpenAlex records in `data/raw/`, `data/interim/` and `data/processed/` are unchanged and still contain these addresses.

From the repository root:

```
python3 code/revision/02_revision_analyses.py   # stops if a check fails
python3 code/revision/03_figures.py             # writes figures/fig1.* and figures/suppfig-s1.*
python3 code/revision/04_sensitivity_no_generic_terms.py
python3 code/figures/fig2.py                    # writes figures/fig2.*
python3 code/figures/graphical_abstract.py      # writes figures/graphical-abstract.*
```

In the submission, `fig1`, `fig2`, `suppfig-s1` and `graphical-abstract` are named `Figure_1`, `Figure_2`, `Supplementary_Figure_S1` and `Graphical_abstract`.

Each script finds its files relative to its own location. `02_revision_analyses.py` takes under a minute on a laptop and reproduces `results.json` and the CSV files byte for byte. Tested with Python 3.9.6, numpy 2.0.2, scipy 1.13.1, matplotlib 3.9.4 and, for Fig. 2, opencv-python 5.0.0.93 on macOS. The figure scripts use Arial and fall back to matplotlib's default font where Arial is not installed.

## Data provenance

All records come from the OpenAlex API (https://openalex.org), which is openly licensed (CC0). Each raw file records its query, or a description of it, and its extraction time in a `provenance` block. The Cluster B extraction of 4 June 2026 ran before "two-brain" was dropped, so its query held 28 phrases. The text filter removes that term and keeps the twelve terms in 26 spelling variants given in Supplementary Appendix A.1. The 6,337 deduplicated records and the 1,469 records without an abstract include papers returned only by "two-brain". OpenAlex is updated continuously, so a re-extraction at a later date may return a slightly different record set.

Each release of this repository is archived on Zenodo (all versions: https://doi.org/10.5281/zenodo.25340804; version v1.0.0: https://doi.org/10.5281/zenodo.25340805). The archive holds the raw OpenAlex records in `data/raw/` with the code and the derived data.

## Citation

Hinrichs, N., Fairhurst, M., Rieger, B., Lehmann, K., Bolis, D., Ibáñez, A., Schilbach, L., 2026. Across-Brain Rhythms. Neuroscience & Biobehavioral Reviews (submitted). Citation metadata are in `CITATION.cff`.

## Licence

Released under the MIT License (see `LICENSE`).
