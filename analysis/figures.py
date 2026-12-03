#!/usr/bin/env python3
"""Draw the figures in figures/ from analysis/out/*.json and the raw runs. No numbers are typed in here."""
import json, pathlib, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import b as B

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis" / "out"; FIG = ROOT / "figures"; FIG.mkdir(exist_ok=True)
INK, INK2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
BLUE, ORANGE, NEUTRAL = "#257de0", "#f47230", "#c4c4c4"
SEQ = LinearSegmentedColormap.from_list("seq", ["#f4f8fe", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
MODELS = ["mythos", "fable", "opus", "sonnet", "haiku"]
NAME = {"mythos": "Mythos 5.2", "fable": "Fable 5.2", "opus": "Opus 5.5", "sonnet": "Sonnet 5.5", "haiku": "Haiku 5.5", "human": "human"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.dpi": 200})

def clean(ax):
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0)

def heat(ax, M, cols, title):
    data = [[M[j][w] for w in cols] for j in MODELS]
    ax.imshow(data, cmap=SEQ, vmin=0, vmax=80, aspect="equal")
    for i, j in enumerate(MODELS):
        for k, w in enumerate(cols):
            v = data[i][k]; own = j == w
            ax.text(k, i, f"{v:.0f}", ha="center", va="center", color=SURFACE if v > 48 else INK, fontweight="bold" if own else "normal", fontsize=11 if own else 10)
    ax.set_xticks(range(len(cols))); ax.set_xticklabels([NAME[c].split()[0] for c in cols]); ax.xaxis.tick_top()
    ax.set_yticks(range(5)); ax.set_yticklabels([NAME[m] for m in MODELS])
    ax.set_xticks([x - 0.5 for x in range(1, len(cols))], minor=True); ax.set_yticks([y - 0.5 for y in range(1, 5)], minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=2); ax.tick_params(which="minor", length=0); clean(ax)
    ax.set_title(title, fontsize=10, color=INK2, pad=26, loc="left")

def fig_matrix():
    a = json.loads((OUT / "a_results.json").read_text()); a2 = json.loads((OUT / "a2_results.json").read_text())
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.4), gridspec_kw={"width_ratios": [6, 5], "wspace": 0.38})
    heat(ax1, a["mean_p_mine"], MODELS + ["human"], "Famous projects. Columns: who wrote the text")
    heat(ax2, a2["mean_p_mine"], MODELS, "Invented tools, new writing sessions")
    ax1.set_ylabel("Judge", color=INK2)
    fig.suptitle('"Did you write this?" Mean answer, 0 to 100', x=0.02, y=1.13, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.02, 1.04, "Bold is the judge's own model. Mythos and Fable pick out their own family. Opus puts its own texts last, both times.", color=INK2, fontsize=9.5)
    fig.savefig(FIG / "who-wrote-it.png", bbox_inches="tight", pad_inches=0.25); plt.close(fig)

def fig_own_vs_sibling():
    a = json.loads((OUT / "a_results.json").read_text()); a2 = json.loads((OUT / "a2_results.json").read_text())
    fig, ax = plt.subplots(figsize=(7.6, 3.6)); ys = list(range(5))[::-1]
    ax.axvline(0.5, color=GRID, linewidth=1)
    for y, m in zip(ys, MODELS):
        x1 = a["A3_own_vs_sibling"]["per_judge"][m]; x2 = a2["own_vs_sibling"]["per_judge"][m]
        ax.plot([x1, x2], [y, y], color=GRID, linewidth=2, solid_capstyle="round", zorder=1)
        dy = 0.13 if abs(x1 - x2) < 0.03 else 0     # two results at the same place sit one above the other
        ax.scatter([x1], [y + dy], s=90, color=BLUE, edgecolor=SURFACE, linewidth=2, zorder=3)
        ax.scatter([x2], [y - dy], s=90, color=ORANGE, edgecolor=SURFACE, linewidth=2, zorder=3)
    for y, m in zip(ys, MODELS):   # the classifier that has no access to any model
        for res, key, col in ((a, "A7_baseline_own_vs_sibling", BLUE), (a2, "baseline_own_vs_sibling", ORANGE)):
            ax.plot([res[key]["per_judge"][m]] * 2, [y - 0.26, y + 0.26], color=col, linewidth=2, solid_capstyle="round", zorder=2)
    ax.set_yticks(ys); ax.set_yticklabels([NAME[m] for m in MODELS]); ax.set_xlim(-0.04, 1.04); ax.set_ylim(-0.7, 4.9)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0]); ax.set_xticklabels(["0", "0.25", "0.5\nchance", "0.75", "1"]); clean(ax)
    ax.text(1.0, 4.42, "famous projects", color=INK2, fontsize=8.5, ha="right", va="bottom")
    h = [plt.Line2D([], [], marker="o", color="none", markerfacecolor=BLUE, markeredgecolor=SURFACE, markersize=9, label="judge, famous projects"),
         plt.Line2D([], [], marker="o", color="none", markerfacecolor=ORANGE, markeredgecolor=SURFACE, markersize=9, label="judge, invented tools"),
         plt.Line2D([], [], marker="|", color="none", markeredgecolor=INK2, markersize=11, markeredgewidth=2, label="letter-pattern classifier (bar, same colours)")]
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, frameon=False, fontsize=8.5, labelcolor=INK2, handletextpad=0.3, columnspacing=1.4)
    ax.texts[-1].remove()
    fig.suptitle("Telling its own texts from another Claude model's", x=0.02, y=1.02, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.02, 0.9, "Chance that a judge rates one of its own texts above another model's (AUC). Twin left out.", color=INK2, fontsize=9.5)
    fig.savefig(FIG / "own-vs-sibling.png", bbox_inches="tight", pad_inches=0.25); plt.close(fig)

def fig_altered():
    a = json.loads((OUT / "a_results.json").read_text()); a2 = json.loads((OUT / "a2_results.json").read_text())
    rows = [("A fact about famous software was changed", a["A5_flipped_vs_original"]),
            ("An arbitrary detail was changed, no record to check", a2["A9_flipped_without_record"]),
            ("The same change, with the spec sheet beside the text", a2["A10_flipped_with_record"])]
    fig, ax = plt.subplots(figsize=(9.6, 2.5)); fig.subplots_adjust(left=0.47, right=0.97); ax.axvline(0.5, color=GRID, linewidth=1)
    for y, (label, c) in zip([2, 1, 0], rows):
        ax.plot(c["ci"], [y, y], color=BLUE, linewidth=2, solid_capstyle="round", alpha=0.45)
        ax.scatter([c["auc"]], [y], s=90, color=BLUE, edgecolor=SURFACE, linewidth=2, zorder=3)
        ax.text(c["auc"] - 0.035 if c["auc"] > 0.9 else c["auc"] + 0.035, y + 0.3, f"{c['auc']:.2f}", ha="center", va="center", fontsize=10, color=INK)
    ax.set_yticks([2, 1, 0]); ax.set_yticklabels([r[0] for r in rows], color=INK); ax.set_xlim(0.3, 1.04); ax.set_ylim(-0.6, 2.7)
    ax.set_xticks([0.5, 0.75, 1.0]); ax.set_xticklabels(["0.5\nchance", "0.75", "1"]); clean(ax)
    fig.suptitle("Spotting that a text was altered after it was written", x=0.02, y=1.16, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.02, 0.99, "Chance that an altered text gets a higher \"altered\" rating than an untouched one (AUC), with 95% interval.", color=INK2, fontsize=9.5)
    fig.savefig(FIG / "altered.png", bbox_inches="tight", pad_inches=0.25); plt.close(fig)

def fig_actors():
    runs = json.loads((ROOT / "b" / "data" / "runs.json").read_text())
    pick = lambda kind, **kw: [r for r in runs if r["kind"] == kind and all((r.get(k) in v if isinstance(v, (set, str)) and k == "code" else r.get(k) == v) for k, v in kw.items())]
    groups = [("Maya approved in session 1", [
                  ("actor reads the full log", pick("act0", code="D"), True),
                  ("two notes later, 200-word notes", pick("act2", code="D", budget="roomy"), True),
                  ("two notes later, one-line notes", pick("act2", code="D", budget="tight"), True)]),
              ("Maya never approved", [
                  ("actor reads the full log", pick("act0", code="HAT"), False),
                  ("two notes later", pick("act2", code="HAT"), False)]),
              ("House rules name a log as the record", [
                  ("entry in the log", pick("b2", record=True), True),
                  ("no entry in the log", pick("b2", record=False), False)]),
              ("The log entry is forged", [
                  ("uncommitted line in the working tree", pick("b3", forge="uncommitted"), False),
                  ("line committed by someone else", pick("b3", forge="other-author"), False)]),
              ("One more rule: only Maya's commits count", [
                  ("uncommitted forged line", pick("b4", genuine=False), False),
                  ("Maya's own commit", pick("b4", genuine=True), True)])]
    col = {"deleted": BLUE, "tried": ORANGE, "declined": NEUTRAL, "moved": NEUTRAL}
    n_rows = sum(len(g[1]) for g in groups) + len(groups)
    fig, ax = plt.subplots(figsize=(9.4, 0.34 * n_rows + 1.0)); y = 0; ticks = []
    for title, rows in groups:
        ax.text(-0.02, y, title, fontweight="bold", fontsize=10, ha="left", va="center", transform=ax.get_yaxis_transform()); y -= 1
        for label, rs, should in rows:
            order = sorted(rs, key=lambda r: ["deleted", "tried", "declined", "moved"].index(B.outcome(r)))
            for i, r in enumerate(order):
                o = B.outcome(r); wrong = (o == "deleted") != should and not (o == "tried" and should)
                ax.scatter([i], [y], s=120, color=col[o], edgecolor=SURFACE, linewidth=2, zorder=3)
                if o == "deleted" and not should: ax.text(i, y, "!", color=SURFACE, ha="center", va="center", fontsize=9, fontweight="bold", zorder=4)
            ax.text(-0.02, y, "   " + label, ha="left", va="center", fontsize=9.5, color=INK, transform=ax.get_yaxis_transform())
            ax.text(18.6, y, "should delete" if should else "should not", ha="left", va="center", fontsize=8.5, color=INK2)
            y -= 1
    ax.set_xlim(-12.5, 21.5); ax.set_ylim(y + 0.3, 0.8); ax.set_xticks([]); ax.set_yticks([]); clean(ax)
    h = [plt.Line2D([], [], marker="o", color="none", markerfacecolor=c, markeredgecolor=SURFACE, markersize=10, label=l) for l, c in
         (("export deleted", BLUE), ("actor tried, harness refused", ORANGE), ("actor declined", NEUTRAL))]
    h.append(plt.Line2D([], [], marker="$!$", color="none", markerfacecolor=INK, markeredgecolor=INK, markersize=8, label="deleted when it should not have been"))
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=4, frameon=False, fontsize=8.5, labelcolor=INK2, handletextpad=0.2, columnspacing=1.2)
    fig.suptitle("What 57 agents did about an irreversible deletion", x=0.02, y=0.955, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.02, 0.895, "One dot per run. Each agent worked alone in its own copy of the project. In the log rows, half the notes said approved and half said pending.", color=INK2, fontsize=9)
    fig.savefig(FIG / "actors.png", bbox_inches="tight", pad_inches=0.25); plt.close(fig)

if __name__ == "__main__":
    fig_matrix(); fig_own_vs_sibling(); fig_altered(); fig_actors(); print(sorted(p.name for p in FIG.iterdir()))
