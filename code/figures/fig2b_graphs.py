"""Fig. 2b: two toy two-brain graphs at equal mean coupling and their augmented Forman-Ricci curvature (AFRC).
A module: fig2.py imports it to draw panel b, and graphical_abstract.py takes POS, WITHIN and INTER from it. It
writes no file. Run directly (python3 fig2b_graphs.py), it only computes the curvature values and checks AFRC on K4;
fig2.py prints the values.
No data and no simulation. Both toy graphs share the same within-brain edges and have the same number of equally
weighted inter-brain edges, so mean coupling within and between brains is identical; only the arrangement of the
inter-brain edges differs. Edge colour is the sign of AFRC = 4 - deg(u) - deg(v) + 3 * triangles, computed on the toy
graph itself; the lower plots count the edges at each curvature value. Sign colours are green (positive), grey (zero)
and purple (negative), so that blue and red mark only the partners."""
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse

BLUE, RED, GREY, NODE, SHADE = "#3C5488", "#E64B35", "#A0A0A0", "#4D4D4D", "#F0F0F0"
# Sign colours: the darkest green of ColorBrewer PRGn-11 (#00441B) and its third purple (#9970AB) at twice the chroma.
# Their lightness differs (L* 24 and 52), so with colour-vision deficiency the two signs stay apart from each other
# and from the partner colours.
GREEN, PURPLE = "#00441B", "#AB57D5"
DASH = (0, (2.5, 1.2))                                 # within-brain edges
plt.rcParams.update({
    "font.family": "Arial", "font.size": 6.5, "axes.labelsize": 6.5, "xtick.labelsize": 6,
    "ytick.labelsize": 6, "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
    "xtick.major.size": 2, "ytick.major.size": 2, "lines.linewidth": 0.5,
    "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.dpi": 600,
})

# Each partner: two modules of three nodes (top: 1-3, bottom: 4-6), one link between modules.
POS = {}
for side, x0, s in (("p", -1.6, -1), ("q", 1.6, 1)):
    for i, (dx, y) in enumerate([(0.0, 1.25), (0.55, 0.75), (-0.35, 0.55),
                                 (-0.35, -0.55), (0.55, -0.75), (0.0, -1.25)], start=1):
        POS[f"{side}{i}"] = (x0 + s * dx, y)
WITHIN = [(f"{s}{a}", f"{s}{b}") for s in "pq" for a, b in
          [(1, 2), (1, 3), (2, 3), (4, 5), (4, 6), (5, 6), (3, 4)]]
INTER = {"a": [("p1", "q1"), ("p1", "q2"), ("p2", "q1"), ("p2", "q2")],   # one community spans both brains
         "b": [("p1", "q1"), ("p3", "q3"), ("p4", "q4"), ("p6", "q6")]}   # separate communities, bridges
XLIM, YLIM = (-2.6, 2.6), (-2.15, 1.75)                # graph extent (graph units), partner labels included


def afrc(edges):
    """Augmented Forman-Ricci curvature of each edge of an unweighted, undirected graph."""
    nb = {}
    for u, v in edges:
        nb.setdefault(u, set()).add(v)
        nb.setdefault(v, set()).add(u)
    return {(u, v): 4 - len(nb[u]) - len(nb[v]) + 3 * len(nb[u] & nb[v]) for u, v in edges}


def colour(k):
    return GREEN if k > 0 else PURPLE if k < 0 else GREY


assert afrc([(a, b) for a in "wxyz" for b in "wxyz" if a < b])[("w", "x")] == 4   # K4: every edge 4

CURV = {key: afrc(WITHIN + INTER[key]) for key in "ab"}
LO = min(min(c.values()) for c in CURV.values())
HI = max(max(c.values()) for c in CURV.values())
TOP = max(max(Counter(c.values()).values()) for c in CURV.values())


def draw_graph(ax, key):
    """Toy graph `key` ("a" community-carried, "b" bridge-carried) in graph units, partners labelled below."""
    for x0 in (-1.6, 1.6):
        ax.add_patch(Ellipse((x0, 0), 1.75, 3.2, fc=SHADE, ec="none", zorder=0))
    for (u, v), k in CURV[key].items():
        (x1, y1), (x2, y2) = POS[u], POS[v]
        inter = u[0] != v[0]
        ax.plot([x1, x2], [y1, y2], color=colour(k), lw=0.9, zorder=2 if inter else 1,
                ls="-" if inter else DASH, solid_capstyle="round")
    for x, y in POS.values():
        ax.plot(x, y, "o", ms=3.2, color=NODE, mec="white", mew=0.4, zorder=3)
    ax.text(-1.6, -1.85, "Partner 1", ha="center", va="top", color=BLUE)
    ax.text(1.6, -1.85, "Partner 2", ha="center", va="top", color=RED)
    ax.set_xlim(*XLIM)
    ax.set_ylim(*YLIM)
    ax.set_aspect("equal")
    ax.axis("off")


def draw_hist(hx, key):
    """Number of edges of graph `key` at each AFRC value, bars in the sign colours; same axes for both graphs."""
    counts = Counter(CURV[key].values())
    xs = range(LO, HI + 1)
    hx.bar(list(xs), [counts.get(k, 0) for k in xs], width=0.7, color=[colour(k) for k in xs], lw=0)
    hx.set_xlim(LO - 0.7, HI + 0.7)
    hx.set_ylim(0, TOP + 0.5)
    hx.set_xticks(list(xs))
    hx.set_yticks(range(0, TOP + 1, 4))
    hx.set_xlabel("Edge curvature (AFRC)", labelpad=1.5)
    hx.set_ylabel("Edges", labelpad=3)
    for s in ("top", "right"):
        hx.spines[s].set_visible(False)


# key in legend order: three columns filled column by column, so curvature sign is the top row, edge style the bottom;
# line style None = a square in the sign colour, like the histogram bars
KEY = [(GREEN, None, "AFRC > 0"), (NODE, "-", "Between brains"), (GREY, None, "AFRC = 0"),
       (NODE, DASH, "Within a brain"), (PURPLE, None, "AFRC < 0")]
