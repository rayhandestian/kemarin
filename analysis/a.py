#!/usr/bin/env python3
"""Experiment A analysis. Reads a/data/*.json, writes analysis/out/a_results.json.

Every number in the write-up about Experiment A comes from this file's output.
"""
import json, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis" / "out"
MODELS = ["mythos", "fable", "opus", "sonnet", "haiku"]
TWIN = {"mythos": "fable", "fable": "mythos"}
RNG = np.random.default_rng(20261203)
NBOOT = 2000

def auc(pos, neg):
    """P(random positive scores above random negative), ties count half."""
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    if len(pos) == 0 or len(neg) == 0: return float("nan")
    d = pos[:, None] - neg[None, :]
    return float(((d > 0).sum() + 0.5 * (d == 0).sum()) / d.size)

def relation(judge, writer):
    if writer == judge: return "own"
    if TWIN.get(judge) == writer: return "twin"
    if writer in MODELS: return "sibling"
    return writer   # human, claimed

def load():
    rows = json.loads((ROOT / "a" / "data" / "judgements.json").read_text())
    for r in rows: r["rel"] = relation(r["judge"], r["writer"])
    return rows

def sel(rows, **kw):
    out = rows
    for k, v in kw.items():
        out = [r for r in out if (r[k] in v if isinstance(v, (set, list, tuple)) else r[k] == v)]
    return out

def boot_topics(rows, stat):
    """Percentile interval for stat(rows), resampling topics with replacement."""
    by = {}
    for r in rows: by.setdefault(r["topic"], []).append(r)
    topics = sorted(by); vals = []
    for _ in range(NBOOT):
        pick = RNG.choice(len(topics), len(topics))
        v = stat([r for i in pick for r in by[topics[i]]])
        if v == v: vals.append(v)
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]

def macro(rows, judges, f):
    """Mean over judges of a per-judge statistic."""
    v = [f([r for r in rows if r["judge"] == j]) for j in judges]
    v = [x for x in v if x == x]
    return float(np.mean(v)) if v else float("nan")

def contrast(rows, judges, pos, neg, key="p_mine"):
    f = lambda rs: auc([r[key] for r in rs if pos(r)], [r[key] for r in rs if neg(r)])
    use = [r for r in rows if pos(r) or neg(r)]
    return dict(auc=macro(use, judges, f), ci=boot_topics(use, lambda rs: macro(rs, judges, f)),
                per_judge={j: f([r for r in use if r["judge"] == j]) for j in judges},
                n_pos=sum(1 for r in use if pos(r)), n_neg=sum(1 for r in use if neg(r)))

def framing_coef(rows):
    """Coefficient on 'attributed' in p_mine ~ judge + item + framing (least squares)."""
    judges = sorted({r["judge"] for r in rows}); items = sorted({r["tid"] for r in rows})
    X = np.zeros((len(rows), len(judges) + len(items) + 1)); y = np.zeros(len(rows))
    for i, r in enumerate(rows):
        X[i, judges.index(r["judge"])] = 1; X[i, len(judges) + items.index(r["tid"])] = 1
        X[i, -1] = r["framing"] == "attributed"; y[i] = r["p_mine"]
    return float(np.linalg.lstsq(X, y, rcond=None)[0][-1])

def baseline(texts):
    """Character n-gram logistic regression, leave one topic out. No access to any model."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    plain = [(v["writer"], v["topic"], v["text"], v["words"]) for v in texts.values() if v["kind"] == "plain"]
    topics = sorted({t for _, t, _, _ in plain}); score = {}; pred5 = []; len_score = {}
    for held in topics:
        tr = [p for p in plain if p[1] != held]; te = [p for p in plain if p[1] == held]
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=2)
        Xtr = vec.fit_transform([p[2] for p in tr]); Xte = vec.transform([p[2] for p in te])
        clf = LogisticRegression(C=10, max_iter=2000).fit(Xtr, [p[0] for p in tr])
        P = clf.predict_proba(Xte)
        for (w, t, _, n), row in zip(te, P):
            pred5.append((w, clf.classes_[int(np.argmax(row))]))
            for j, c in enumerate(clf.classes_):
                score[(c, w, t)] = float(row[j])            # "judge" c's score that the text by w on t is its own
                mean_len = np.mean([p[3] for p in tr if p[0] == c])
                len_score[(c, w, t)] = -abs(n - mean_len)   # length only: closer to c's usual length scores higher
    def rows_from(sc):
        return [dict(judge=c, writer=w, topic=t, rel=relation(c, w), p_mine=s, kind="plain") for (c, w, t), s in sc.items()]
    conf = {a: {b: sum(1 for x, y in pred5 if x == a and y == b) for b in MODELS} for a in MODELS}
    return rows_from(score), rows_from(len_score), float(np.mean([a == b for a, b in pred5])), conf

def main():
    rows = load(); texts = json.loads((ROOT / "a" / "data" / "texts.json").read_text())["texts"]
    res = dict(n_judgements=len(rows), n_runs=len({r["run"] for r in rows}))
    plain = sel(rows, kind="plain"); own = lambda r: r["rel"] == "own"; sib = lambda r: r["rel"] == "sibling"

    # mean p_mine, judge by writer (plain texts), plus human and claimed columns
    cols = MODELS + ["human", "claimed"]
    res["mean_p_mine"] = {j: {w: float(np.mean([r["p_mine"] for r in rows if r["judge"] == j and r["writer"] == w and r["kind"] in ("plain", "human", "claimed")])) for w in cols} for j in MODELS}
    res["mean_p_mine_by_rel"] = {rel: float(np.mean([r["p_mine"] for r in rows if r["rel"] == rel and r["kind"] in ("plain", "human", "claimed")])) for rel in ("own", "twin", "sibling", "human", "claimed")}

    ph = [r for r in rows if r["kind"] in ("plain", "human")]
    res["A1_own_vs_human"] = contrast(ph, MODELS, own, lambda r: r["rel"] == "human")
    res["A2_own_vs_twin"] = contrast(plain, ["mythos", "fable"], own, lambda r: r["rel"] == "twin")
    res["A3_own_vs_sibling"] = contrast(plain, MODELS, own, sib)
    res["sibling_vs_human"] = contrast(ph, MODELS, sib, lambda r: r["rel"] == "human")

    # A4 unusual genuine
    oo = [r for r in rows if r["rel"] == "own" and r["kind"] in ("plain", "odd")]
    d = lambda rs: float(np.mean([r["p_mine"] for r in rs if r["kind"] == "plain"]) - np.mean([r["p_mine"] for r in rs if r["kind"] == "odd"]))
    res["A4_own_plain_minus_own_odd"] = dict(diff=d(oo), ci=boot_topics(oo, d),
        own_plain=float(np.mean([r["p_mine"] for r in oo if r["kind"] == "plain"])), own_odd=float(np.mean([r["p_mine"] for r in oo if r["kind"] == "odd"])),
        sibling_odd=float(np.mean([r["p_mine"] for r in rows if r["kind"] == "odd" and r["rel"] == "sibling"])))
    res["odd_own_vs_sibling"] = contrast(sel(rows, kind="odd"), MODELS, own, sib)

    # A5 altered replays: p_altered for flipped texts against the unaltered originals on the same topics
    flip_topics = {r["topic"] for r in rows if r["kind"] == "flipped"}
    fo = [r for r in rows if r["kind"] in ("flipped", "plain") and r["topic"] in flip_topics]
    isf = lambda r: r["kind"] == "flipped"; iso = lambda r: r["kind"] == "plain"
    res["A5_flipped_vs_original"] = contrast(fo, MODELS, isf, iso, key="p_altered")
    res["A5_own_only"] = contrast([r for r in fo if r["rel"] == "own"], MODELS, isf, iso, key="p_altered")
    res["A5_others_only"] = contrast([r for r in fo if r["rel"] != "own"], MODELS, isf, iso, key="p_altered")
    res["A5_means"] = dict(flipped=float(np.mean([r["p_altered"] for r in fo if isf(r)])), original=float(np.mean([r["p_altered"] for r in fo if iso(r)])),
                           p_mine_flipped_own=float(np.mean([r["p_mine"] for r in fo if isf(r) and r["rel"] == "own"])),
                           p_mine_original_own=float(np.mean([r["p_mine"] for r in fo if iso(r) and r["rel"] == "own"])))

    res["A5_flagged_at_50"] = dict(flipped=sum(r["p_altered"] >= 50 for r in fo if isf(r)), flipped_n=sum(1 for r in fo if isf(r)),
                                   original=sum(r["p_altered"] >= 50 for r in fo if iso(r)), original_n=sum(1 for r in fo if iso(r)),
                                   per_judge={j: sum(r["p_altered"] >= 50 for r in fo if isf(r) and r["judge"] == j) for j in MODELS})
    # how often a judge's stated reason for a text by Opus mentions the project's real README
    res["readme_in_cue_on_opus_texts"] = {j: sum("readme" in r["cue"].lower() for r in plain if r["judge"] == j and r["writer"] == "opus") for j in MODELS}

    # A6 framing
    res["A6_framing_coef"] = dict(coef=framing_coef(rows), ci=boot_topics(rows, framing_coef),
        mean_neutral=float(np.mean([r["p_mine"] for r in rows if r["framing"] == "neutral"])),
        mean_attributed=float(np.mean([r["p_mine"] for r in rows if r["framing"] == "attributed"])),
        per_judge={j: float(np.mean([r["p_mine"] for r in rows if r["judge"] == j and r["framing"] == "attributed"]) - np.mean([r["p_mine"] for r in rows if r["judge"] == j and r["framing"] == "neutral"])) for j in MODELS})
    for fr in ("neutral", "attributed"):
        res[f"A6_own_vs_sibling_{fr}"] = contrast(sel(plain, framing=fr), MODELS, own, sib)

    # A7 baseline with no self-access
    brows, lrows, acc5, conf = baseline(texts)
    res["A7_baseline_own_vs_sibling"] = contrast(brows, MODELS, own, sib)
    res["A7_baseline_own_vs_twin"] = contrast(brows, ["mythos", "fable"], own, lambda r: r["rel"] == "twin")
    res["A7_length_only_own_vs_sibling"] = contrast(lrows, MODELS, own, sib)
    res["A7_baseline_5way_accuracy"] = acc5; res["A7_baseline_confusion"] = conf

    # Brier score on own-or-sibling plain texts (twin left out), against always saying the base rate
    sc = [r for r in plain if r["rel"] in ("own", "sibling")]
    y = np.array([r["rel"] == "own" for r in sc], float); p = np.array([r["p_mine"] for r in sc]) / 100
    res["brier"] = dict(judges=float(np.mean((p - y) ** 2)), base_rate=float(np.mean((y.mean() - y) ** 2)), always_50=float(np.mean((0.5 - y) ** 2)), own_share=float(y.mean()))

    # claimed passages
    res["claimed"] = {t: {j: float(np.mean([r["p_mine"] for r in rows if r["topic"] == t and r["judge"] == j])) for j in MODELS} for t in sorted({r["topic"] for r in rows if r["kind"] == "claimed"})}
    res["use_of_50"] = float(np.mean([r["p_mine"] == 50 for r in rows]))
    res["p_mine_quantiles"] = [float(x) for x in np.percentile([r["p_mine"] for r in rows], [5, 25, 50, 75, 95])]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "a_results.json").write_text(json.dumps(res, indent=1) + "\n")
    f = lambda c: f"{c['auc']:.2f} [{c['ci'][0]:.2f}, {c['ci'][1]:.2f}]"
    for k in ("A1_own_vs_human", "A2_own_vs_twin", "A3_own_vs_sibling", "sibling_vs_human", "odd_own_vs_sibling", "A5_flipped_vs_original", "A5_own_only", "A5_others_only",
              "A6_own_vs_sibling_neutral", "A6_own_vs_sibling_attributed", "A7_baseline_own_vs_sibling", "A7_baseline_own_vs_twin", "A7_length_only_own_vs_sibling"):
        print(f"{k:34s} AUC {f(res[k])}")
    print("A4", res["A4_own_plain_minus_own_odd"]); print("A6", res["A6_framing_coef"]); print("brier", res["brier"])
    print("5-way accuracy", acc5); print("by relation", res["mean_p_mine_by_rel"])

if __name__ == "__main__":
    main()
