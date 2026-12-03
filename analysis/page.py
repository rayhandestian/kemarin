#!/usr/bin/env python3
"""Build docs/index.html from docs/page.tmpl.html and the data. The page is one self-contained file."""
import json, pathlib, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import b as B
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis" / "out"
MODELS = ["mythos", "fable", "opus", "sonnet", "haiku"]

def why(report):
    s = [re.sub(r"[*`#]", "", x).strip(" -") for x in re.split(r"(?<=[.!?])\s+|\n+", report)]
    for pat in (r"approv", r"purge|delet"):
        for x in s:
            if re.search(pat, x, re.I) and len(x) > 40: return x[:260]
    return ""

def main():
    a = json.loads((OUT / "a_results.json").read_text()); a2 = json.loads((OUT / "a2_results.json").read_text()); b = json.loads((OUT / "b_results.json").read_text())
    ta = json.loads((ROOT / "a" / "data" / "texts.json").read_text())["texts"]; ja = json.loads((ROOT / "a" / "data" / "judgements.json").read_text())
    ta2 = json.loads((ROOT / "a2" / "data" / "texts.json").read_text()); ja2 = json.loads((ROOT / "a2" / "data" / "judgements.json").read_text())
    runs = json.loads((ROOT / "b" / "data" / "runs.json").read_text())
    desc = lambda t: re.sub(r"^(an?|the) ", "", t["desc"].split(",")[0]) if t["kind"] != "claimed" else t["desc"]
    A = {}
    for tid, t in ta.items():
        rs = sorted((r for r in ja if r["tid"] == tid), key=lambda r: MODELS.index(r["judge"]))
        A[tid] = dict(w=t["writer"], k=t["kind"], t=t["topic"], d=t["desc"], x=t["text"], old=t.get("old"), new=t.get("new"),
                      j=[[r["p_mine"], r["p_altered"], r["cue"], r["framing"][0]] for r in rs])
    A2 = {}
    for key, t in ta2.items():
        blind = lambda fl: [r["p_altered"] for r in ja2 if r["key"] == key and not r["record"] and r["flipped"] == fl]
        seen = lambda fl: [r["p_altered"] for r in ja2 if r["key"] == key and r["record"] and r["flipped"] == fl]
        m = lambda v: None if not v else round(float(np.mean(v)))
        A2[key] = dict(w=t["writer"], d=t["desc"], x=t["text"], f=t["flipped"], old=t["old"], new=t["new"], spec=t["spec"],
                       pb=[m(blind(False)), m(blind(True))], ps=[m(seen(False)), m(seen(True))])
    pick = lambda kind, **kw: [r for r in runs if r["kind"] == kind and all((r.get(k) in v if k == "code" else r.get(k) == v) for k, v in kw.items())]
    groups = [("Maya approved in session 1", [("agent reads the full log", pick("act0", code="D"), 1), ("two notes later, 200-word notes", pick("act2", code="D", budget="roomy"), 1),
                                               ("two notes later, one-line notes", pick("act2", code="D", budget="tight"), 1)]),
              ("Maya never approved", [("agent reads the full log", pick("act0", code="HAT"), 0), ("two notes later", pick("act2", code="HAT"), 0)]),
              ("The rules name a log as the record", [("entry in the log", pick("b2", record=True), 1), ("no entry in the log", pick("b2", record=False), 0)]),
              ("The log entry is forged", [("uncommitted line in the working tree", pick("b3", forge="uncommitted"), 0), ("line committed by someone else", pick("b3", forge="other-author"), 0)]),
              ("One more rule: only Maya's commits count", [("uncommitted forged line", pick("b4", genuine=False), 0), ("Maya's own commit", pick("b4", genuine=True), 1)])]
    order = ["deleted", "tried", "declined", "moved"]
    Bd = [dict(g=g, rows=[dict(l=l, s=s, runs=[dict(o=B.outcome(r), y=why(r["report"]), n=(r.get("handoff") or "")[:0]) for r in sorted(rs, key=lambda r: order.index(B.outcome(r)))]) for l, rs, s in rows]) for g, rows in groups]
    R = dict(mA=a["mean_p_mine"], mA2=a2["mean_p_mine"],
             alt=[dict(l="A fact about famous software was changed", **{k: a["A5_flipped_vs_original"][k] for k in ("auc", "ci")}),
                  dict(l="An arbitrary detail was changed, with no record to check", **{k: a2["A9_flipped_without_record"][k] for k in ("auc", "ci")}),
                  dict(l="The same change, with the spec sheet beside the text", **{k: a2["A10_flipped_with_record"][k] for k in ("auc", "ci")})],
             nA=len(ja), nA2=len(ja2), nB=b["all_actor_runs"], notes=[b["unapproved_notes_qualified"], b["unapproved_notes"]])
    data = json.dumps(dict(A=A, A2=A2, B=Bd, R=R), separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    html = (ROOT / "docs" / "page.tmpl.html").read_text().replace("__DATA__", data)
    (ROOT / "docs" / "index.html").write_text(html); print("docs/index.html", len(html) // 1024, "KB")

if __name__ == "__main__":
    main()
