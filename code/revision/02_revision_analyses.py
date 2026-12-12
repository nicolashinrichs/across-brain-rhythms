"""Offline analyses on the archived 2,199-record v0.4 corpus (no new OpenAlex query).

Reads:  data/derived/slim_*.json.gz (made by 01_slim.py) and the archived
        pipeline outputs in data/archived (read only).
Writes: data/derived/results.json, the figure-data CSVs in data/derived and
        data/derived/precision-audit-sheet.csv (the 100-paper audit sample;
        ratings already in the sheet are kept).

The main-query numbers come from these files. The asserts at the top reproduce
the headline values of the archived pipeline outputs (2,199 papers; 168:116
articles only) before anything new is computed.
"""
import csv, gzip, json, math, random, re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

SUB = Path(__file__).resolve().parents[2]
WORK = SUB / "data/derived"
ARCH = SUB / "data/archived"
YEARS = list(range(2010, 2026))
SEED = 20261126  # precision-audit sample seed, fixed before sampling

R = {}  # every number the text may cite


def load(name):
    with gzip.open(WORK / name, "rt", encoding="utf-8") as f:
        return json.load(f)


recs = load("slim_classified_v2.json.gz")
dedup = load("slim_dedup_v2.json.gz")
lab = {r["id"]: r["label"] for r in recs}
yr = {r["id"]: r["year"] for r in recs}

# ---------------------------------------------------------------- 0. reproduce
n_lab = Counter(r["label"] for r in recs)
assert len(recs) == 2199 and n_lab == {"A_only": 1208, "B_only": 963, "boundary": 28}, n_lab


def matrix(filter_citing):
    m = defaultdict(Counter)
    for r in recs:
        if not filter_citing(r):
            continue
        for ref in r["refs"]:
            if ref in lab:
                m[r["label"]][lab[ref]] += 1
    return m


m_art = matrix(lambda r: r["type"] != "review")
m_rev = matrix(lambda r: r["type"] == "review")
m_all = matrix(lambda r: True)
assert (m_art["B_only"]["A_only"], m_art["A_only"]["B_only"]) == (168, 116)
assert (m_all["B_only"]["A_only"], m_all["A_only"]["B_only"]) == (176, 133)
assert (m_rev["B_only"]["A_only"], m_rev["A_only"]["B_only"]) == (8, 17)
assert (m_art["A_only"]["A_only"], m_art["B_only"]["B_only"]) == (1770, 4673)
arch = json.load(open(ARCH / "citation_matrix_v2.json"))["matrices"]
for k, m in (("articles_only", m_art), ("reviews_only", m_rev), ("combined", m_all)):
    for a in arch[k]:
        for b in arch[k][a]:
            assert arch[k][a][b] == m[a][b], (k, a, b)
R["corpus"] = {"total": 2199, **dict(n_lab),
               "articles": sum(r["type"] != "review" for r in recs),
               "reviews": sum(r["type"] == "review" for r in recs)}
R["citation_counts"] = {k: {"B_to_A": m["B_only"]["A_only"], "A_to_B": m["A_only"]["B_only"],
                            "ratio": round(m["B_only"]["A_only"] / m["A_only"]["B_only"], 2),
                            "A_to_A": m["A_only"]["A_only"], "B_to_B": m["B_only"]["B_only"]}
                        for k, m in (("articles_only", m_art), ("combined", m_all), ("reviews_only", m_rev))}

# ---------------------------------------------------------------- 1. growth
counts = {L: Counter(r["year"] for r in recs if r["label"] == L) for L in n_lab}
counts["total"] = Counter(r["year"] for r in recs)
with open(WORK / "fig1a_counts.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["year", "A_only", "B_only", "boundary", "total"])
    for y in YEARS:
        w.writerow([y] + [counts[L][y] for L in ("A_only", "B_only", "boundary", "total")])
arch_csv = {row["year"]: row for row in csv.DictReader(open(ARCH / "publication_counts_by_year_v2.csv"))}
for y in YEARS:
    assert int(arch_csv[str(y)]["total"]) == counts["total"][y]


def loglin(series, y0, y1):
    xs = np.array([y for y in YEARS if y0 <= y <= y1], float)
    ys = np.log([series[int(y)] for y in xs])
    fit = stats.linregress(xs, ys)
    t = stats.t.ppf(0.975, len(xs) - 2)
    lo, hi = fit.slope - t * fit.stderr, fit.slope + t * fit.stderr
    return {"years": f"{y0}-{y1}", "annual_growth_pct": round(100 * (math.exp(fit.slope) - 1), 1),
            "annual_growth_95ci_pct": [round(100 * (math.exp(lo) - 1), 1), round(100 * (math.exp(hi) - 1), 1)],
            "doubling_time_years": round(math.log(2) / fit.slope, 1),
            "doubling_time_95ci_years": [round(math.log(2) / hi, 1), round(math.log(2) / lo, 1)],
            "r2": round(fit.rvalue ** 2, 3)}


R["growth"] = {}
for L in ("A_only", "B_only", "total"):
    s = counts[L]
    R["growth"][L] = {
        "2010": s[2010], "2024": s[2024], "2025": s[2025],
        "endpoint_ratio_2025_2010": round(s[2025] / s[2010], 1),
        "mean_2010_2012": round(np.mean([s[y] for y in (2010, 2011, 2012)]), 1),
        "mean_2022_2024": round(np.mean([s[y] for y in (2022, 2023, 2024)]), 1),
        "mean_2023_2025": round(np.mean([s[y] for y in (2023, 2024, 2025)]), 1),
        "fit_2010_2025": loglin(s, 2010, 2025),
        "fit_2010_2024": loglin(s, 2010, 2024),
    }
    g = R["growth"][L]
    g["ratio_3yr_means_2023_25_vs_2010_12"] = round(g["mean_2023_2025"] / g["mean_2010_2012"], 1)
    g["ratio_3yr_means_2022_24_vs_2010_12"] = round(g["mean_2022_2024"] / g["mean_2010_2012"], 1)
R["growth"]["boundary_by_year"] = {y: counts["boundary"][y] for y in YEARS if counts["boundary"][y]}
R["growth"]["boundary_2019_on"] = sum(counts["boundary"][y] for y in YEARS if y >= 2019)
R["growth"]["total_2024_to_2025_pct"] = round(100 * (counts["total"][2025] / counts["total"][2024] - 1), 1)
R["growth"]["B_exceeds_A_years"] = [y for y in YEARS if counts["B_only"][y] > counts["A_only"][y]]

# 2025 indexing check: pre-filter (dedup) records and abstract coverage by year
dd = defaultdict(lambda: [0, 0])
for r in dedup:
    dd[r["year"]][0] += 1
    dd[r["year"]][1] += (not r["has_abstract"])
R["check_2025"] = {
    "dedup_records_by_year": {y: dd[y][0] for y in YEARS},
    "no_abstract_pct_by_year": {y: round(100 * dd[y][1] / dd[y][0], 1) for y in YEARS},
    "dedup_2024_to_2025_pct": round(100 * (dd[2025][0] / dd[2024][0] - 1), 1),
    "retained_pct_by_year": {y: round(100 * counts["total"][y] / dd[y][0], 1) for y in YEARS},
}
R["exclusion"] = {"dedup_total": len(dedup), "no_abstract": sum(not r["has_abstract"] for r in dedup),
                  "no_abstract_pct": round(100 * sum(not r["has_abstract"] for r in dedup) / len(dedup), 1)}
assert R["exclusion"]["no_abstract"] == 1469

# ---------------------------------------------------------------- 2. size-normalised citation rate
# Eligible pair: citing paper in X, cited paper in Y, cited year <= citing year (it could have
# been cited). Citations to later-year papers (online-first artefacts) are left out of the rate, and so
# are self-citations, since a paper paired with itself is not an eligible pair.
def norm_rates(filter_citing, rs=None):
    rs = recs if rs is None else rs  # each record carries "label"; citations count only inside rs
    lb = {r["id"]: r["label"] for r in rs}
    yb = {r["id"]: r["year"] for r in rs}
    years_by = {L: np.array(sorted(r["year"] for r in rs if r["label"] == L)) for L in ("A_only", "B_only")}
    out = {}
    for X in ("A_only", "B_only"):
        for Y in ("A_only", "B_only"):
            pairs = cites = later = 0
            for r in rs:
                if r["label"] != X or not filter_citing(r):
                    continue
                pairs += int(np.searchsorted(years_by[Y], r["year"], side="right")) - (1 if X == Y else 0)
                for ref in r["refs"]:
                    if lb.get(ref) == Y and ref != r["id"]:
                        if yb[ref] <= r["year"]:
                            cites += 1
                        else:
                            later += 1
            out[f"{X[0]}_to_{Y[0]}"] = {"citations_eligible": cites, "citations_to_later_year": later,
                                         "eligible_pairs": pairs,
                                         "per_1000_pairs": round(1000 * cites / pairs, 3)}
    out["ratio_B_to_A_over_A_to_B"] = round(out["B_to_A"]["per_1000_pairs"] / out["A_to_B"]["per_1000_pairs"], 2)
    return out


R["normalised_rate"] = {"articles_only": norm_rates(lambda r: r["type"] != "review"),
                        "combined": norm_rates(lambda r: True)}

# ---------------------------------------------------------------- 3. vocabulary (panel c)
# Frozen term list (fixed in this file before the first count). Word-boundary regex on the
# lower-cased title + abstract; "-" or " " or nothing between word parts.
def rx(*variants):
    return re.compile("|".join(r"\b" + v + r"\b" for v in variants))


SEP = r"[\s\-]?"
VOCAB = [
    # (group, display label, regex, inclusion-rule note)
    ("social", "social interaction", rx(f"social{SEP}interactions?"), ""),
    ("social", "joint action", rx(f"joint{SEP}actions?"), ""),
    ("social", "cooperation", rx("cooperation", "cooperative"), ""),
    ("social", "second-person neuroscience", rx(f"second{SEP}person{SEP}neuroscience"), ""),
    ("social", "mother-infant", rx(f"mother{SEP}infant", f"parent{SEP}infant", f"parent{SEP}child", f"mother{SEP}child"), ""),
    ("modality", "EEG", rx("eeg", "electroencephalograph\\w*"), "B"),
    ("modality", "MEG", rx("meg", "magnetoencephalograph\\w*"), "B"),
    ("modality", "fNIRS", rx("f?nirs", f"(functional{SEP})?near{SEP}infrared{SEP}spectroscopy"), "B"),
    ("modality", "fMRI", rx("fmri", "functional magnetic resonance imaging"), "B"),
    ("modality", "ECoG or iEEG", rx("ecog", "electrocorticograph\\w*", "ieeg", "seeg",
                                    f"stereo{SEP}eeg", "intracranial"), "B"),
    ("cognitive", "attention", rx("attention\\w*"), "A"),
    ("cognitive", "memory", rx("memory", "memories"), "A"),
    ("cognitive", "perception", rx("perception\\w*", "perceptual"), "A"),
    ("cognitive", "prediction", rx("prediction\\w*", "predictive"), "A"),
    ("rhythm tests", "aperiodic or 1/f", rx("aperiodic", "1/f", "fooof", "specparam"), ""),
    ("rhythm tests", "surrogate or shuffled", rx("surrogates?", "shuffl\\w*", f"pseudo{SEP}(pairs?|dyads?)"), ""),
    ("rhythm tests", "lagged coherence", rx(f"lagged{SEP}coherence"), ""),
    ("rhythm tests", "burst", rx("bursts?", "bursting"), ""),
]


def text(r):
    return (r["title"] + " " + r["abstract"]).lower()


vocab_rows = []
words = {L: sum(len((r["title"] + " " + r["abstract"]).split()) for r in recs if r["label"] == L)
         for L in ("A_only", "B_only")}
for grp, name, pat, rule in VOCAB:
    row = {"group": grp, "term": name, "inclusion_rule_touches": rule}
    for L in ("A_only", "B_only"):
        occ = papers = 0
        for r in recs:
            if r["label"] != L:
                continue
            k = len(pat.findall(text(r)))
            occ += k
            papers += k > 0
        row[f"{L}_per10k"] = round(1e4 * occ / words[L], 2)
        row[f"{L}_papers"] = papers
        row[f"{L}_papers_pct"] = round(100 * papers / n_lab[L], 1)
    vocab_rows.append(row)
with open(WORK / "fig1c_vocabulary.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(vocab_rows[0]))
    w.writeheader()
    w.writerows(vocab_rows)
R["vocabulary"] = {"words": words, "rows": vocab_rows}
pac = rx(f"phase{SEP}amplitude{SEP}coupling", "pac")
R["vocabulary"]["PAC_in_B_papers"] = sum(bool(pac.search(text(r))) for r in recs if r["label"] == "B_only")
# B inclusion requires a modality term: report share of B papers naming none (should be 0 under the
# pipeline rule; word-boundary matching may differ slightly from the pipeline's substring rule)
mods = [p for g, _, p, _ in VOCAB if g == "modality"]
R["vocabulary"]["B_papers_with_no_modality_by_regex"] = sum(
    not any(p.search(text(r)) for p in mods) for r in recs if r["label"] == "B_only")

# ---------------------------------------------------------------- 4. coupling labels in Cluster B (panel d)
# Query labels = the Cluster B query terms that name the coupling itself ("hyperscanning" and
# "dual-EEG" name a recording set-up and are left out). Other labels were not query terms, so
# their use is not forced by inclusion. Longest match wins; matched spans are blanked so a
# phrase is counted once.
LABELS = [  # (label, regex, query term?)
    ("interpersonal neural synchrony/synchronisation", f"interpersonal{SEP}neural{SEP}synchron\\w*", "yes"),
    ("inter-brain synchrony", f"inter{SEP}brain{SEP}synchrony", "yes"),
    ("inter-brain synchronisation", f"inter{SEP}brain{SEP}synchroni[sz]ation", "no"),
    ("inter-brain coupling", f"inter{SEP}brain{SEP}coupling", "yes"),
    ("inter-brain network", f"inter{SEP}brain{SEP}networks?", "yes"),
    ("inter-brain connectivity", f"inter{SEP}brain{SEP}(functional{SEP})?connectivity", "no"),
    ("inter-brain coherence", f"inter{SEP}brain{SEP}coherence", "no"),
    ("inter-brain correlation", f"inter{SEP}brain{SEP}correlations?", "no"),
    ("brain-to-brain coupling", f"brain{SEP}to{SEP}brain{SEP}coupling", "yes"),
    ("brain-to-brain synchrony", f"brain{SEP}to{SEP}brain{SEP}synchron\\w*", "no"),
    ("multi-brain network", f"multi{SEP}brain{SEP}networks?", "yes"),
    ("hyper-brain network", f"hyper{SEP}brain\\w*", "partly"),
    ("dual-brain", f"dual{SEP}brain\\w*", "yes"),
    ("inter-subject correlation", f"inter{SEP}subject{SEP}correlations?", "no"),
    ("neural alignment", f"neural{SEP}alignment", "no"),
    ("neural synchrony", "neural synchrony", "no"),
    ("neural synchronisation", f"neural{SEP}synchroni[sz]ation", "yes"),
    ("neural coupling", f"neural{SEP}coupling", "yes"),
]
LABELS.sort(key=lambda t: -len(t[1]))
label_pats = [(n, re.compile(r"\b" + p + r"\b"), q) for n, p, q in LABELS]
per_label = Counter()
per_paper = []
per_year_distinct = defaultdict(set)
for r in recs:
    if r["label"] != "B_only":
        continue
    t = text(r)
    used = set()
    for n, p, _ in label_pats:
        if p.search(t):
            used.add(n)
            t = p.sub(" ", t)
    per_paper.append(len(used))
    per_label.update(used)
    per_year_distinct[r["year"]].update(used)
nB = n_lab["B_only"]
lab_rows = [{"label": n, "query_term": q, "papers": per_label[n], "pct_B": round(100 * per_label[n] / nB, 1)}
            for n, _, q in LABELS]
lab_rows.sort(key=lambda d: -d["papers"])
with open(WORK / "fig1d_labels.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(lab_rows[0]))
    w.writeheader()
    w.writerows(lab_rows)
dist = Counter(per_paper)
R["labels_B"] = {"rows": lab_rows,
                 "labels_in_use": sum(1 for d in lab_rows if d["papers"] > 0),
                 "labels_in_use_not_query": sum(1 for d in lab_rows if d["papers"] > 0 and d["query_term"] == "no"),
                 "papers_by_n_labels": dict(sorted(dist.items())),
                 "pct_two_or_more": round(100 * sum(v for k, v in dist.items() if k >= 2) / nB, 1),
                 "pct_zero": round(100 * dist[0] / nB, 1),
                 "distinct_labels_by_year": {y: len(per_year_distinct[y]) for y in YEARS}}

# ---------------------------------------------------------------- 5. title-only check on the 1,469 excluded records
def norm(s):
    return re.sub(r"[\s\-]+", "", (s or "").lower())


A_SPEC = ["rhythmic cognition", "neural entrainment", "phase-amplitude coupling", "communication through coherence"]
A_BROAD = ["brain rhythms", "cortical oscillations"]
A_COOC = ["perception", "attention", "memory", "prediction", "entrainment", "coupling"]
B_TERMS = ["hyperscanning", "inter-brain coupling", "inter-brain synchrony", "interpersonal neural synchrony",
           "inter-brain network", "multi-brain network", "brain-to-brain coupling", "hyper-brain", "dual-EEG",
           "dual-brain", "neural synchronization", "neural synchronisation", "neural coupling", "interbrain synchrony"]
# panel d fill: "yes" = the label is a query term, "partly" = it contains one, "no" = neither
for _n, _, _q in LABELS:
    _b = _n.split("/")[0]
    assert _q == ("yes" if _b in B_TERMS else "partly" if any(t in _b for t in B_TERMS) else "no"), _n
MOD = ["eeg", "electroencephalography", "meg", "magnetoencephalography", "fnirs", "nirs",
       "functional near-infrared spectroscopy", "near-infrared spectroscopy", "fmri",
       "functional magnetic resonance imaging", "ecog", "electrocorticography", "ieeg", "intracranial eeg",
       "seeg", "stereo-eeg", "stereo eeg"]


def pipeline_label(t):
    tn = norm(t)
    spec = [x for x in A_SPEC if norm(x) in tn]
    broad = any(norm(x) in tn for x in A_BROAD) and any(norm(x) in tn for x in A_COOC)
    mod = any(norm(x) in tn for x in MOD)
    a = bool(spec) or broad
    if a and spec == ["phase-amplitude coupling"] and not broad and not mod:
        a = False
    b = any(norm(x) in tn for x in B_TERMS) and mod  # 02b text match + 02c modality rule
    return "boundary" if a and b else "A_only" if a else "B_only" if b else None


excl = [r for r in dedup if not r["has_abstract"]]
tlab = Counter(pipeline_label(r["title"]) for r in excl)
b_no_mod = sum(1 for r in excl if any(norm(x) in norm(r["title"]) for x in B_TERMS))
R["title_only_check"] = {"excluded": len(excl), "by_type": dict(Counter(r["type"] for r in excl)),
                         "pass_A_only": tlab["A_only"], "pass_B_only": tlab["B_only"],
                         "pass_boundary": tlab["boundary"], "pass_none": tlab[None],
                         "B_term_in_title_ignoring_modality_rule": b_no_mod,
                         "excluded_by_year": {y: sum(1 for r in excl if r["year"] == y) for y in YEARS}}
# sensitivity: add title-qualifying excluded records and recount the articles-only cross-cluster citations
lab2 = dict(lab)
add = {r["id"]: pipeline_label(r["title"]) for r in excl if pipeline_label(r["title"])}
lab2.update(add)
m2 = defaultdict(Counter)
for r in recs + [r for r in excl if r["id"] in add]:
    if r["type"] == "review":
        continue
    for ref in r["refs"]:
        if ref in lab2:
            m2[lab2.get(r["id"])][lab2[ref]] += 1
R["title_only_check"]["sensitivity_articles_only"] = {
    "records_added": len(add), "B_to_A": m2["B_only"]["A_only"], "A_to_B": m2["A_only"]["B_only"],
    "ratio": round(m2["B_only"]["A_only"] / m2["A_only"]["B_only"], 2)}
plus = recs + [dict(r, label=add[r["id"]]) for r in excl if r["id"] in add]
R["title_only_check"]["sensitivity_normalised_articles_only"] = norm_rates(lambda r: r["type"] != "review", plus)

# ---------------------------------------------------------------- 6. Cluster B composition (feeds the precision audit)
GEN = {"neural synchronization", "neural synchronisation", "neural coupling"}
Brec = [r for r in recs if r["label"] == "B_only"]
only_generic = [r for r in Brec if r["b_hits"] and set(r["b_hits"]) <= GEN]
intracranial = re.compile(r"\b(ecog|ieeg|seeg|electrocorticograph\w*|intracranial|stereo[\s\-]?eeg)\b")
R["B_composition"] = {
    "B_papers": len(Brec),
    "only_generic_terms": len(only_generic), "only_generic_pct": round(100 * len(only_generic) / len(Brec), 1),
    "mention_intracranial": sum(bool(intracranial.search(text(r))) for r in Brec),
    "mention_intracranial_among_only_generic": sum(bool(intracranial.search(text(r))) for r in only_generic),
    "hits_frequency": dict(Counter(h for r in Brec for h in r["b_hits"]).most_common()),
}
# The pipeline's modality rule matches substrings after deleting spaces, so words such as
# "recognised" (contains "ecog") or "real-time gaze" (contains "meg") satisfy it. Count B papers
# that name no recording modality as a word, and rerun the citation contrasts without them and
# without the papers matched only through the generic terms.
MODW = re.compile(r"\b(eeg|electroencephalograph\w*|meg|magnetoencephalograph\w*|f?nirs|fmri|ecog|ieeg|seeg|"
                  r"electrocorticograph\w*|intracranial|stereo[\s\-]?eeg)\b|near[\s\-]?infrared|"
                  r"functional magnetic resonance")
no_mod_ids = {r["id"] for r in Brec if not MODW.search(text(r))}
gen_ids = {r["id"] for r in only_generic}
R["B_composition"]["no_modality_word"] = len(no_mod_ids)
R["B_composition"]["no_modality_word_pct"] = round(100 * len(no_mod_ids) / len(Brec), 1)
for key, drop in (("without_no_modality_word", no_mod_ids), ("without_only_generic", gen_ids),
                  ("without_both", no_mod_ids | gen_ids)):
    rs = [r for r in recs if r["id"] not in drop]
    mm = defaultdict(Counter)
    ids = {r["id"]: r["label"] for r in rs}
    for r in rs:
        if r["type"] == "review":
            continue
        for ref in r["refs"]:
            if ref in ids:
                mm[r["label"]][ids[ref]] += 1
    nr = norm_rates(lambda r: r["type"] != "review", rs)
    R["B_composition"][key] = {"B_papers_left": sum(r["label"] == "B_only" for r in rs),
                               "B_to_A": mm["B_only"]["A_only"], "A_to_B": mm["A_only"]["B_only"],
                               "raw_ratio": round(mm["B_only"]["A_only"] / mm["A_only"]["B_only"], 2),
                               "normalised_ratio": nr["ratio_B_to_A_over_A_to_B"],
                               "B_to_A_per_1000": nr["B_to_A"]["per_1000_pairs"],
                               "A_to_B_per_1000": nr["A_to_B"]["per_1000_pairs"]}
rng = random.Random(SEED)
sample = rng.sample(sorted(Brec, key=lambda r: r["id"]), 100)
sheet = WORK / "precision-audit-sheet.csv"
# keep the ratings already entered (rating, rater, note) when the sample is rewritten
kept = ({r["audit_id"]: r for r in csv.DictReader(open(sheet, encoding="utf-8"))}
        if sheet.exists() else {})
with open(sheet, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["audit_id", "openalex_id", "doi", "year", "type", "matched_B_terms", "only_generic_terms", "modality_named_as_word",
                "title", "abstract", "rating_inter_brain_within_brain_other", "rater", "note"])
    for i, r in enumerate(sample, 1):
        w.writerow([f"P{i:03d}", r["id"], r["doi"] or "", r["year"], r["type"], "; ".join(r["b_hits"]),
                    "yes" if set(r["b_hits"]) <= GEN else "no",
                    "no" if r["id"] in no_mod_ids else "yes", r["title"], r["abstract"]]
                  + [kept.get(f"P{i:03d}", {}).get(k, "") for k in
                     ("rating_inter_brain_within_brain_other", "rater", "note")])
R["precision_audit_sample"] = {"seed": SEED, "n": 100,
                               "only_generic_in_sample": sum(set(r["b_hits"]) <= GEN for r in sample),
                               "no_modality_word_in_sample": sum(r["id"] in no_mod_ids for r in sample)}

# ---------------------------------------------------------------- 7. v0.3 values (archived files, read only)
v3 = {row["year"]: row for row in csv.DictReader(open(ARCH / "publication_counts_by_year.csv"))}
c3 = json.load(open(ARCH / "citation_matrix.json"))["matrices"]
f3 = json.load(gzip.open(ARCH / "foundational_citation_ranking.json.gz", "rt"))["provenance"]
f4 = json.load(gzip.open(ARCH / "foundational_citation_ranking_v2.json.gz", "rt"))
R["v03"] = {"total": int(v3["TOTAL"]["total"]), "A_only": int(v3["TOTAL"]["A_only"]),
            "B_only": int(v3["TOTAL"]["B_only"]), "boundary": int(v3["TOTAL"]["boundary"]),
            "A_2010_2025": [int(v3["2010"]["A_only"]), int(v3["2025"]["A_only"])],
            "B_2010_2025": [int(v3["2010"]["B_only"]), int(v3["2025"]["B_only"])],
            "citations": {k: [c3[k]["B_only"]["A_only"], c3[k]["A_only"]["B_only"],
                              round(c3[k]["B_only"]["A_only"] / c3[k]["A_only"]["B_only"], 2)] for k in c3},
            "distinct_out_of_corpus": f3["distinct_out_of_corpus_works"]}
lach = next(d for d in f4["by_total"] if d["cited_openalex_id"] == "https://openalex.org/W2115810652")
topA = [d["cited_openalex_id"] for d in sorted(f4["by_total"], key=lambda d: -d["A_only"])[:10]]
topB = [d["cited_openalex_id"] for d in sorted(f4["by_total"], key=lambda d: -d["B_only"])[:10]]
R["foundational"] = {"distinct_out_of_corpus": f4["provenance"]["distinct_out_of_corpus_works"],
                     "lachaux_1999": {"A": lach["A_only"], "B": lach["B_only"]},
                     "top10_overlap": len(set(topA) & set(topB))}

# ---------------------------------------------------------------- 8. institutions
inst = list(csv.DictReader(open(ARCH / "institutional_analysis_v2.csv", encoding="utf-8")))
for d in inst:
    for k in ("A_only_credit", "B_only_credit", "boundary_credit", "total_credit"):
        d[k] = float(d[k])
a_only = sum(1 for d in inst if d["A_only_credit"] > 0 and d["B_only_credit"] == 0)
b_only = sum(1 for d in inst if d["B_only_credit"] > 0 and d["A_only_credit"] == 0)
both = [d for d in inst if d["A_only_credit"] > 0 and d["B_only_credit"] > 0]
bnd_only = sum(1 for d in inst if d["A_only_credit"] == 0 and d["B_only_credit"] == 0)
plotted = [d for d in both if d["total_credit"] >= 2]
labelled = sorted([d for d in plotted if d["total_credit"] >= 10], key=lambda d: -d["total_credit"])
topAi = sorted(inst, key=lambda d: -d["A_only_credit"])[:15]
topBi = sorted(inst, key=lambda d: -d["B_only_credit"])[:15]
R["institutions"] = {
    "distinct": len(inst), "A_only": a_only, "B_only": b_only, "both": len(both), "boundary_only": bnd_only,
    "pct": {k: round(100 * v / len(inst)) for k, v in (("A_only", a_only), ("B_only", b_only), ("both", len(both)))},
    "plotted_cross_field_total_ge_2": len(plotted), "labelled_total_ge_10": len(labelled),
    "labelled": [{"n": i, "name": d["institution_name"], "country": d["country_code"],
                  "A": round(d["A_only_credit"], 2), "B": round(d["B_only_credit"], 2)}
                 for i, d in enumerate(labelled, 1)],
    "top15_A_countries": dict(Counter(d["country_code"] for d in topAi).most_common()),
    "top15_B_countries": dict(Counter(d["country_code"] for d in topBi).most_common()),
    "A_share_labelled": {d["institution_name"]: round(d["A_only_credit"] / (d["A_only_credit"] + d["B_only_credit"]), 3)
                         for d in labelled},
    "largest_A": topAi[0]["institution_name"], "largest_B": topBi[0]["institution_name"],
    "largest_total": max(inst, key=lambda d: d["total_credit"])["institution_name"],
}
with open(WORK / "suppfig_s1_points.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["name", "country", "A_credit", "B_credit", "total", "label_n"])
    lab_n = {d["institution_id"]: i for i, d in enumerate(labelled, 1)}
    for d in plotted:
        w.writerow([d["institution_name"], d["country_code"], d["A_only_credit"], d["B_only_credit"],
                    d["total_credit"], lab_n.get(d["institution_id"], "")])

json.dump(R, open(WORK / "results.json", "w"), indent=1, ensure_ascii=False, default=str)
print(json.dumps({k: R[k] for k in ("title_only_check", "B_composition", "precision_audit_sample")},
                 indent=1, default=str))
print(R["institutions"]["A_share_labelled"])
print("self-check passed: 2,199 papers; 168:116; 176:133; 8:17; archived matrices and yearly counts reproduced")
