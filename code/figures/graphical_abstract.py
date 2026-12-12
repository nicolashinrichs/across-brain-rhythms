"""Graphical abstract. Left: two partners' schematic signals at four levels (neural, autonomic, behavioural,
relational) on a log period axis, each marked converge or diverge. Right: the two toy graphs of Fig. 2b (same
within-brain edges, same number of equally weighted between-brain edges, different arrangement). Schematic; no data.
Writes figures/graphical-abstract.png, .pdf and .tiff (300 dpi).
"""
from pathlib import Path

import matplotlib
import numpy as np
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[1]
FIG = SUB / "figures"


# ---- left panel: the four levels, the example configuration and the trace generator -------------------------
LEVELS = ["neural", "autonomic", "behavioural", "relational"]
LEVEL_NAME = {"neural": "Neural", "autonomic": "Autonomic", "behavioural": "Behavioural",
              "relational": "Relational"}
# level: (converges?, what the traces show, trace span in seconds of period)
EXAMPLE = {
    "neural": (True, "speech tracking", (0.13, 1.6)),
    "autonomic": (False, "breathing", (1.6, 20)),
    "behavioural": (True, "turn timing", (1.05, 9.5)),
    "relational": (False, "conversational course", (66, 370)),
}


def x_of(u, lo, hi):
    """Map u in [0, 1] to a period between lo and hi, uniformly in log space."""
    return lo * (hi / lo) ** u


def trace(level, converges, n=1400):
    """Two schematic partner signals (u, a, b) on u in [0, 1]; amplitudes about +-1."""
    u = np.linspace(0, 1, n)
    rng = np.random.default_rng({"neural": 3, "autonomic": 5, "behavioural": 7, "relational": 11}[level])
    if level == "neural":        # oscillation, partner 2 starts out of phase and locks
        cyc = 9
        lag = np.pi * 0.9 * np.clip(1 - u / 0.45, 0, 1) ** 2
        a = np.sin(2 * np.pi * cyc * u)
        b = np.sin(2 * np.pi * cyc * u - lag)
    elif level == "autonomic":   # breathing-like waves, partner 2 slower: phase slips
        cyc = 4.5
        def breath(ph):
            return np.sin(ph) + 0.25 * np.sin(2 * ph - 0.6)
        a = breath(2 * np.pi * cyc * u) / 1.15
        b = breath(2 * np.pi * cyc * 0.72 * u) / 1.15
    elif level == "behavioural":  # quasi-periodic turns, irregular but shared timing
        k = 7
        edges = np.cumsum(np.r_[0, 0.7 + 0.6 * rng.random(k)])
        edges = edges / edges[-1]
        ph = np.interp(u, edges, np.arange(k + 1)) * 2 * np.pi
        lag = 1.6 * np.clip(1 - u / 0.4, 0, 1) ** 2
        a = np.tanh(2.2 * np.sin(ph)) / np.tanh(2.2)
        b = np.tanh(2.2 * np.sin(ph - lag)) / np.tanh(2.2)
    else:                        # slow trajectories: start together, part ways
        walk = np.cumsum(rng.normal(0, 1, (2, n + 240)), axis=1)
        walk = np.array([np.convolve(w, np.ones(120) / 120, mode="same")[120:120 + n] for w in walk])
        walk -= walk[:, :1]
        walk /= np.abs(walk).max()
        spread = u ** 1.2
        a = 0.15 * np.sin(2 * np.pi * 1.5 * u) + 0.25 * walk[0] * spread + 1.0 * spread
        b = 0.15 * np.sin(2 * np.pi * 1.5 * u) + 0.25 * walk[1] * spread - 1.0 * spread
    return u, a, b


with matplotlib.rc_context():                      # keep fig2b_graphs.py's style settings out of this figure
    import fig2b_graphs as G
POS, WITHIN, INTER = G.POS, G.WITHIN, G.INTER

BLUE, RED, DARK, LIGHTEDGE, GRID, SHADE, NODE = "#3C5488", "#E64B35", "#333333", "#B0B0B0", "#E6E6E6", \
    "#F0F0F0", "#4D4D4D"
plt.rcParams.update({"font.family": "Arial", "font.size": 11, "pdf.fonttype": 42, "ps.fonttype": 42})
ARROW = dict(lw=1.4, mutation_scale=9, shrinkA=0, shrinkB=0)

fig = plt.figure(figsize=(8.0, 3.2))   # 2400 x 960 px at 300 dpi; >= 1328 x 531 at any dpi >= 166

# ---- left: two partners at four levels ---------------------------------------------------------------
ax = fig.add_axes([0.13, 0.2, 0.26, 0.62])
ypos = {lev: len(LEVELS) - 1 - k for k, lev in enumerate(LEVELS)}
for k in range(len(LEVELS) + 1):
    ax.axhline(k - 0.5, color=GRID, lw=0.6, zorder=0)
for lev in LEVELS:
    conv, _, (lo, hi) = EXAMPLE[lev]
    u, a, b = trace(lev, conv)
    x, y, off = x_of(u, lo, hi), ypos[lev], (0.03 if conv else 0)
    ax.plot(x, y + off + 0.28 * a, color=BLUE, lw=1.2)
    ax.plot(x, y - off + 0.28 * b, color=RED, lw=1.2)
    tr = ax.get_yaxis_transform()
    for s_ in (-1, 1):
        tip, tail = (1.08 + s_ * 0.012, 1.08 + s_ * 0.075) if conv else (1.08 + s_ * 0.08, 1.08 + s_ * 0.014)
        ax.annotate("", (tip, y), (tail, y), xycoords=tr, textcoords=tr, annotation_clip=False,
                    arrowprops=dict(arrowstyle="-|>", color=DARK, **ARROW))
    ax.text(1.18, y, "Converge" if conv else "Diverge", transform=tr, va="center", fontsize=10)
ax.set_xscale("log")
ax.set_xlim(0.1, 400)
ax.set_ylim(-0.5, len(LEVELS) - 0.5)
ax.set_yticks([ypos[l] for l in LEVELS])
ax.set_yticklabels([LEVEL_NAME[l] for l in LEVELS], fontsize=10)
ax.set_xticks([0.1, 1, 10, 100])
ax.set_xticklabels(["0.1 s", "1 s", "10 s", "100 s"], fontsize=9)
ax.tick_params(axis="y", length=0, pad=4)
ax.tick_params(axis="x", length=2.5, pad=2)
ax.minorticks_off()
for s_ in ("left", "right", "top"):
    ax.spines[s_].set_visible(False)
fig.text(0.02, 0.95, "Converge at one level, diverge at another", fontsize=12, fontweight="bold", va="top")
for k_, (c_, lab_) in enumerate(((BLUE, "Partner 1"), (RED, "Partner 2"))):   # key under the title
    x0_ = 0.13 + k_ * 0.13
    fig.add_artist(plt.Line2D([x0_, x0_ + 0.03], [0.865, 0.865], color=c_, lw=1.4))
    fig.text(x0_ + 0.037, 0.865, lab_, fontsize=9, va="center")

# ---- right: two architectures at equal strength --------------------------------------------------
fig.text(0.565, 0.95, "Equal coupling, different architecture", fontsize=12, fontweight="bold", va="top")
fig.text(0.565, 0.865, "Same number of equal-weight links between brains", fontsize=9, va="center",
         color="#555555")
for k, (key, lab) in enumerate((("a", "Shared community"), ("b", "Bridges"))):
    gx = fig.add_axes([0.555 + k * 0.225, 0.06, 0.215, 0.74])
    for x0 in (-1.6, 1.6):
        gx.add_patch(Ellipse((x0, 0), 1.75, 3.2, fc=SHADE, ec="none", zorder=0))
    for u, v in WITHIN:
        (x1, y1), (x2, y2) = POS[u], POS[v]
        gx.plot([x1, x2], [y1, y2], color=LIGHTEDGE, lw=1.2, zorder=1, solid_capstyle="round")
    for u, v in INTER[key]:
        (x1, y1), (x2, y2) = POS[u], POS[v]
        gx.plot([x1, x2], [y1, y2], color=DARK, lw=1.6, zorder=2, solid_capstyle="round")
    for x, y in POS.values():
        gx.plot(x, y, "o", ms=5, color=NODE, mec="white", mew=0.6, zorder=3)
    gx.text(0, -1.9, lab, ha="center", va="top", fontsize=10, wrap=False)
    gx.set_xlim(-2.6, 2.6)
    gx.set_ylim(-2.4, 1.7)
    gx.set_aspect("equal")
    gx.axis("off")

FIG.mkdir(exist_ok=True)
for ext in ("png", "pdf", "tiff"):
    fig.savefig(FIG / f"graphical-abstract.{ext}", dpi=300)
print("wrote", *(FIG / f"graphical-abstract.{e}" for e in ("png", "pdf", "tiff")))
