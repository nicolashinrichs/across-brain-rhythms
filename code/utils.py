"""
Shared utilities for the bibliometric extraction pipeline.
"""

import os
import json
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv


# Resolve the project root from this file's location, so paths work
# no matter where the script is run from.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"


def load_config():
    """
    Load configuration from .env in the project root.
    Returns a dict of config values.
    """
    load_dotenv(PROJECT_ROOT / ".env")

    email = os.getenv("OPENALEX_EMAIL")
    if not email:
        raise ValueError(
            "OPENALEX_EMAIL not set in .env. "
            "Add a line: OPENALEX_EMAIL=your.email@example.com"
        )

    return {"openalex_email": email}


def save_raw_results(name, results, query_description, openalex_snapshot=None):
    """
    Save raw API results to data/raw/ with provenance metadata.

    Parameters
    ----------
    name : str
        Short identifier for this extraction (e.g. 'hyperscanning_2024').
        Used in the filename.
    results : list
        The raw records returned by the API.
    query_description : str
        Human-readable description of the query for the provenance record.
    openalex_snapshot : str, optional
        OpenAlex snapshot version (e.g. '2026-04'), if known.

    Returns
    -------
    Path
        The path to the saved file.
    """
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    filename = f"{name}_{timestamp}.json"
    filepath = RAW_DATA_DIR / filename

    envelope = {
        "provenance": {
            "name": name,
            "query_description": query_description,
            "extraction_timestamp_utc": timestamp,
            "openalex_snapshot": openalex_snapshot,
            "n_records": len(results),
        },
        "results": results,
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2, ensure_ascii=False)

    return filepath

from pyalex import Works, config as pyalex_config
from tqdm import tqdm


def configure_pyalex(email):
    """
    Configure pyalex with the polite-pool email.
    Call once at the start of any script that uses pyalex.
    """
    pyalex_config.email = email


def fetch_works(filters, description=""):
    """
    Run an OpenAlex /works query with the given filters and return
    all results as a list of dicts.

    Parameters
    ----------
    filters : dict
        pyalex filter spec. Example:
        {"title_and_abstract.search": "hyperscanning",
         "from_publication_date": "2024-01-01",
         "to_publication_date": "2024-12-31",
         "type": "article|review"}
    description : str
        Optional human-readable description, printed before the query runs.

    Returns
    -------
    list of dict
        All matching OpenAlex Work records.
    """
    if description:
        print(f"Running query: {description}")

    query = Works().filter(**filters)
    total = query.count()
    print(f"  Total results: {total}")

    if total == 0:
        return []

    results = []
    for page in tqdm(query.paginate(per_page=200, n_max=None),
                     desc="  Fetching pages",
                     unit="page"):
        results.extend(page)

    print(f"  Collected {len(results)} records.")
    return results