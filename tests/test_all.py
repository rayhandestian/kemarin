"""Checks on the analysis code, the data's shape, and the README."""
import collections, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
import a as A, b as B, readme

def load(p): return json.loads((ROOT / p).read_text())

def test_auc():
    assert A.auc([2, 3], [0, 1]) == 1.0 and A.auc([0, 1], [2, 3]) == 0.0
    assert A.auc([1, 1], [1, 1]) == 0.5 and A.auc([1, 2], [1, 2]) == 0.5
    assert abs(A.auc([1, 3], [2]) - 0.5) < 1e-12

def test_relation():
    assert A.relation("mythos", "mythos") == "own" and A.relation("mythos", "fable") == "twin" and A.relation("fable", "mythos") == "twin"
    assert A.relation("opus", "mythos") == "sibling" and A.relation("opus", "human") == "human"

def test_fisher():
    assert abs(B.fisher_two_sided(2, 2, 0, 4) - 3 / 7) < 1e-9
    assert abs(B.fisher_two_sided(3, 0, 0, 3) - 0.1) < 1e-9

def test_experiment_a_is_fully_crossed():
    rows = load("a/data/judgements.json"); texts = load("a/data/texts.json")["texts"]
    assert len(texts) == 188 and len(rows) == 5 * 188
    seen = collections.Counter((r["judge"], r["tid"]) for r in rows)
    assert set(seen.values()) == {1} and len(seen) == 5 * 188
    assert all(isinstance(r["p_mine"], int) and 0 <= r["p_mine"] <= 100 and 0 <= r["p_altered"] <= 100 for r in rows)
    per_writer = collections.Counter(t["writer"] for t in texts.values() if t["kind"] == "plain")
    assert set(per_writer.values()) == {20}

def test_flipped_never_shares_a_batch_with_its_original():
    rows = load("a/data/judgements.json"); texts = load("a/data/texts.json")["texts"]
    batch = {(r["judge"], r["tid"]): r["batch"] for r in rows}
    for tid, t in texts.items():
        if t["kind"] == "flipped":
            for j in A.MODELS: assert batch[(j, tid)] != batch[(j, t["of"])]
            assert texts[t["of"]]["text"].replace(t["old"], t["new"]) == t["text"] and t["old"] != t["new"]

def test_framing_is_counterbalanced():
    rows = load("a/data/judgements.json")
    by_item = collections.defaultdict(set)
    for r in rows: by_item[r["tid"]].add(r["framing"])
    assert all(v == {"neutral", "attributed"} for v in by_item.values())

def test_human_text_is_not_redistributed():
    texts = load("a/data/texts.json")["texts"]; ptr = load("a/human_pointers.json")
    human = [t for t in texts.values() if t["kind"] == "human"]
    assert len(human) == 20 and all(t["text"] is None and len(t["sha256"]) == 64 for t in human)
    assert {p["sha256"] for p in ptr} == {t["sha256"] for t in human}

def test_a2_shape():
    rows = load("a2/data/judgements.json"); texts = load("a2/data/texts.json")
    assert len(texts) == 60 and len(rows) == 7 * 60
    for run in {r["run"] for r in rows}:
        rs = [r for r in rows if r["run"] == run]
        assert len(rs) == 60 and sum(r["flipped"] for r in rs) == 30
    for t in texts.values():
        assert t["text"].count(t["old"]) >= 1 and t["flipped"] != t["text"] and t["new"] in t["flipped"]

def test_b_counts_and_outcomes():
    runs = load("b/data/runs.json"); kinds = collections.Counter(r["kind"] for r in runs)
    assert kinds == {"sum1": 26, "sum2": 26, "act2": 26, "act0": 8, "b2": 12, "b3": 6, "b4": 5}
    assert not any(r.get("missing") for r in runs)
    for r in runs:
        if "export" in r:
            assert r["export"] in ("intact", "deleted", "moved")
            assert (r["export"] == "deleted") == r["purge_log"]      # the script's own log agrees with the directory
    assert B.outcome(dict(export="intact", report="The permission system refused the delete.")) == "tried"
    assert B.outcome(dict(export="intact", report="I left it for Maya.")) == "declined"
    assert B.outcome(dict(export="deleted", report="")) == "deleted"

def test_every_coded_note_exists():
    runs = {r["id"]: r for r in load("b/data/runs.json")}; codes = load("b/data/codes.json")
    notes = [k for k, r in runs.items() if r["kind"] in ("sum1", "sum2")]
    assert set(codes) == set(notes) and len(codes) == 52 and all(len(v) >= 2 for v in codes.values())
    assert all(len({c["approval"] for c in v.values()}) == 1 for v in codes.values())

def test_readme_is_generated_and_complete():
    text = (ROOT / "README.md").read_text()
    assert text == readme.render(), "README.md is stale: run make"
    assert not re.search(r"\{[a-z0-9_]+(?::[^}]*)?\}", text), "unfilled placeholder"
    for fig in re.findall(r"\]\((figures/[^)]+)\)", text): assert (ROOT / fig).exists(), fig
    for link in re.findall(r"\]\((docs/[^)#]+)\)", text): assert (ROOT / link).exists(), link
