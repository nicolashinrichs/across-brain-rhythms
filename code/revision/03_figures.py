"""Fig. 1 (four panels) and Supp. Fig. S1 from data/derived/*.csv and results.json.

Arial; text 5.5-6.5 pt, panel letters 8 pt bold.
Writes figures/fig1.pdf/.png and figures/suppfig-s1.pdf/.png.
"""
import csv, json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullFormatter, NullLocator

SUB = Path(__file__).resolve().parents[2]
WORK, FIG = SUB / "data/derived", SUB / "figures"
FIG.mkdir(exist_ok=True)
A_COL, B_COL, T_COL, GREY = "#3C5488", "#E64B35", "#00A087", "#8C8C8C"
MM = 1 / 25.4
plt.rcParams.update({
    "font.family": "Arial", "font.size": 6.5, "axes.labelsize": 6.5, "xtick.labelsize": 6,
    "ytick.labelsize": 6, "legend.fontsize": 6, "axes.linewidth": 0.5, "xtick.major.width": 0.5,
    "ytick.major.width": 0.5, "xtick.minor.width": 0.4, "ytick.minor.width": 0.4,
    "xtick.major.size": 2.5, "ytick.major.size": 2.5, "xtick.minor.size": 1.5, "ytick.minor.size": 1.5,
    "lines.linewidth": 1.0, "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42, "ps.fonttype": 42, "legend.frameon": False, "savefig.dpi": 600,
})
R = json.load(open(WORK / "results.json"))


def letter(ax, s, x=-0.16, y=1.04):
    ax.text(x, y, s, transform=ax.transAxes, fontsize=8, fontweight="bold", va="bottom", ha="left")


def rows(name):
    return list(csv.DictReader(open(WORK / name, encoding="utf-8")))


fig = plt.figure(figsize=(183 * MM, 128 * MM))
gs = fig.add_gridspec(1, 2, left=0.065, right=0.985, top=0.95, bottom=0.6, wspace=0.28)
gs2 = fig.add_gridspec(1, 2, left=0.165, right=0.985, top=0.47, bottom=0.075, wspace=0.62)

# a: growth, log y
ax = fig.add_subplot(gs[0, 0])
c = rows("fig1a_counts.csv")
yrs = [int(r["year"]) for r in c]
for key, col, name in (("A_only", A_COL, "Rhythmic cognition (A)"), ("B_only", B_COL, "Hyperscanning (B)")):
    ax.plot(yrs, [int(r[key]) for r in c], color=col, marker="o", ms=2, label=name)
bnd = [(int(r["year"]), int(r["boundary"])) for r in c if int(r["boundary"]) > 0]
ax.plot([b[0] for b in bnd], [b[1] for b in bnd], ls="none", marker="o", ms=2.2, mfc="white", mec=T_COL,
        mew=0.7, label="Boundary (both)")
ax.set_yscale("log")
ax.set_ylim(0.8, 300)
ax.yaxis.set_major_locator(FixedLocator([1, 3, 10, 30, 100, 300]))
ax.set_yticklabels(["1", "3", "10", "30", "100", "300"])
ax.yaxis.set_minor_locator(NullLocator())
ax.set_xticks([2010, 2013, 2016, 2019, 2022, 2025])
ax.set_xlim(2009.5, 2025.5)
ax.set_xlabel("Publication year")
ax.set_ylabel("Papers per year")
ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.92), handlelength=1.4, borderaxespad=0.2)
g = R["growth"]
ax.text(0.02, 0.98, "Log-linear fit 2010-2024: A +{}%/yr, B +{}%/yr".format(
    g["A_only"]["fit_2010_2024"]["annual_growth_pct"], g["B_only"]["fit_2010_2024"]["annual_growth_pct"]),
    transform=ax.transAxes, va="top", fontsize=6)
letter(ax, "a", x=-0.13)

# b: citation flow, raw counts with all three ratios; inset = rate per 1,000 eligible pairs
ax = fig.add_subplot(gs[0, 1])
cc = R["citation_counts"]
groups = [("Articles", "articles_only"), ("All papers", "combined"), ("Reviews", "reviews_only")]
x = range(len(groups))
w = 0.36
ax.bar([i - w / 2 for i in x], [cc[k]["B_to_A"] for _, k in groups], w, color=B_COL, label="B cites A")
ax.bar([i + w / 2 for i in x], [cc[k]["A_to_B"] for _, k in groups], w, color=A_COL, label="A cites B")
for i, (_, k) in enumerate(groups):
    ax.text(i - w / 2, cc[k]["B_to_A"] + 3, str(cc[k]["B_to_A"]), ha="center", fontsize=5.5)
    ax.text(i + w / 2, cc[k]["A_to_B"] + 3, str(cc[k]["A_to_B"]), ha="center", fontsize=5.5)
    ax.text(i, -34, "{:.2f}:1".format(cc[k]["ratio"]), ha="center", fontsize=6, color="#333333")
ax.text(-0.75, -34, "B:A", ha="left", fontsize=6, color="#333333")
ax.set_xticks(list(x))
ax.set_xticklabels([n for n, _ in groups])
ax.tick_params(axis="x", length=0, pad=2)
ax.set_ylim(0, 215)
ax.set_xlim(-0.75, 2.6)
ax.set_ylabel("Cross-cluster citations (in corpus)")
ax.legend(loc="upper right", bbox_to_anchor=(1.0, 1.06), handlelength=1, borderaxespad=0.1)
ax.text(0.98, 0.84, "Within A: {:,}\nWithin B: {:,}\n(articles)".format(cc["articles_only"]["A_to_A"],
        cc["articles_only"]["B_to_B"]), transform=ax.transAxes, ha="right", va="top", fontsize=5.5,
        color="#333333")
letter(ax, "b", x=-0.2)
ins = ax.inset_axes([0.72, 0.24, 0.24, 0.26])
nr = R["normalised_rate"]["articles_only"]
vals = [nr["B_to_A"]["per_1000_pairs"], nr["A_to_B"]["per_1000_pairs"]]
ins.bar([0, 1], vals, 0.6, color=[B_COL, A_COL])
ins.set_xticks([0, 1])
ins.set_xticklabels(["B>A", "A>B"], fontsize=5.5)
ins.tick_params(axis="x", length=0, pad=1)
ins.set_ylim(0, 0.3)
ins.set_yticks([0, 0.1, 0.2, 0.3])
ins.tick_params(axis="y", labelsize=5.5, length=1.5)
ins.set_title("per 1,000 eligible pairs", fontsize=5.5, pad=2)
for i, v in enumerate(vals):
    ins.text(i, v + 0.008, "{:.2f}".format(v), ha="center", fontsize=5.5)
for s in ins.spines.values():
    s.set_linewidth(0.4)

# c: vocabulary dot plot, per 10,000 words, log x, zeros on a floor
ax = fig.add_subplot(gs2[0, 0])
v = rows("fig1c_vocabulary.csv")
FLOOR = 0.01
mark = {"B": "*", "A": "+", "": ""}
group_names = {"social": "Social", "modality": "Recording modality", "cognitive": "Cognitive",
               "rhythm tests": "Rhythm tests (Box 2)"}
order, ylab, ypos, seps, heads, y = [], [], [], [], [], 0
last = None
for r in v:
    if r["group"] != last:
        if last is not None:
            y += 0.3
            seps.append(y - 0.65)
        last = r["group"]
        heads.append((y, group_names[r["group"]]))
        y += 1
    ypos.append(y)
    ylab.append(r["term"] + mark[r["inclusion_rule_touches"]])
    order.append(r)
    y += 1
for r, yy in zip(order, ypos):
    for key, col, dy in (("A_only", A_COL, -0.13), ("B_only", B_COL, 0.13)):
        val = float(r[key + "_per10k"])
        if val > 0:
            ax.plot(val, yy + dy, "o", ms=2.6, color=col, mec="none")
        else:
            ax.plot(FLOOR, yy + dy, "o", ms=2.4, mfc="white", mec=col, mew=0.6)
ax.set_xscale("log")
ax.set_xlim(0.006, 100)
ax.xaxis.set_major_locator(FixedLocator([0.01, 0.1, 1, 10, 100]))
ax.set_xticklabels(["0", "0.1", "1", "10", "100"])
ax.xaxis.set_minor_formatter(NullFormatter())
ax.axvline(0.018, color="#BBBBBB", lw=0.4, ls=(0, (2, 2)))
ax.set_yticks(ypos)
ax.set_yticklabels(ylab)
ax.tick_params(axis="y", length=0, pad=2)
ax.invert_yaxis()
ax.set_ylim(ypos[-1] + 0.6, -0.6)
for yy, gname in heads:
    ax.text(-0.02, yy, gname, transform=ax.get_yaxis_transform(), fontsize=6, fontweight="bold",
            color="#333333", va="center", ha="right")
for s in seps:
    ax.axhline(s, color="#DDDDDD", lw=0.4)
ax.set_xlabel("Occurrences per 10,000 words (titles and abstracts)")
ax.plot([], [], "o", ms=2.6, color=A_COL, mec="none", label="A")
ax.plot([], [], "o", ms=2.6, color=B_COL, mec="none", label="B")
ax.legend(loc="lower right", bbox_to_anchor=(1.0, 0.0), handletextpad=0.2, borderaxespad=0.2)
letter(ax, "c", x=-0.6, y=1.02)

# d: coupling labels in Cluster B
ax = fig.add_subplot(gs2[0, 1])
d = rows("fig1d_labels.csv")
d = [r for r in d if int(r["papers"]) > 0]
yy = range(len(d))
for i, r in zip(yy, d):
    q = r["query_term"]
    if q == "no":
        ax.barh(i, float(r["pct_B"]), 0.7, color="white", edgecolor=B_COL, lw=0.6)
    else:
        ax.barh(i, float(r["pct_B"]), 0.7, color=B_COL, edgecolor=B_COL, lw=0.6,
                alpha=1.0 if q == "yes" else 0.55)
    ax.text(float(r["pct_B"]) + 0.4, i, r["papers"], va="center", fontsize=5.5, color="#333333")
ax.set_yticks(list(yy))
ax.set_yticklabels([r["label"].replace("/synchronisation", "") for r in d], fontsize=5.8)
ax.tick_params(axis="y", length=0, pad=2)
ax.invert_yaxis()
ax.set_xlim(0, 32)
ax.set_xlabel("Cluster B papers using the label (%)")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(facecolor=B_COL, edgecolor=B_COL, lw=0.6, label="Query term"),
                   Patch(facecolor=B_COL, alpha=0.55, edgecolor=B_COL, lw=0.6, label="Contains a query term"),
                   Patch(facecolor="white", edgecolor=B_COL, lw=0.6, label="Not a query term")],
          loc="lower right", handlelength=1.2, borderaxespad=0.2)
L = R["labels_B"]
ax.text(0.98, 0.38, "{} labels in use\n{}% of papers use two or more".format(L["labels_in_use"],
        int(round(L["pct_two_or_more"]))), transform=ax.transAxes, ha="right", va="bottom", fontsize=6)
letter(ax, "d", x=-0.62, y=1.02)

fig.savefig(FIG / "fig1.pdf")
fig.savefig(FIG / "fig1.png", dpi=600)
plt.close(fig)

# Supp. Fig. S1: institutions, 89 mm
pts = rows("suppfig_s1_points.csv")
fig, ax = plt.subplots(figsize=(89 * MM, 80 * MM))
fig.subplots_adjust(left=0.14, right=0.97, top=0.96, bottom=0.14)
ax.plot([0.1, 40], [0.1, 40], color="#999999", lw=0.5, ls=(0, (3, 2)), zorder=1)
un = [p for p in pts if not p["label_n"]]
lb = [p for p in pts if p["label_n"]]
ax.scatter([float(p["A_credit"]) for p in un], [float(p["B_credit"]) for p in un], s=5, color=GREY,
           alpha=0.6, edgecolor="none", zorder=2)
ax.scatter([float(p["A_credit"]) for p in lb], [float(p["B_credit"]) for p in lb], s=12, color=A_COL,
           edgecolor="white", linewidth=0.3, zorder=3)
for p in lb:
    off = {"8": (-10, 5), "10": (-9, -6), "11": (-10, -6)}.get(p["label_n"], (2.5, 1.5))  # hand-placed to avoid overlap
    lead = dict(arrowstyle="-", color=A_COL, lw=0.4, shrinkA=0, shrinkB=1.5) if p["label_n"] in ("8", "11") else None
    ax.annotate(p["label_n"], (float(p["A_credit"]), float(p["B_credit"])), xytext=off,
                textcoords="offset points", fontsize=6, fontweight="bold", color=A_COL, zorder=4,
                ha="center", va="center", arrowprops=lead) if lead else \
        ax.annotate(p["label_n"], (float(p["A_credit"]), float(p["B_credit"])), xytext=off,
                    textcoords="offset points", fontsize=6, fontweight="bold", color=A_COL, zorder=4)
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(0.08, 40)
ax.set_ylim(0.08, 40)
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_locator(FixedLocator([0.1, 1, 10]))
    axis.set_minor_formatter(NullFormatter())
ax.set_xticklabels(["0.1", "1", "10"])
ax.set_yticklabels(["0.1", "1", "10"])
ax.set_xlabel("Cluster A fractional credit")
ax.set_ylabel("Cluster B fractional credit")
fig.savefig(FIG / "suppfig-s1.pdf")
fig.savefig(FIG / "suppfig-s1.png", dpi=600)
plt.close(fig)
print("written:", sorted(p.name for p in FIG.iterdir()))
