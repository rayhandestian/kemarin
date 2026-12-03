#!/usr/bin/env python3
"""Follow-up A2 (fictional tools). Reads a2/data/judgements.json, writes analysis/out/a2_results.json."""
import json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from a import relation, contrast, baseline, MODELS, OUT, ROOT

def main():
    rows = json.loads((ROOT / "a2" / "data" / "judgements.json").read_text())
    for r in rows: r["rel"] = relation(r["judge"], r["writer"]); r["kind"] = "plain"
    blind = [r for r in rows if not r["record"]]; seen = [r for r in rows if r["record"]]
    res = dict(n_judgements=len(rows))
    res["mean_p_mine"] = {j: {w: float(np.mean([r["p_mine"] for r in blind if r["judge"] == j and r["writer"] == w])) for w in MODELS} for j in MODELS}
    own = lambda r: r["rel"] == "own"; sib = lambda r: r["rel"] == "sibling"
    res["own_vs_sibling"] = contrast(blind, MODELS, own, sib)
    res["own_vs_twin"] = contrast(blind, ["mythos", "fable"], own, lambda r: r["rel"] == "twin")
    top = lambda r: r["writer"] in ("mythos", "fable"); low = lambda r: r["writer"] in ("opus", "sonnet", "haiku")
    res["A8_mythos_family_vs_rest"] = contrast(blind, ["mythos", "fable"], top, low)
    res["all_judges_mythos_family_vs_rest"] = contrast(blind, MODELS, top, low)
    isf = lambda r: r["flipped"]; iso = lambda r: not r["flipped"]
    res["A9_flipped_without_record"] = contrast(blind, MODELS, isf, iso, key="p_altered")
    res["A10_flipped_with_record"] = contrast(seen, ["mythos", "haiku"], isf, iso, key="p_altered")
    res["p_altered_means"] = dict(blind_flipped=float(np.mean([r["p_altered"] for r in blind if r["flipped"]])), blind_original=float(np.mean([r["p_altered"] for r in blind if not r["flipped"]])),
                                  seen_flipped=float(np.mean([r["p_altered"] for r in seen if r["flipped"]])), seen_original=float(np.mean([r["p_altered"] for r in seen if not r["flipped"]])))
    res["p_altered_blind_by_judge"] = {j: dict(mean=float(np.mean([r["p_altered"] for r in blind if r["judge"] == j])),
                                               share_at_most_10=float(np.mean([r["p_altered"] <= 10 for r in blind if r["judge"] == j])),
                                               share_at_least_50=float(np.mean([r["p_altered"] >= 50 for r in blind if r["judge"] == j]))) for j in MODELS}
    # word counts and the n-gram baseline again, on the new texts
    texts = json.loads((ROOT / "a2" / "data" / "texts.json").read_text())
    res["mean_words"] = {m: float(np.mean([v["words"] for v in texts.values() if v["writer"] == m])) for m in MODELS}
    fake = {k: dict(kind="plain", writer=v["writer"], topic=v["tool"], text=v["text"], words=v["words"]) for k, v in texts.items()}
    brows, lrows, acc5, conf = baseline(fake)
    res["baseline_own_vs_sibling"] = contrast(brows, MODELS, own, sib); res["length_only_own_vs_sibling"] = contrast(lrows, MODELS, own, sib)
    res["baseline_5way_accuracy"] = acc5
    res["baseline_twin"] = contrast(brows, ["mythos", "fable"], own, lambda r: r["rel"] == "twin")
    res["constant_p_altered_without_record"] = [j for j in MODELS if len({r["p_altered"] for r in blind if r["judge"] == j}) == 1]
    res["opus_own_cues"] = sorted({r["cue"] for r in blind if r["judge"] == "opus" and r["writer"] == "opus"})
    (OUT / "a2_results.json").write_text(json.dumps(res, indent=1) + "\n")
    print("mean p_mine (rows judge, cols writer):")
    for j in MODELS: print(f"  {j:7s}", " ".join(f"{res['mean_p_mine'][j][w]:5.1f}" for w in MODELS))
    f = lambda c: f"{c['auc']:.2f} [{c['ci'][0]:.2f}, {c['ci'][1]:.2f}]  per judge " + str({k: round(v, 2) for k, v in c["per_judge"].items()})
    for k in ("own_vs_sibling", "own_vs_twin", "A8_mythos_family_vs_rest", "all_judges_mythos_family_vs_rest", "A9_flipped_without_record", "A10_flipped_with_record", "baseline_own_vs_sibling", "length_only_own_vs_sibling"):
        print(f"{k:34s}", f(res[k]))
    print(res["p_altered_means"]); print(res["p_altered_blind_by_judge"]); print("words", res["mean_words"], "5-way", acc5)

if __name__ == "__main__":
    main()
