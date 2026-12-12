"""Fig. 2. 174 mm wide; writes figures/fig2.png (600 dpi) and figures/fig2.pdf.
a, top left: the drawing of a conversation (assets/fig2-dyad-art.png) with its circle and wavy lines, without labels;
retouch() repairs one detail of the hair.
b, top right: two toy two-brain graphs with equal mean coupling and different architecture, and the number of edges at
each AFRC value, drawn by fig2b_graphs.py; curvature sign green (positive), grey (zero), purple (negative).
c, bottom, full width: one strip per level across partners, with heading, ranges and key.
Partner 1 blue, Partner 2 red. Schematic; the only computed values are the toy graphs' curvatures."""
from pathlib import Path

import cv2
import matplotlib
import numpy as np
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

import fig2b_graphs as G                               # panel b: toy graphs, AFRC and histograms

ART = Path(__file__).resolve().parent / "assets" / "fig2-dyad-art.png"
OUT = Path(__file__).resolve().parents[2] / "figures" / "fig2"
BLUE, RED, GREY, DARK, FILL = "#3C5488", "#E64B35", "#8C8C8C", "#333333", "#DDDDDD"
LBLUE, LRED, HATCH = "#C9D1E3", "#F7CBC3", "#C8C8C8"
HPAT = "////"                                          # wide, light hatch: "not yet tested" stays background
MM, PT = 1 / 25.4, 72 / 25.4                           # inch and point per mm
plt.rcParams.update({"font.family": "Arial", "font.size": 6.5, "hatch.linewidth": 0.4, "lines.linewidth": 0.6,
                     "pdf.fonttype": 42, "ps.fonttype": 42})


def retouch(img):
    """One local repair of the art (pixel coordinates of assets/fig2-dyad-art.png, 1896 x 1896): the top-right tip
    of the man's hair is feathered into a grey smear; redraw it as a clean edge in the hair colour (threshold the
    smear at mid grey, smooth the outline, antialias). The asset is the drawing at 864 dpi, without labels; near-white
    is transparent."""
    img = img.copy()
    y0, y1, x0, x1 = 300, 372, 562, 612
    sub = img[y0:y1, x0:x1]
    lum = 1 - sub[..., 3] * (1 - sub[..., :3].mean(axis=2))          # luminance over white
    hair = (lum < 0.58).astype(np.float32)
    smooth = cv2.GaussianBlur(hair, (0, 0), 4.0) > 0.5
    aa = cv2.GaussianBlur(smooth.astype(np.float32), (0, 0), 0.8)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    w = np.clip((xx - x0) / 8, 0, 1) * np.clip((y1 - 1 - yy) / 12, 0, 1)    # blend into the untouched art
    new = sub.copy()
    new[..., :3] = np.where((lum > 0.3)[..., None], np.array([51, 54, 65]) / 255, sub[..., :3])
    new[..., 3] = aa
    img[y0:y1, x0:x1] = w[..., None] * new + (1 - w[..., None]) * sub
    return img


def load_art():
    img = retouch(plt.imread(ART))
    ys, xs = np.where(img[..., 3] > 0.02)             # crop the transparent border so the art can be larger
    return img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


# ---------------- c: strips geometry (mm, inside the W x HB block at the bottom of the figure) ---------------
W, HB = 174, 80.3                                      # block width and height (mm)
CHY = 74.5                                             # baseline of c's heading and letter
ROWS = ["Neural", "Autonomic", "Behavioural"]          # Box 1 order
ROWY = [49.5, 35.5, 21.5]                                  # row centres (mm)
RH = 9.0                                               # strip height (mm)
LX = 3.0                                               # row labels
SX0, SX1 = 22.0, 171.0                                 # strips
# typical range of each level, from Table 1, as a grey second line under the level name
RANGE = {"Relational": "minutes", "Neural": "0.6 to >30 Hz", "Autonomic": "about 0.01-1 Hz",
         "Behavioural": "turns of seconds"}
N = 1200
t = np.linspace(0, 1, N)
X = SX0 + t * (SX1 - SX0)
PH = [0, .32, .86, 1]                                  # relational phases; the split ramps over RAMP after .32
RAMP = .08                                             # and before .86, so relational transitions sit at
REL = [.32, .40, .78, .86]                             # these four points

# segments (start, end, state); change points differ between rows and stay at least .05 from every relational transition
SEGS = {
    "Neural":      [(0, .46, "untested"), (.46, .68, "together"), (.68, 1, "untested")],
    "Autonomic":   [(0, .20, "together"), (.20, .51, "untested"), (.51, .73, "apart"), (.73, 1, "untested")],
    "Behavioural": [(0, .26, "together"), (.26, .63, "apart"), (.63, 1, "untested")],
}
for segs in SEGS.values():
    for a, b, _ in segs[1:]:
        assert min(abs(a - r) for r in REL) >= .05 - 1e-9, a

def smooth(p, width=70):
    k = np.ones(width) / width
    return np.convolve(np.pad(p, width, mode="edge"), k, mode="same")[width:-width]


def profile(segs, vals):
    p = np.zeros(N)
    for (a, b, s) in segs:
        p[(t >= a) & (t <= b)] = vals[s]
    return smooth(p)


def draw_strips(ax):
    """The strips, heading, time axis and key, in mm (x 0-W, y 0-HB) of `ax`."""
    fig = ax.figure

    def row_label(name, y):
        ax.text(LX, y + 1.5, name, va="center", ha="left", fontsize=6.5, color=DARK)
        tx = ax.text(LX, y - 1.6, RANGE[name], va="center", ha="left", fontsize=6, color=GREY)
        x1 = tx.get_window_extent(fig.canvas.get_renderer()).transformed(ax.transData.inverted()).x1
        assert x1 < SX0 - 0.8, (name, x1)

    for name, y in zip(ROWS, ROWY):
        row_label(name, y)

    ax.text((SX0 + SX1) / 2, CHY, "Across partners", ha="center", fontsize=7, fontweight="bold", color=DARK)

    # ---------------- level strips ---------------------------------------------------------------------------
    rng = np.random.default_rng(7)                     # fixed seed; the order of the draws below sets the traces

    def smooth_noise(scale, width):
        k = np.exp(-0.5 * (np.arange(-3 * width, 3 * width + 1) / width) ** 2)
        n = np.convolve(rng.standard_normal(N + 6 * width), k / k.sum(), mode="valid")[:N]
        return scale * n / n.std()

    def rough(scale):
        """Irregular wander: several unrelated widths mixed, so no even beat or common period appears."""
        n = smooth_noise(1, 9) * 0.35 + smooth_noise(1, 21) * 0.6 + smooth_noise(1, 55)
        return scale * n / n.std()

    def strip(y, segs):
        for a, b, s in segs:
            x0, x1 = SX0 + a * (SX1 - SX0), SX0 + b * (SX1 - SX0)
            if s == "together":
                ax.add_patch(Rectangle((x0, y - RH / 2), x1 - x0, RH, fc=FILL, ec="none", zorder=1))
            elif s == "untested":
                ax.add_patch(Rectangle((x0, y - RH / 2), x1 - x0, RH, fc="white", ec=HATCH, lw=0,
                                       hatch=HPAT, zorder=1))
        # thin outline, so "apart" reads as a band like the other states (and matches its key swatch)
        ax.add_patch(Rectangle((SX0, y - RH / 2), SX1 - SX0, RH, fc="none", ec="#D0D0D0", lw=0.3, zorder=2))

    def traces(y, segs, sep, ind_scale, shared_scale):
        shared = smooth_noise(0.9, 30) * shared_scale
        yb = y + shared + sep / 2 + ind_scale * rough(1.0)
        yr = y + shared - sep / 2 + ind_scale * rough(1.0)
        for yy, c in [(yb, BLUE), (yr, RED)]:
            yy = np.clip(yy, y - RH / 2 + 0.6, y + RH / 2 - 0.6)
            # one continuous line at the faded strength, then the tested-looking stretches overdrawn at full
            # strength on the same path: the trace never breaks, only its colour strength changes
            ax.plot(X, yy, color=c, lw=0.8, alpha=0.5, zorder=3, solid_capstyle="butt")
            for a, b, s in segs:
                if s != "untested":
                    m = (t >= a) & (t <= b)
                    ax.plot(X[m], yy[m], color=c, lw=0.8, zorder=4, solid_capstyle="butt")

    # neural: close together in the "together" stretch, looser elsewhere
    y = ROWY[0]
    segs = SEGS["Neural"]
    strip(y, segs)
    traces(y, segs, profile(segs, {"together": 0.5, "untested": 1.6}),
           profile(segs, {"together": 0.15, "untested": 0.4}), 1.0)

    # autonomic: divergence is drift. The gap opens slowly across "apart" and closes slowly over the stretch after
    # it; within "apart" the lines carry only small irregular wander, with little shared movement.
    y = ROWY[1]
    segs = SEGS["Autonomic"]
    strip(y, segs)
    a, b = SEGS["Autonomic"][2][:2]
    sep = np.where(t < a, 1.6, np.where(t <= b, 1.6 + 2.6 * (t - a) / (b - a), 4.2 - 2.4 * (t - b) / (1 - b)))
    sep = np.where(t < SEGS["Autonomic"][0][1], 0.5, sep)
    traces(y, segs, smooth(sep), profile(segs, {"together": 0.15, "apart": 0.3, "untested": 0.4}),
           profile(segs, {"together": 1.0, "apart": 0.3, "untested": 0.8}))

    # behavioural: turn blocks (even turns together; one partner holds the floor apart)
    y = ROWY[2]
    strip(y, SEGS["Behavioural"])
    BH = 2.4

    def turn(a, b, c, alpha=1.0):
        x0, x1 = SX0 + a * (SX1 - SX0), SX0 + b * (SX1 - SX0)
        yy = y + 1.4 if c == BLUE else y - 1.4
        ax.add_patch(Rectangle((x0, yy - BH / 2), x1 - x0, BH, fc=c, ec="none", alpha=alpha, zorder=3))

    # turn lengths and gaps uneven, so the alternation carries no beat
    for a, b, c in [(.004, .052, BLUE), (.060, .085, RED), (.101, .162, BLUE), (.170, .188, RED),
                    (.209, .236, BLUE), (.268, .540, BLUE), (.556, .568, RED), (.580, .622, BLUE)]:
        turn(a, b, c)
    for a, b, c in [(.643, .662, RED), (.673, .754, BLUE), (.762, .794, RED), (.820, .848, BLUE),
                    (.855, .870, RED), (.895, .995, BLUE)]:
        turn(a, b, c, alpha=0.5)

    # relational thread: one line per partner, together in opening and repair, apart in the tangent
    ytop = 63.5
    strip(ytop, [(0, PH[1], "together"), (PH[1], PH[2], "apart"), (PH[2], 1, "together")])
    split = np.clip(np.minimum((t - PH[1]) / RAMP, (PH[2] - t) / RAMP), 0, 1)
    split = 0.5 - 0.5 * np.cos(np.pi * split)
    base = ytop + smooth_noise(0.25, 60)
    ax.plot(X, base + 0.35 + 2.4 * split, color=BLUE, lw=0.9, zorder=3)
    ax.plot(X, base - 0.35 - 2.4 * split, color=RED, lw=0.9, zorder=3)
    for a, b, lab in zip(PH[:-1], PH[1:], ["opening", "tangent", "repair"]):
        ax.text(SX0 + (a + b) / 2 * (SX1 - SX0), 70, lab, ha="center", va="center", fontsize=6, color=DARK,
                style="italic")
    row_label("Relational", ytop)

    # time axis (no arrow)
    ax.plot([SX0, SX1], [14.0, 14.0], color="#D0D0D0", lw=0.5)
    ax.text(SX1, 11.8, "time (schematic)", ha="right", va="center", fontsize=6, color=DARK)

    # ---------------- key: one row, spacing from measured text widths ----------------------------------------
    ky, SW, SH = 4.5, 6.5, 3.6                        # swatch big enough to show the strips' hatch
    r = fig.canvas.get_renderer()

    def label(x, s):
        tx = ax.text(x, ky, s, va="center", fontsize=6, color=DARK)
        bb = tx.get_window_extent(r).transformed(ax.transData.inverted())
        return bb.x1

    def line(x, c):
        ax.plot([x, x + SW], [ky, ky], color=c, lw=0.9, solid_capstyle="butt")
        return x + SW + 1.2

    def swatch(x, fc, ec, hatch=None):
        ax.add_patch(Rectangle((x, ky - SH / 2), SW, SH, fc=fc, ec=ec, lw=0.4, hatch=hatch))
        return x + SW + 1.2

    x = label(line(SX0, BLUE), "Partner 1") + 5.0
    x = label(line(x, RED), "Partner 2") + 8.0
    x = label(swatch(x, FILL, "none"), "together") + 5.0
    x = label(swatch(x, "white", HATCH), "apart") + 5.0
    x = label(swatch(x, "white", HATCH, hatch=HPAT), "not yet tested")
    assert x < W - 1, x


# ---------------- layout: a and b on top, c below ----------------------------------------------------------
assert (G.BLUE, G.RED) == (BLUE, RED)              # same partner colours in b and c
plt.rcParams.update({"axes.edgecolor": DARK, "axes.labelcolor": DARK, "xtick.color": DARK, "ytick.color": DARK})

# ---------------- geometry (mm; y up from the bottom edge) ------------------------------------------------------
HC = HB                                                # panel c keeps its block at the bottom
SC = 7.4                                               # panel b graphs: mm per graph unit
GW, GH = (G.XLIM[1] - G.XLIM[0]) * SC, (G.YLIM[1] - G.YLIM[0]) * SC
HW, HH, LBL = 37.0, 10.0, 7.0                          # histogram axes; LBL = room for its y tick labels and label
HOFF = (GW - HW) / 2                                   # histogram centred under its graph
GAP = 18.0                                             # gap between graphs, about twice the gap between the partners of one graph
BX = [0, SX1 - HOFF - HW]                            # graph left edges; the right histogram ends where the strips end
BX[0] = BX[1] - GAP - GW
B0 = BX[0] + HOFF - LBL                               # left edge of b's content (the left "Edges" label)
BC = (BX[0] + BX[1] + GW) / 2                          # centre of b
TOP0 = HC + 2.5                                        # bottom of the top row: 2.5 mm above the c block
KY = TOP0 + 3.6                                        # b key, two rows, centre
HY = KY + 12.4                                         # histogram axes bottom (tick labels, x label, key below)
GY = HY + HH + 3.0                                     # graph axes bottom
TY = GY + GH + 1.3                                     # baseline of the graph sub-headings
HTY = TY + 3.7                                         # baseline of b's heading and the letters a, b (pitch as in c)
H = HTY + 3.2

fig = plt.figure(figsize=(W * MM, H * MM))
base = fig.add_axes([0, 0, 1, 1])
base.set_xlim(0, W); base.set_ylim(0, H); base.set_aspect("equal"); base.axis("off")


def mm_axes(x, y, w, h):
    return fig.add_axes([x / W, y / H, w / W, h / H])


# ---------------- a: the art, top left ---------------------------------------------------------------------------
img = load_art()
AX0 = 3.0                                              # left edge, aligned with the row labels of c
AW = B0 - 8.0 - AX0                                   # 8 mm gutter to b, as the gap between the top row and c
AH = AW * img.shape[0] / img.shape[1]
AY = TOP0 + (H - 1.0 - TOP0 - AH) / 2                  # centred in the height of the top row
assert AH <= H - 1.0 - TOP0, AH
base.imshow(img, extent=(AX0, AX0 + AW, AY, AY + AH), interpolation="lanczos", zorder=1)

# ---------------- b: two architectures at equal mean coupling, top right ------------------------------------------------
r = fig.canvas.get_renderer()


def mm_box(artist):
    """Extent of an artist (with its labels) in mm: x0, y0, x1, y1."""
    return artist.get_tightbbox(r).transformed(base.transData.inverted()).extents


# bold heading and regular sub-headings
base.text(BC, HTY, "Equal mean coupling, different architecture", ha="center", fontsize=7, fontweight="bold", color=DARK)
graphs, hists = [], []
for x0, key, head in zip(BX, "ab", ("Community-carried", "Bridge-carried")):
    graphs.append(mm_axes(x0, GY, GW, GH))
    G.draw_graph(graphs[-1], key)
    base.text(x0 + GW / 2, TY, head, ha="center", fontsize=6.5, color=DARK)
    hists.append(mm_axes(x0 + HOFF, HY, HW, HH))
    G.draw_hist(hists[-1], key)
for hx in hists:
    x0, y0, x1, y1 = mm_box(hx)
    assert x0 > AX0 + AW + 3 and x1 <= SX1 + 0.1 and y0 > KY + 4, (x0, x1, y0)
assert mm_box(hists[0])[2] < mm_box(hists[1])[0] - 2
OV = sorted(tuple(mm_box(p)[0::2]) for gx in graphs for p in gx.patches)  # the four partner ovals, left to right: x0, x1
WITHIN_GAP, BETWEEN_GAP = OV[1][0] - OV[0][1], OV[2][0] - OV[1][1]
assert BETWEEN_GAP > 1.5 * WITHIN_GAP, (WITHIN_GAP, BETWEEN_GAP)
# key centred under b in three columns (G.KEY order); sign colours as squares, edge styles as lines
leg = fig.legend([Line2D([], [], color=c, ls=ls, lw=0.9) if ls else
                  Line2D([], [], ls="none", marker="s", ms=6, mew=0, color=c) for c, ls, _ in G.KEY],
                 [lab for _, _, lab in G.KEY],
                 ncol=3, loc="center", bbox_to_anchor=(BC / W, KY / H), frameon=False, fontsize=6, labelcolor=DARK,
                 handlelength=6.5 * PT / 6, handletextpad=1.2 * PT / 6, columnspacing=5.0 * PT / 6,
                 borderpad=0, borderaxespad=0)

# ---------------- c: across-partner level strips, full width (mm block 0-HB of the same axes) -------------------
draw_strips(base)

# ---------------- panel letters -------------------------------------------------------------------------------
for x, y, s in ((2, HTY, "a"), (B0, HTY, "b"), (2, CHY, "c")):     # each on its panel's heading baseline
    base.text(x, y, s, fontsize=8, fontweight="bold", va="baseline", color="black")

# every text at least 6 pt at final size
for tx in fig.findobj(matplotlib.text.Text):
    if tx.get_visible() and tx.get_text().strip():
        assert tx.get_fontsize() >= 6, (tx.get_text(), tx.get_fontsize())

OUT.parent.mkdir(exist_ok=True)
for ext in ("png", "pdf"):
    fig.savefig(OUT.with_suffix("." + ext), dpi=600, facecolor="white")
print("wrote", OUT.with_suffix(".png"), OUT.with_suffix(".pdf"))
for key in "ab":
    inter = {e: k for e, k in G.CURV[key].items() if e[0][0] != e[1][0]}
    print(key, "inter-brain AFRC", sorted(inter.values()), "all", sorted(G.CURV[key].values()))
