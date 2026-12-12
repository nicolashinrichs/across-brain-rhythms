"""Sensitivity check: every reported bibliometric result without the two generic Cluster B terms.

The Cluster B query includes "neural synchronisation" (both spellings) and "neural coupling",
which also describe coupling within one brain; the precision audit (Supp. Appendix A.1) found that
papers matched only by these terms were mostly within-brain. This script applies the stricter
query to the frozen corpus offline (no records added, no query rerun):
  - Cluster B papers whose only matched query terms are the generic ones leave the corpus;
  - boundary papers whose only matched Cluster B terms are the generic ones become Cluster A papers
    (they satisfy the Cluster A rule by definition);
  - for the title-only check of the excluded records, the generic terms are dropped from the B list.
Every result of 02_revision_analyses.py is then recomputed under both queries. The full-query
values are first checked against results.json, so both columns come from the same code.

Reads:  data/derived/slim_*.json.gz, results.json and precision-audit-sheet.csv, the archived
        pipeline outputs in data/archived, and, if present, the full records in
        data/processed/classified_v2.json.gz (they give each paper's institutions).
        Without the full records the institutional results are read from
        data/derived/sensitivity_institutional_credit.csv, which the script wrote from them.
Writes: data/derived/sensitivity_no_generic.json, data/derived/sensitivity-no-generic-terms.md
        (and data/derived/sensitivity_institutional_credit.csv when the full records are present).
The main analysis and figures are not changed.
"""
import csv, gzip, importlib, json, math, re, sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[1]
WORK = SUB / "data/derived"
ARCH = SUB / "data/archived"
RAW_CLASSIFIED = SUB / "data/processed/classified_v2.json.gz"  # full records with authorships (institutions)
SHEET = WORK / "precision-audit-sheet.csv"
INST_CSV = WORK / "sensitivity_institutional_credit.csv"
OUT_JSON = WORK / "sensitivity_no_generic.json"
OUT_MD = WORK / "sensitivity-no-generic-terms.md"

YEARS = list(range(2010, 2026))
GEN = {"neural synchronization", "neural synchronisation", "neural coupling"}
LACHAUX = "https://openalex.org/W2115810652"
RATIO_DROP_ONLY = None  # set in main from results.json


def load(name):
    with gzip.open(WORK / name, "rt", encoding="utf-8") as f:
        return json.load(f)


def generic_only(r):
    return bool(r["b_hits"]) and set(r["b_hits"]) <= GEN


def strict(recs):
    out = []
    for r in recs:
        if r["label"] == "B_only" and generic_only(r):
            continue
        out.append(dict(r, label="A_only") if r["label"] == "boundary" and generic_only(r) else r)
    return out


def text(r):
    return (r["title"] + " " + r["abstract"]).lower()


# ------------------------------------------------------------ pieces copied from 02_revision_analyses.py
def loglin(series, y0, y1):
    xs = np.array([y for y in YEARS if y0 <= y <= y1], float)
    fit = stats.linregress(xs, np.log([series[int(y)] for y in xs]))
    t = stats.t.ppf(0.975, len(xs) - 2)
    lo, hi = fit.slope - t * fit.stderr, fit.slope + t * fit.stderr
    return {"pct": round(100 * (math.exp(fit.slope) - 1), 1),
            "ci": [round(100 * (math.exp(lo) - 1), 1), round(100 * (math.exp(hi) - 1), 1)],
            "doubling": round(math.log(2) / fit.slope, 1)}


def norm_rates(rs, filter_citing):
    lb = {r["id"]: r["label"] for r in rs}
    yb = {r["id"]: r["year"] for r in rs}
    years_by = {L: np.array(sorted(r["year"] for r in rs if r["label"] == L)) for L in ("A_only", "B_only")}
    out = {}
    for X in ("A_only", "B_only"):
        for Y in ("A_only", "B_only"):
            pairs = cites = 0
            for r in rs:
                if r["label"] != X or not filter_citing(r):
                    continue
                pairs += int(np.searchsorted(years_by[Y], r["year"], side="right")) - (1 if X == Y else 0)
                cites += sum(1 for ref in r["refs"] if lb.get(ref) == Y and yb[ref] <= r["year"] and ref != r["id"])
            out[f"{X[0]}_to_{Y[0]}"] = round(1000 * cites / pairs, 3)
    out["ratio"] = round(out["B_to_A"] / out["A_to_B"], 2)
    return out


def matrix(rs, filter_citing):
    lb = {r["id"]: r["label"] for r in rs}
    m = defaultdict(Counter)
    for r in rs:
        if filter_citing(r):
            for ref in r["refs"]:
                if ref in lb:
                    m[r["label"]][lb[ref]] += 1
    return m


def rx(*variants):
    return re.compile("|".join(r"\b" + v + r"\b" for v in variants))


SEP = r"[\s\-]?"
VOCAB = [
    ("social interaction", rx(f"social{SEP}interactions?")),
    ("joint action", rx(f"joint{SEP}actions?")),
    ("cooperation", rx("cooperation", "cooperative")),
    ("second-person neuroscience", rx(f"second{SEP}person{SEP}neuroscience")),
    ("mother-infant", rx(f"mother{SEP}infant", f"parent{SEP}infant", f"parent{SEP}child", f"mother{SEP}child")),
    ("EEG", rx("eeg", "electroencephalograph\\w*")),
    ("MEG", rx("meg", "magnetoencephalograph\\w*")),
    ("fNIRS", rx("f?nirs", f"(functional{SEP})?near{SEP}infrared{SEP}spectroscopy")),
    ("fMRI", rx("fmri", "functional magnetic resonance imaging")),
    ("ECoG or iEEG", rx("ecog", "electrocorticograph\\w*", "ieeg", "seeg", f"stereo{SEP}eeg", "intracranial")),
    ("attention", rx("attention\\w*")),
    ("memory", rx("memory", "memories")),
    ("perception", rx("perception\\w*", "perceptual")),
    ("prediction", rx("prediction\\w*", "predictive")),
    ("aperiodic or 1/f", rx("aperiodic", "1/f", "fooof", "specparam")),
    ("surrogate or shuffled", rx("surrogates?", "shuffl\\w*", f"pseudo{SEP}(pairs?|dyads?)")),
    ("lagged coherence", rx(f"lagged{SEP}coherence")),
    ("burst", rx("bursts?", "bursting")),
]
LABELS = [  # (label, regex, query term under the full query)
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
LABEL_PATS = [(n, re.compile(r"\b" + p + r"\b"), q) for n, p, q in LABELS]
GENERIC_LABELS = {"neural synchronisation", "neural coupling"}
MODW = re.compile(r"\b(eeg|electroencephalograph\w*|meg|magnetoencephalograph\w*|f?nirs|fmri|ecog|ieeg|seeg|"
                  r"electrocorticograph\w*|intracranial|stereo[\s\-]?eeg)\b|near[\s\-]?infrared|"
                  r"functional magnetic resonance")


def norm(s):
    return re.sub(r"[\s\-]+", "", (s or "").lower())


A_SPEC = ["rhythmic cognition", "neural entrainment", "phase-amplitude coupling", "communication through coherence"]
A_BROAD = ["brain rhythms", "cortical oscillations"]
A_COOC = ["perception", "attention", "memory", "prediction", "entrainment", "coupling"]
B_TERMS = ["hyperscanning", "inter-brain coupling", "inter-brain synchrony", "interpersonal neural synchrony",
           "inter-brain network", "multi-brain network", "brain-to-brain coupling", "hyper-brain", "dual-EEG",
           "dual-brain", "neural synchronization", "neural synchronisation", "neural coupling", "interbrain synchrony"]
MOD = ["eeg", "electroencephalography", "meg", "magnetoencephalography", "fnirs", "nirs",
       "functional near-infrared spectroscopy", "near-infrared spectroscopy", "fmri",
       "functional magnetic resonance imaging", "ecog", "electrocorticography", "ieeg", "intracranial eeg",
       "seeg", "stereo-eeg", "stereo eeg"]


def pipeline_label(t, b_terms):
    tn = norm(t)
    spec = [x for x in A_SPEC if norm(x) in tn]
    broad = any(norm(x) in tn for x in A_BROAD) and any(norm(x) in tn for x in A_COOC)
    mod = any(norm(x) in tn for x in MOD)
    a = bool(spec) or broad
    if a and spec == ["phase-amplitude coupling"] and not broad and not mod:
        a = False
    b = any(norm(x) in tn for x in b_terms) and mod
    return "boundary" if a and b else "A_only" if a else "B_only" if b else None


# ------------------------------------------------------------ all results for one corpus
def analyse(rs, excl, b_terms, generic_is_query):
    M = {}
    n = Counter(r["label"] for r in rs)
    M["corpus"] = {"total": len(rs), "A_only": n["A_only"], "B_only": n["B_only"], "boundary": n["boundary"]}
    counts = {L: Counter(r["year"] for r in rs if r["label"] == L) for L in ("A_only", "B_only", "boundary")}
    counts["total"] = Counter(r["year"] for r in rs)
    M["growth"] = {}
    for L in ("A_only", "B_only", "total"):
        s = counts[L]
        M["growth"][L] = {"2010": s[2010], "2024": s[2024], "2025": s[2025],
                          "mean_2010_2012": round(np.mean([s[y] for y in (2010, 2011, 2012)]), 1),
                          "mean_2022_2024": round(np.mean([s[y] for y in (2022, 2023, 2024)]), 1),
                          "fit_2010_2024": loglin(s, 2010, 2024), "fit_2010_2025": loglin(s, 2010, 2025)}
    M["growth"]["B_exceeds_A_years"] = [y for y in YEARS if counts["B_only"][y] > counts["A_only"][y]]
    M["growth"]["boundary_2019_on"] = sum(counts["boundary"][y] for y in YEARS if y >= 2019)
    M["growth"]["boundary_2025"] = counts["boundary"][2025]
    M["growth"]["total_2024_to_2025_pct"] = round(100 * (counts["total"][2025] / counts["total"][2024] - 1), 1)
    art, rev, allp = (lambda r: r["type"] != "review"), (lambda r: r["type"] == "review"), (lambda r: True)
    M["citations"] = {}
    for k, f in (("articles", art), ("all", allp), ("reviews", rev)):
        m = matrix(rs, f)
        M["citations"][k] = {"B_to_A": m["B_only"]["A_only"], "A_to_B": m["A_only"]["B_only"],
                             "ratio": round(m["B_only"]["A_only"] / m["A_only"]["B_only"], 2),
                             "A_to_A": m["A_only"]["A_only"], "B_to_B": m["B_only"]["B_only"]}
    M["rates"] = {"articles": norm_rates(rs, art), "all": norm_rates(rs, allp)}
    no_mod = {r["id"] for r in rs if r["label"] == "B_only" and not MODW.search(text(r))}
    rs2 = [r for r in rs if r["id"] not in no_mod]
    m2 = matrix(rs2, art)
    M["sens_no_modality_word"] = {"dropped": len(no_mod), "B_to_A": m2["B_only"]["A_only"],
                                  "A_to_B": m2["A_only"]["B_only"], "rate_ratio": norm_rates(rs2, art)["ratio"]}
    add = {r["id"]: pipeline_label(r["title"], b_terms) for r in excl}
    add = {k: v for k, v in add.items() if v}
    plus = rs + [dict(r, label=add[r["id"]], abstract="") for r in excl if r["id"] in add]
    m3 = matrix(plus, art)
    M["sens_title_only"] = {"added": len(add), "by_label": dict(Counter(add.values())),
                            "B_to_A": m3["B_only"]["A_only"], "A_to_B": m3["A_only"]["B_only"],
                            "rate_ratio": norm_rates(plus, art)["ratio"]}
    # vocabulary
    words = {L: sum(len((r["title"] + " " + r["abstract"]).split()) for r in rs if r["label"] == L)
             for L in ("A_only", "B_only")}
    M["vocabulary"] = {"words": words}
    for name, pat in VOCAB:
        row = {}
        for L in ("A_only", "B_only"):
            ks = [len(pat.findall(text(r))) for r in rs if r["label"] == L]
            row[L[0]] = {"per10k": round(1e4 * sum(ks) / words[L], 2), "papers": sum(k > 0 for k in ks),
                         "pct": round(100 * sum(k > 0 for k in ks) / n[L], 1)}
        M["vocabulary"][name] = row
    # coupling labels in Cluster B
    per_label, per_paper, per_year = Counter(), [], defaultdict(set)
    for r in rs:
        if r["label"] != "B_only":
            continue
        t, used = text(r), set()
        for nm, p, _ in LABEL_PATS:
            if p.search(t):
                used.add(nm)
                t = p.sub(" ", t)
        per_paper.append(len(used))
        per_label.update(used)
        per_year[r["year"]].update(used)

    def is_query(nm, q):
        return q != "no" and (generic_is_query or nm not in GENERIC_LABELS)

    dist = Counter(per_paper)
    M["labels"] = {"in_use": sum(1 for nm, _, _ in LABELS if per_label[nm]),
                   "in_use_not_query": sum(1 for nm, _, q in LABELS if per_label[nm] and not is_query(nm, q)),
                   "papers": {nm: per_label[nm] for nm, _, _ in LABELS},
                   "two_or_more": sum(v for k, v in dist.items() if k >= 2),
                   "pct_two_or_more": round(100 * sum(v for k, v in dist.items() if k >= 2) / n["B_only"], 1),
                   "zero": dist[0], "one": dist[1],
                   "distinct_by_year": {y: len(per_year[y]) for y in YEARS}}
    # foundational citation (works cited by corpus papers, outside the corpus; counted by citing papers)
    ids = {r["id"] for r in rs}
    fc = defaultdict(Counter)
    for r in rs:
        for ref in set(r["refs"]):
            if ref not in ids:
                fc[ref][r["label"]] += 1
    topA = sorted(fc, key=lambda k: (-fc[k]["A_only"], k))[:10]
    topB = sorted(fc, key=lambda k: (-fc[k]["B_only"], k))[:10]
    M["foundational"] = {"distinct_out_of_corpus": len(fc), "top10_overlap": len(set(topA) & set(topB)),
                         "top10_A": [(k, fc[k]["A_only"]) for k in topA],
                         "top10_B": [(k, fc[k]["B_only"]) for k in topB],
                         "tenth_A": fc[topA[-1]]["A_only"], "tenth_B": fc[topB[-1]]["B_only"],
                         "lachaux_1999": {"A": fc[LACHAUX]["A_only"], "B": fc[LACHAUX]["B_only"]}}
    return M


def institutions(rs, inst_of):
    credit = defaultdict(lambda: Counter())
    none = Counter()
    for r in rs:
        s = inst_of.get(r["id"], set())
        if not s:
            none[r["label"]] += 1
        for i in s:
            credit[i][r["label"]] += 1 / len(s)
    return credit, none


def inst_summary(credit, names):
    A = lambda i: round(credit[i]["A_only"], 4)  # 4 decimals, as in the archived table
    B = lambda i: round(credit[i]["B_only"], 4)
    tot = lambda i: round(sum(credit[i].values()), 4)  # as in the archived table (4 decimals)
    both = [i for i in credit if A(i) > 0 and B(i) > 0]
    plotted = [i for i in both if tot(i) >= 2]
    labelled = sorted([i for i in plotted if tot(i) >= 10], key=lambda i: -tot(i))
    bal = sorted(labelled, key=lambda i: abs(A(i) / (A(i) + B(i)) - 0.5))[:2]
    f = lambda i: {"name": names[i][0], "A": round(A(i), 2), "B": round(B(i), 2)}
    return {"distinct": len(credit), "A_only": sum(1 for i in credit if A(i) > 0 and B(i) == 0),
            "B_only": sum(1 for i in credit if B(i) > 0 and A(i) == 0), "both": len(both),
            "boundary_only": sum(1 for i in credit if A(i) == 0 and B(i) == 0),
            "plotted": len(plotted), "labelled": [f(i) for i in labelled],
            "largest_A": f(max(credit, key=A)), "largest_B": f(max(credit, key=B)),
            "largest_total": f(max(credit, key=tot)), "most_balanced_labelled": [f(i) for i in bal],
            "top15_A_countries": dict(Counter(names[i][1] for i in sorted(credit, key=lambda i: -A(i))[:15]).most_common()),
            "top15_B_countries": dict(Counter(names[i][1] for i in sorted(credit, key=lambda i: -B(i))[:15]).most_common())}


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(100 * p), round(100 * (c - h)), round(100 * (c + h))]


def main():
    recs, dedup = load("slim_classified_v2.json.gz"), load("slim_dedup_v2.json.gz")
    excl = [r for r in dedup if not r["has_abstract"]]
    R = json.load(open(WORK / "results.json"))
    global RATIO_DROP_ONLY
    RATIO_DROP_ONLY = R["B_composition"]["without_only_generic"]["normalised_ratio"]
    S = strict(recs)
    b_strict = [t for t in B_TERMS if t not in GEN]
    full, red = analyse(recs, excl, B_TERMS, True), analyse(S, excl, b_strict, False)

    # the full-query column must reproduce the reported results
    assert full["corpus"]["total"] == 2199 and full["citations"]["articles"]["B_to_A"] == 168
    assert full["rates"]["articles"]["ratio"] == R["normalised_rate"]["articles_only"]["ratio_B_to_A_over_A_to_B"]
    assert full["rates"]["articles"]["A_to_A"] == R["normalised_rate"]["articles_only"]["A_to_A"]["per_1000_pairs"]
    assert full["rates"]["all"]["ratio"] == R["normalised_rate"]["combined"]["ratio_B_to_A_over_A_to_B"]
    for L in ("A_only", "B_only", "total"):
        assert full["growth"][L]["fit_2010_2024"]["pct"] == R["growth"][L]["fit_2010_2024"]["annual_growth_pct"]
    for row in R["vocabulary"]["rows"]:
        assert full["vocabulary"][row["term"]]["B"]["per10k"] == row["B_only_per10k"], row["term"]
    assert full["labels"]["in_use"] == R["labels_B"]["labels_in_use"]
    assert full["labels"]["in_use_not_query"] == R["labels_B"]["labels_in_use_not_query"]
    assert full["sens_title_only"]["rate_ratio"] == R["title_only_check"]["sensitivity_normalised_articles_only"]["ratio_B_to_A_over_A_to_B"]
    assert full["sens_no_modality_word"]["rate_ratio"] == R["B_composition"]["without_no_modality_word"]["normalised_ratio"]
    assert red["corpus"]["B_only"] == R["B_composition"]["without_only_generic"]["B_papers_left"]
    f4 = json.load(gzip.open(ARCH / "foundational_citation_ranking_v2.json.gz", "rt"))
    assert full["foundational"]["distinct_out_of_corpus"] == f4["provenance"]["distinct_out_of_corpus_works"]
    for L, key in (("A_only", "top10_A"), ("B_only", "top10_B")):
        arch_top = sorted(f4["by_total"], key=lambda d: -d[L])
        tenth = arch_top[9][L]
        assert {k for k, _ in full["foundational"][key]} <= {d["cited_openalex_id"] for d in arch_top if d[L] >= tenth}
    assert full["foundational"]["lachaux_1999"] == R["foundational"]["lachaux_1999"]
    titles = f4["resolved_titles"]

    # institutions: from the full records if present, else from the credit table this script wrote
    arch_inst = {d["institution_id"]: d for d in csv.DictReader(open(ARCH / "institutional_analysis_v2.csv", encoding="utf-8"))}
    names = {i: (d["institution_name"], d["country_code"]) for i, d in arch_inst.items()}
    if RAW_CLASSIFIED.exists():
        sys.path.insert(0, str(HERE))
        stream = importlib.import_module("01_slim").stream_records
        inst_of = {}
        for r in stream(RAW_CLASSIFIED):
            inst_of[r["openalex_id"]] = {i["id"] for a in (r.get("_full") or {}).get("authorships") or []
                                         for i in a.get("institutions") or [] if i.get("id")}
        cf, none_f = institutions(recs, inst_of)
        cs, none_s = institutions(S, inst_of)
        for i, d in arch_inst.items():  # reproduce the archived credit table
            assert abs(cf[i]["A_only"] - float(d["A_only_credit"])) < 1e-3, i
            assert abs(cf[i]["B_only"] - float(d["B_only_credit"])) < 1e-3, i
        assert len(cf) == len(arch_inst)
        with open(INST_CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["institution_id", "query", "A_only_credit", "B_only_credit", "boundary_credit"])
            for q, c in (("full", cf), ("strict", cs)):
                for i in sorted(c):
                    w.writerow([i, q] + [round(c[i][L], 8) for L in ("A_only", "B_only", "boundary")])
        full["papers_without_institutions"], red["papers_without_institutions"] = dict(none_f), dict(none_s)
    else:
        cf, cs = defaultdict(Counter), defaultdict(Counter)
        for d in csv.DictReader(open(INST_CSV, encoding="utf-8")):
            c = cf if d["query"] == "full" else cs
            for L in ("A_only", "B_only", "boundary"):
                c[d["institution_id"]][L] = float(d[f"{L}_credit"])
    full["institutions"], red["institutions"] = inst_summary(cf, names), inst_summary(cs, names)
    assert full["institutions"]["plotted"] == R["institutions"]["plotted_cross_field_total_ge_2"]

    # precision of each query, from the rated audit sample
    sheet = list(csv.DictReader(open(SHEET, encoding="utf-8")))
    rated = [r for r in sheet if r["rating_inter_brain_within_brain_other"]]
    prec = {}
    if len(rated) == len(sheet):
        for q, rows in (("full", rated), ("strict", [r for r in rated if r["only_generic_terms"] == "no"])):
            k = sum(r["rating_inter_brain_within_brain_other"] == "inter-brain" for r in rows)
            prec[q] = {"n": len(rows), "inter_brain": k, "pct_ci": wilson(k, len(rows)),
                       "within_brain": sum(r["rating_inter_brain_within_brain_other"] == "within-brain" for r in rows)}
        gen = [r for r in rated if r["only_generic_terms"] == "yes"]
        prec["generic_only"] = {"n": len(gen), "within_brain": sum(r["rating_inter_brain_within_brain_other"] == "within-brain" for r in gen),
                                "inter_brain": sum(r["rating_inter_brain_within_brain_other"] == "inter-brain" for r in gen)}

    # ---------------------------------------------------------- which conclusions hold
    def conclusions(M):
        g, rt, v, lb, fd, ins = M["growth"], M["rates"]["articles"], M["vocabulary"], M["labels"], M["foundational"], M["institutions"]
        social = ("social interaction", "joint action", "cooperation", "second-person neuroscience", "mother-infant")
        return {
            "Both clusters grow (2010-2024 fit, lower 95% limit above 0)":
                all(g[L]["fit_2010_2024"]["ci"][0] > 0 for L in ("A_only", "B_only")),
            "Cluster B grows faster than Cluster A (point estimates)":
                g["B_only"]["fit_2010_2024"]["pct"] > g["A_only"]["fit_2010_2024"]["pct"],
            "Cluster B outnumbers Cluster A in every year from 2023": all(y in g["B_exceeds_A_years"] for y in (2023, 2024, 2025)),
            "Boundary set is small and mostly from 2019 on": M["corpus"]["boundary"] < 50 and g["boundary_2019_on"] / M["corpus"]["boundary"] > 0.75,
            "Raw counts: B cites A more often than A cites B (articles)": M["citations"]["articles"]["ratio"] > 1,
            "Cross-field rates are about a tenth or less of the within-field rates (articles)":
                max(rt["B_to_A"], rt["A_to_B"]) <= 0.11 * min(rt["A_to_A"], rt["B_to_B"]),
            "Per eligible pair the two cross-field rates are about equal (ratio 0.8-1.25, articles)": 0.8 <= rt["ratio"] <= 1.25,
            "Social terms appear almost only in Cluster B (each B rate at least 10 times the A rate)":
                all(v[t]["B"]["per10k"] >= 10 * v[t]["A"]["per10k"] for t in social),
            "EEG used about equally (rates within 25%)": 0.8 <= v["EEG"]["B"]["per10k"] / v["EEG"]["A"]["per10k"] <= 1.25,
            "fNIRS almost only in B; intracranial mostly in A":
                v["fNIRS"]["B"]["per10k"] >= 10 * v["fNIRS"]["A"]["per10k"] and v["ECoG or iEEG"]["A"]["per10k"] >= 5 * v["ECoG or iEEG"]["B"]["per10k"],
            "Cognitive terms more frequent in Cluster A": all(v[t]["A"]["per10k"] > v[t]["B"]["per10k"] for t in ("attention", "memory", "perception", "prediction")),
            "Aperiodic, surrogate and lagged-coherence tests each named in under 2% of papers in each cluster":
                all(v[t][L]["papers"] < 0.02 * M["corpus"][L + "_only"]  # unrounded share
                    for t in ("aperiodic or 1/f", "surrogate or shuffled", "lagged coherence") for L in "AB"),
            "At least 18 coupling labels in use in Cluster B, at least eight outside the query":
                lb["in_use"] >= 18 and lb["in_use_not_query"] >= 8,
            "The two top-ten lists of foundational works share no entry": fd["top10_overlap"] == 0,
            "Lachaux et al. (1999) cited by papers in both clusters": min(fd["lachaux_1999"].values()) > 0,
            "Some institutions contribute to both literatures (Supp. Fig. S1)": ins["both"] > 0,
        }

    cf_full, cf_red = conclusions(full), conclusions(red)
    out = {"definition": "strict query = full v0.4 query without 'neural synchronisation', 'neural synchronization' "
                         "and 'neural coupling'", "full": full, "strict": red, "precision": prec,
           "conclusions": {k: {"full": cf_full[k], "strict": cf_red[k]} for k in cf_full}}
    json.dump(out, open(OUT_JSON, "w"), indent=1, ensure_ascii=False, default=str)
    write_md(full, red, prec, cf_full, cf_red, titles)
    print(json.dumps(out["conclusions"], indent=1))


def write_md(F, S, prec, cf, cs, titles):
    def g(M, L):
        x = M["growth"][L]["fit_2010_2024"]
        return f'{x["pct"]}% ({x["ci"][0]}-{x["ci"][1]}); doubling {x["doubling"]} y'

    def c(M, k):
        x = M["citations"][k]
        return f'{x["B_to_A"]}:{x["A_to_B"]} ({x["ratio"]}:1)'

    def r(M, k):
        x = M["rates"][k]
        return f'{x["B_to_A"]} / {x["A_to_B"]} (ratio {x["ratio"]})'

    def vv(M, t):
        x = M["vocabulary"][t]
        return f'A {x["A"]["per10k"]} ({x["A"]["papers"]}, {x["A"]["pct"]}%); B {x["B"]["per10k"]} ({x["B"]["papers"]}, {x["B"]["pct"]}%)'

    def yrs(x):
        return f'{x["2010"]}, {x["2024"]}, {x["2025"]}'

    def top(M, key):
        out = []
        for k, n in M["foundational"][key]:
            t = titles.get(k)
            out.append(f'{t["first_author"].split()[-1]} {t["year"]} ({n})' if t else f'{k.rsplit("/", 1)[-1]} ({n})')
        return "; ".join(out)

    fi, si = F["institutions"], S["institutions"]
    rows = [
        ("Corpus: total; A only; B only; boundary",
         "{total}; {A_only}; {B_only}; {boundary}".format(**F["corpus"]), "{total}; {A_only}; {B_only}; {boundary}".format(**S["corpus"])),
        ("Cluster A: 2010, 2024, 2025", yrs(F["growth"]["A_only"]), yrs(S["growth"]["A_only"])),
        ("Cluster B: 2010, 2024, 2025", yrs(F["growth"]["B_only"]), yrs(S["growth"]["B_only"])),
        ("Growth per year, fit 2010-2024, Cluster A (95% CI)", g(F, "A_only"), g(S, "A_only")),
        ("Growth per year, fit 2010-2024, Cluster B (95% CI)", g(F, "B_only"), g(S, "B_only")),
        ("Growth per year, fit 2010-2024, whole corpus (95% CI)", g(F, "total"), g(S, "total")),
        ("Growth per year, fit 2010-2025, A / B / total",
         " / ".join(f'{F["growth"][L]["fit_2010_2025"]["pct"]}%' for L in ("A_only", "B_only", "total")),
         " / ".join(f'{S["growth"][L]["fit_2010_2025"]["pct"]}%' for L in ("A_only", "B_only", "total"))),
        ("Mean papers per year 2010-2012 vs 2022-2024, A / B",
         f'{F["growth"]["A_only"]["mean_2010_2012"]} vs {F["growth"]["A_only"]["mean_2022_2024"]} / {F["growth"]["B_only"]["mean_2010_2012"]} vs {F["growth"]["B_only"]["mean_2022_2024"]}',
         f'{S["growth"]["A_only"]["mean_2010_2012"]} vs {S["growth"]["A_only"]["mean_2022_2024"]} / {S["growth"]["B_only"]["mean_2010_2012"]} vs {S["growth"]["B_only"]["mean_2022_2024"]}'),
        ("Years in which B outnumbers A", ", ".join(map(str, F["growth"]["B_exceeds_A_years"])), ", ".join(map(str, S["growth"]["B_exceeds_A_years"]))),
        ("Corpus 2024 to 2025", f'{F["growth"]["total_2024_to_2025_pct"]}%', f'{S["growth"]["total_2024_to_2025_pct"]}%'),
        ("Boundary papers from 2019 on; in 2025",
         f'{F["growth"]["boundary_2019_on"]} of {F["corpus"]["boundary"]}; {F["growth"]["boundary_2025"]}',
         f'{S["growth"]["boundary_2019_on"]} of {S["corpus"]["boundary"]}; {S["growth"]["boundary_2025"]}'),
        ("Raw B to A : A to B, citing articles", c(F, "articles"), c(S, "articles")),
        ("Raw B to A : A to B, all citing papers", c(F, "all"), c(S, "all")),
        ("Raw B to A : A to B, citing reviews", c(F, "reviews"), c(S, "reviews")),
        ("Within A / within B, citing articles", f'{F["citations"]["articles"]["A_to_A"]} / {F["citations"]["articles"]["B_to_B"]}',
         f'{S["citations"]["articles"]["A_to_A"]} / {S["citations"]["articles"]["B_to_B"]}'),
        ("Rate per 1,000 eligible pairs, B to A / A to B, articles", r(F, "articles"), r(S, "articles")),
        ("Rate per 1,000 eligible pairs, B to A / A to B, all papers", r(F, "all"), r(S, "all")),
        ("Rate per 1,000 eligible pairs, within A / within B, articles",
         f'{F["rates"]["articles"]["A_to_A"]} / {F["rates"]["articles"]["B_to_B"]}', f'{S["rates"]["articles"]["A_to_A"]} / {S["rates"]["articles"]["B_to_B"]}'),
        ("Sensitivity: without B papers naming no modality as a word (articles; raw, rate ratio)",
         "{dropped} dropped; {B_to_A}:{A_to_B}; {rate_ratio}".format(**F["sens_no_modality_word"]),
         "{dropped} dropped; {B_to_A}:{A_to_B}; {rate_ratio}".format(**S["sens_no_modality_word"])),
        ("Sensitivity: title-qualifying excluded records added (articles; raw, rate ratio)",
         "{added} added; {B_to_A}:{A_to_B}; {rate_ratio}".format(**F["sens_title_only"]),
         "{added} added; {B_to_A}:{A_to_B}; {rate_ratio}".format(**S["sens_title_only"])),
        ("Words in titles and abstracts, A / B", f'{F["vocabulary"]["words"]["A_only"]} / {F["vocabulary"]["words"]["B_only"]}',
         f'{S["vocabulary"]["words"]["A_only"]} / {S["vocabulary"]["words"]["B_only"]}'),
    ]
    rows += [(f"Term: {t} (per 10,000 words; papers)", vv(F, t), vv(S, t)) for t, _ in VOCAB]
    rows += [
        ("Coupling labels in use in B; of them outside the query", f'{F["labels"]["in_use"]}; {F["labels"]["in_use_not_query"]}',
         f'{S["labels"]["in_use"]}; {S["labels"]["in_use_not_query"]} (the two generic labels now count as outside the query)'),
        ("B papers with 0 / 1 / 2 or more labels",
         f'{F["labels"]["zero"]} / {F["labels"]["one"]} / {F["labels"]["two_or_more"]} ({F["labels"]["pct_two_or_more"]}%)',
         f'{S["labels"]["zero"]} / {S["labels"]["one"]} / {S["labels"]["two_or_more"]} ({S["labels"]["pct_two_or_more"]}%)'),
        ("Distinct labels in use: 2010, 2016, 2017, 2021, 2024, 2025",
         ", ".join(str(F["labels"]["distinct_by_year"][y]) for y in (2010, 2016, 2017, 2021, 2024, 2025)),
         ", ".join(str(S["labels"]["distinct_by_year"][y]) for y in (2010, 2016, 2017, 2021, 2024, 2025))),
        ("Most used labels in B (papers): neural synchronisation; inter-brain synchrony; neural coupling",
         "; ".join(str(F["labels"]["papers"][k]) for k in ("neural synchronisation", "inter-brain synchrony", "neural coupling")),
         "; ".join(str(S["labels"]["papers"][k]) for k in ("neural synchronisation", "inter-brain synchrony", "neural coupling"))),
        ("Distinct cited works outside the corpus", str(F["foundational"]["distinct_out_of_corpus"]), str(S["foundational"]["distinct_out_of_corpus"])),
        ("Shared entries between the two top-ten lists", str(F["foundational"]["top10_overlap"]), str(S["foundational"]["top10_overlap"])),
        ("Top ten cited by Cluster A (citing papers)", top(F, "top10_A"), top(S, "top10_A")),
        ("Top ten cited by Cluster B (citing papers)", top(F, "top10_B"), top(S, "top10_B")),
        ("Lachaux et al. 1999, citing A / B papers", "{A} / {B}".format(**F["foundational"]["lachaux_1999"]), "{A} / {B}".format(**S["foundational"]["lachaux_1999"])),
        ("Institutions: distinct; only A; only B; both; boundary only",
         "{distinct}; {A_only}; {B_only}; {both}; {boundary_only}".format(**fi), "{distinct}; {A_only}; {B_only}; {both}; {boundary_only}".format(**si)),
        ("Supp. Fig. S1: plotted (both clusters, credit >= 2); numbered (credit >= 10)",
         f'{fi["plotted"]}; {len(fi["labelled"])}', f'{si["plotted"]}; {len(si["labelled"])}'),
        ("Largest contributor to A", "{name} (A {A}, B {B})".format(**fi["largest_A"]), "{name} (A {A}, B {B})".format(**si["largest_A"])),
        ("Largest contributor to B", "{name} (A {A}, B {B})".format(**fi["largest_B"]), "{name} (A {A}, B {B})".format(**si["largest_B"])),
        ("Most balanced of the numbered institutions",
         "; ".join("{name} (A {A}, B {B})".format(**d) for d in fi["most_balanced_labelled"]),
         "; ".join("{name} (A {A}, B {B})".format(**d) for d in si["most_balanced_labelled"])),
        ("Top 15 contributors to A by country", ", ".join(f"{k} {v}" for k, v in fi["top15_A_countries"].items()),
         ", ".join(f"{k} {v}" for k, v in si["top15_A_countries"].items())),
        ("Top 15 contributors to B by country", ", ".join(f"{k} {v}" for k, v in fi["top15_B_countries"].items()),
         ", ".join(f"{k} {v}" for k, v in si["top15_B_countries"].items())),
    ]
    if "papers_without_institutions" in F:
        rows.append(("Papers without institution records (A, B)",
                     ", ".join(f'{F["papers_without_institutions"].get(L, 0)}' for L in ("A_only", "B_only")),
                     ", ".join(f'{S["papers_without_institutions"].get(L, 0)}' for L in ("A_only", "B_only"))))
    if prec:
        rows.append(("Precision from the audit sample (inter-brain share, Wilson 95% CI)",
                     "{inter_brain} of {n}: {p}% ({lo}-{hi}%)".format(p=prec["full"]["pct_ci"][0], lo=prec["full"]["pct_ci"][1], hi=prec["full"]["pct_ci"][2], **prec["full"]),
                     "{inter_brain} of {n}: {p}% ({lo}-{hi}%)".format(p=prec["strict"]["pct_ci"][0], lo=prec["strict"]["pct_ci"][1], hi=prec["strict"]["pct_ci"][2], **prec["strict"])))
    L = ["# Bibliometric sensitivity check without the two generic Cluster B terms", "",
         f"Written by code/revision/04_sensitivity_no_generic_terms.py (offline, frozen 2,199-record corpus, "
         "no records added, no query rerun). Full query = the v0.4 Cluster B query as reported. Without generic terms = "
         'the same query without "neural synchronisation", "neural synchronization" and "neural coupling": '
         f'{F["corpus"]["B_only"] - S["corpus"]["B_only"]} Cluster B papers matched only by these terms leave the corpus, and '
         f'{F["corpus"]["boundary"] - S["corpus"]["boundary"]} boundary papers matched on the B side only by them become Cluster A papers. '
         "The full-query column reproduces results.json (asserted in the script). The main analysis and figures are unchanged.", ""]
    if prec:
        gq = prec["generic_only"]
        L += [f'Precision audit (ratings by N.H.; Supplementary Appendix A.1): of the {gq["n"]} sampled papers matched only by the generic terms, '
              f'{gq["within_brain"]} were within-brain and {gq["inter_brain"]} inter-brain.', ""]
    L += ["## Which conclusions hold", "", "| Conclusion | Full query | Without generic terms |", "|---|---|---|"]
    yn = lambda b: "holds" if b else "does not hold"
    L += [f"| {k} | {yn(cf[k])} | {yn(cs[k])} |" for k in cf]
    L += ["", "## Every result under both queries", "", "| Result | Full query | Without generic terms |", "|---|---|---|"]
    L += [f"| {a} | {b} | {c_} |" for a, b, c_ in rows]
    L += ["", "Numbered institutions (Supp. Fig. S1), without generic terms: " +
          "; ".join("{name} (A {A}, B {B})".format(**d) for d in si["labelled"]) + "."]
    ra, rb = F["rates"]["articles"], S["rates"]["articles"]
    L += ["", "## Notes", "",
          f'- The per-pair cross-field rate ratio (articles) moves from {ra["ratio"]} to {rb["ratio"]}, the upper limit of the "about equal" band; '
          f'the raw imbalance grows from {F["citations"]["articles"]["ratio"]}:1 to {S["citations"]["articles"]["ratio"]}:1. Both cross-field rates fall '
          f'({ra["B_to_A"]} to {rb["B_to_A"]} and {ra["A_to_B"]} to {rb["A_to_B"]} per 1,000 pairs) while the within-B rate rises '
          f'({ra["B_to_B"]} to {rb["B_to_B"]}), so the two fields cite each other even more rarely relative to themselves.',
          f'- The sensitivity row of Supp. Table S1 that removes the 305 papers (rate ratio {RATIO_DROP_ONLY}) keeps the 18 boundary '
          "papers as boundary papers; under the stricter query those 18 satisfy only the Cluster A rule and count as Cluster A, which gives the values here.",
          "- Under the stricter query Cluster B is smaller than Cluster A in every year, so the statement that Cluster B outnumbers Cluster A "
          "from 2023 is specific to the full query. Growth: Cluster B grows faster under both queries.",
          "- Surrogate, shuffled or pseudo-pair tests: "
          f'{S["vocabulary"]["surrogate or shuffled"]["B"]["papers"]} of {S["corpus"]["B_only"]} Cluster B papers under the stricter query, just under 2%.',
          "- Years in the two top-ten rows are OpenAlex publication years. Supplementary Table S1 gives the year of the journal volume: "
          "Cui et al., 2012; Babiloni & Astolfi, 2014; Oostenveld et al., 2011; Schroeder & Lakatos, 2009."]
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
