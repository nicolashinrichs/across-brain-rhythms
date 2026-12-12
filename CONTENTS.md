# Contents and scope of this archive

This repository holds the bibliometric analysis code and data for the review
article "Across-Brain Rhythms" (see `README.md`). Each release is archived on
Zenodo.

## Included

- The full analysis pipeline (`code/`) for both the original protocol (v0.3)
  and the v0.4 amendment; `README.md` lists which scripts belong to each.
- The three OpenAlex extraction snapshots (`data/raw/`) and all intermediates
  and processed outputs (`data/`); large JSON files are gzip-compressed.
- Pipeline figures and summary tables (`data/processed/`).
- The analyses and figures in the paper (`code/revision/`, `code/figures/`)
  with their inputs and outputs (`data/derived/`, `data/archived/`).

## Excluded, and why

- The written protocol (version 0.3) and its version 0.4 amendment: not
  included; the methods are described in the Supplementary Material,
  Appendix A.1.
- Exploratory notebook: a pandas walkthrough on dry-run data, never used for the
  reported analyses.
- Boundary-review documents (`.docx`): a manual review aid that produced no
  reported result.
- Dry-run and test extraction snapshots: pre-analysis scaffolding, not part of
  the 2,199-paper corpus.
- Pre-extraction count checks (`check_count_*.py`), a dry-run extraction script,
  a read-only citation ID check (`05_citation_diagnostic.py`) and a one-paper
  debugging script: scaffolding that produced no reported result.
- Working notes and project-management records, with no bearing on
  reproducing the results.
- Local environment files (`.env`, virtual environment, caches).

Nothing affecting the reported numbers has been removed. Every analysis stage,
and its inputs and outputs, is present.
