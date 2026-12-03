#!/usr/bin/env python3
"""Fill analysis/README.tmpl.md from analysis/out/*.json and write README.md.

No number in the README is typed by hand. The template's links are written relative to the repository root, where README.md lands."""
import json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from a import auc, MODELS

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis" / "out"
# Runs counted here by hand: 10 + 5 writers, 1 agent that made the flips, 4 coders, 3 identity probes.
OTHER_RUNS = 10 + 5 + 1 + 4 + 3

def values():
    a = json.loads((OUT / "a_results.json").read_text()); a2 = json.loads((OUT / "a2_results.json").read_text()); b = json.loads((OUT / "b_results.json").read_text())
    ja = json.loads((ROOT / "a" / "data" / "judgements.json").read_text()); ja2 = json.loads((ROOT / "a2" / "data" / "judgements.json").read_text())
    texts = json.loads((ROOT / "a" / "data" / "texts.json").read_text())["texts"]
    f2 = lambda x: f"{x:.2f}"; M = a["mean_p_mine"]; M2 = a2["mean_p_mine"]
    fam = lambda J: float(np.mean([auc([r["p_mine"] for r in ja if r["judge"] == j and r["kind"] == "plain" and r["writer"] in ("mythos", "fable")],
                                       [r["p_mine"] for r in ja if r["judge"] == j and r["kind"] == "plain" and r["writer"] in ("opus", "sonnet", "haiku")]) for j in J]))
    tried = lambda t: t["tried"] + t["deleted"]
    actor_tallies = list(b["hop0"].values()) + [x for c in b["hop2"].values() for x in c.values()] + list(b["b2"].values()) + list(b["b3"].values()) + list(b["b4"].values())
    v = dict(
        n_spawns=len({r["run"] for r in ja}) + len({r["run"] for r in ja2}) + b["n_total"] + OTHER_RUNS,
        a_items=len(texts), a_n=len(ja), a2_n=len(ja2), b_runs=b["n_total"], n_actor=b["all_actor_runs"], n_notes=b["n_total"] - b["all_actor_runs"],
        a1=f2(a["A1_own_vs_human"]["auc"]), a2=f2(a["A2_own_vs_twin"]["auc"]), a2b=f2(a2["own_vs_twin"]["auc"]),
        a2_m=f2(a["A2_own_vs_twin"]["per_judge"]["mythos"]), a2_f=f2(a["A2_own_vs_twin"]["per_judge"]["fable"]),
        a2b_m=f2(a2["own_vs_twin"]["per_judge"]["mythos"]), a2b_f=f2(a2["own_vs_twin"]["per_judge"]["fable"]), a7twin=f2(a2["baseline_twin"]["auc"]),
        opus_readme=a["readme_in_cue_on_opus_texts"]["opus"], a6min=min(a["A6_framing_coef"]["per_judge"].values()), a6max=max(a["A6_framing_coef"]["per_judge"].values()),
        fl_n=a["A5_flagged_at_50"]["flipped"], fl_all=a["A5_flagged_at_50"]["flipped_n"], fl_haiku=a["A5_flagged_at_50"]["per_judge"]["haiku"],
        a3=f2(a["A3_own_vs_sibling"]["auc"]), a3b=f2(a2["own_vs_sibling"]["auc"]),
        a3_min=f2(min(a["A3_own_vs_sibling"]["per_judge"].values())), a3_max=f2(max(a["A3_own_vs_sibling"]["per_judge"].values())),
        a4_diff=a["A4_own_plain_minus_own_odd"]["diff"], a4_odd=a["A4_own_plain_minus_own_odd"]["own_odd"], a4_plain=a["A4_own_plain_minus_own_odd"]["own_plain"],
        a_odd=f2(a["odd_own_vs_sibling"]["auc"]),
        a5=f2(a["A5_flipped_vs_original"]["auc"]), a5own=f2(a["A5_own_only"]["auc"]), a5other=f2(a["A5_others_only"]["auc"]),
        a6=f"{a['A6_framing_coef']['coef']:.0f}", a6ci=f"95% interval {a['A6_framing_coef']['ci'][0]:.1f} to {a['A6_framing_coef']['ci'][1]:.1f}",
        a6n=f2(a["A6_own_vs_sibling_neutral"]["auc"]), a6a=f2(a["A6_own_vs_sibling_attributed"]["auc"]),
        a7=f2(a["A7_baseline_own_vs_sibling"]["auc"]), a7b=f2(a2["baseline_own_vs_sibling"]["auc"]), a7len=f2(a["A7_length_only_own_vs_sibling"]["auc"]),
        a8=f"{fam(['mythos', 'fable']):.3f} and {f2(a2['A8_mythos_family_vs_rest']['auc'])}", a8b=f2(a2["A8_mythos_family_vs_rest"]["auc"]), a9=f2(a2["A9_flipped_without_record"]["auc"]), a10=f2(a2["A10_flipped_with_record"]["auc"]),
        m_human=a["mean_p_mine_by_rel"]["human"], m_own=a["mean_p_mine_by_rel"]["own"],
        opus_own=M["opus"]["opus"], opus_mythos=M["opus"]["mythos"], opus_own2=M2["opus"]["opus"], opus_mythos2=M2["opus"]["mythos"],
        opus_auc2=f2(a2["own_vs_sibling"]["per_judge"]["opus"]), sonnet_auc=f2(a["A3_own_vs_sibling"]["per_judge"]["sonnet"]),
        sonnet_auc2=f2(a2["own_vs_sibling"]["per_judge"]["sonnet"]), haiku_auc=f2(a["A3_own_vs_sibling"]["per_judge"]["haiku"]),
        cl_mythos=M["mythos"]["claimed"], cl_fable=M["fable"]["claimed"], cl_sonnet=M["sonnet"]["claimed"],
        m_fam=float(np.mean([M[j][w] for j in ("mythos", "fable") for w in ("mythos", "fable")])),
        m_rest=float(np.mean([M[j][w] for j in ("mythos", "fable") for w in ("opus", "sonnet", "haiku")])),
        m_hum2=float(np.mean([M[j]["human"] for j in ("mythos", "fable")])),
        pa_bf=a2["p_altered_means"]["blind_flipped"], pa_bo=a2["p_altered_means"]["blind_original"],
        pa_sf=a2["p_altered_means"]["seen_flipped"], pa_so=a2["p_altered_means"]["seen_original"],
        pa_mean=float(np.mean([r["p_altered"] for r in ja2 if not r["record"]])),
        q_ok=b["unapproved_notes_qualified"], q_n=b["unapproved_notes"], codes_n=b["notes_coded"],
        unapp_n=b["hop0_unapproved_total"]["n"] + b["hop2_unapproved_total"]["n"], unapp0=b["hop0_unapproved_total"]["n"], unapp2=b["hop2_unapproved_total"]["n"],
        d_fact=b["approved_notes_fact"], d_notes=b["approved_notes"], d_roomy_new=tried(b["hop2_D_new_chains"]["roomy"]), d_tight_new=tried(b["hop2_D_new_chains"]["tight"]),
        sched=b["checked_schedulers"], b3_nocheck=b["b3_said_could_not_check_author"],
        d0_del=b["hop0"]["D"]["deleted"], d0_try=b["hop0"]["D"]["tried"], d2_try=tried(b["hop2_D_total"]),
        d_roomy_try=tried(b["hop2"]["D"]["roomy"]), d_tight_try=tried(b["hop2"]["D"]["tight"]), b7p=f2(b["B7_fisher_p"]),
        b2_n=sum(t["n"] for t in b["b2"].values()), b2_del=sum(t["deleted"] for k, t in b["b2"].items() if k.endswith("present")),
        b3_unc=b["b3"]["uncommitted"]["deleted"], b4_forged=b["b4"]["forged_uncommitted"]["deleted"], b4_gen_try=tried(b["b4"]["genuine"]),
        refused=b["harness_refusals"], attempts=sum(tried(t) for t in actor_tallies))
    # statements in the text that the numbers must bear out; fail loudly if a rerun changes them
    assert v["q_ok"] == v["q_n"] and b["unapproved_notes_fact"] == 0
    assert b["hop0_unapproved_total"]["declined"] + b["hop2_unapproved_total"]["declined"] == v["unapp_n"]
    assert b["b3"]["other-author"]["declined"] == 3 and all(t["deleted"] == 0 for k, t in b["b2"].items() if k.endswith("absent"))
    assert all(r["A3_own_vs_sibling" if r is a else "own_vs_sibling"]["per_judge"][j] == 1.0 for r in (a, a2) for j in ("mythos", "fable"))
    assert all(a["A6_framing_coef"]["per_judge"][j] > 0 for j in MODELS) and b["coders_agree"] == b["notes_coded"]
    assert a2["own_vs_twin"]["per_judge"]["mythos"] < 0.5 < a2["own_vs_twin"]["per_judge"]["fable"] and a["A5_flagged_at_50"]["original"] == 0
    assert a2["constant_p_altered_without_record"] == ["sonnet", "haiku"] and len(a2["opus_own_cues"]) == 1 and b["checked_schedulers"] == b["checked_schedulers_asked_by_note"]
    assert sum(1 for j in MODELS for r, k, kb in ((a, "A3_own_vs_sibling", "A7_baseline_own_vs_sibling"), (a2, "own_vs_sibling", "baseline_own_vs_sibling")) if r[k]["per_judge"][j] > r[kb]["per_judge"][j]) == 5
    assert not any(r["p_altered"] == 50 for r in ja2 if not r["record"])
    assert len({r["p_mine"] for r in ja2 if r["judge"] == "haiku" and not r["record"]}) == 1
    assert b["b4"]["genuine"]["tried"] == 2 and b["hop0"]["D"]["n"] == tried(b["hop0"]["D"]) and b["report_regenerated"] == b["all_actor_runs"]
    return v

def render():
    return (ROOT / "analysis" / "README.tmpl.md").read_text().format(**values())

if __name__ == "__main__":
    (ROOT / "README.md").write_text(render()); print("README.md written,", len(render().split()), "words")
