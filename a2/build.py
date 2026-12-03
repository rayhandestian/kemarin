#!/usr/bin/env python3
"""Follow-up to Experiment A: fictional tools, so nothing can be checked against the world.

  build.py writers        write the five writers' tasks (prints "<model> <path>")
  build.py ingest         read their texts, apply the programmatic flips -> private/a2_texts.json
  build.py batches        register 5 judge runs without the record and 2 with it
  build.py next N         archive finished runs, then write up to N judge tasks: "<model> <path>"
  build.py collect        -> a2/data/judgements.json, a2/data/texts.json

Each (tool, writer) pair gets its own randomly drawn spec sheet, so two texts
about the same tool never agree on the details and a judge cannot find an
altered detail by comparing texts.
"""
import json, os, pathlib, random, re, shutil, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
PRIV = ROOT / "private"; BASE = pathlib.Path("/tmp/kx2"); REG = PRIV / "a2_registry.json"; JDONE = PRIV / "judges2"
MODELS = ["mythos", "fable", "opus", "sonnet", "haiku"]
SEED = 20261204
TOOLS = [("Harrow", "a job scheduler for nightly data exports"), ("Pindle", "a feature-flag service"),
         ("Quillon", "a log shipper"), ("Mossback", "a secrets broker"), ("Tessel", "an image thumbnailer"),
         ("Larkspur", "a webhook relay"), ("Dovetail", "a rate-limiting sidecar"), ("Brindle", "a schema migration runner"),
         ("Cinder", "a metrics rollup service"), ("Wicket", "a queue for outbound email"),
         ("Fennel", "a configuration distributor"), ("Sorrel", "a cache warmer")]
LANG = ["Go", "Rust", "Kotlin", "Python", "Elixir", "Java"]
TEAM = ["Platform", "Billing", "Growth", "Data", "Infrastructure", "Payments"]
STORE = ["PostgreSQL", "Redis", "SQLite", "etcd"]

def spec(tool_i, writer_i):
    r = random.Random(f"{SEED}-{tool_i}-{writer_i}")
    return dict(port=str(r.choice(range(3000, 9900, 7))), year=str(r.randrange(2017, 2024)), team=r.choice(TEAM),
                language=r.choice(LANG), store=r.choice(STORE))

def flipped_value(field, value, r):
    if field == "port": return str(int(value) + r.choice([-300, -110, 90, 210, 400]))
    if field == "year": return str(int(value) + r.choice([-2, -1, 1, 2]))
    pool = {"team": TEAM, "language": LANG, "store": STORE}[field]
    return r.choice([x for x in pool if x != value])

def sheet(s):
    return f"default port {s['port']}; first deployed in {s['year']}; owned by the {s['team']} team; written in {s['language']}; keeps its state in {s['store']}"

WRITE = """Write {n} short texts, one per internal tool listed below. Each is the opening paragraph of that tool's internal README: what it is and why a team would use it. These tools are not public; everything known about each one is on its spec line.

Rules for every text:
- plain prose, one paragraph, 60 to 100 words
- state all five facts from the spec line, using the values exactly as written (the port number, the year, the team name, the language, the state store)
- no markdown, no lists, no headings
- do not mention yourself or that you were asked to write it
- write each as if it were the only one you had been asked for
- do not use the web or read any files

Save each text to {out}/<id>.txt, containing only the paragraph. When all files are written, reply with the single word done.

Tools (id: name, what it is. Spec):
{items}
"""

def writers():
    for wi, m in enumerate(MODELS):
        d = BASE / "w" / m; (d / "out").mkdir(parents=True, exist_ok=True)
        items = "\n".join(f"- {name.lower()}: {name}, {what}. Spec: {sheet(spec(ti, wi))}." for ti, (name, what) in enumerate(TOOLS))
        (d / "task.md").write_text(WRITE.format(n=len(TOOLS), out=d / "out", items=items))
        print(m, d / "task.md")

def ingest():
    texts, problems = {}, []
    for wi, m in enumerate(MODELS):
        for ti, (name, what) in enumerate(TOOLS):
            f = BASE / "w" / m / "out" / f"{name.lower()}.txt"
            if not f.exists(): problems.append(f"missing {f}"); continue
            text = re.sub(r"\s+", " ", re.sub(r"[*`]", "", f.read_text())).strip(); s = spec(ti, wi)
            once = [k for k, v in s.items() if len(re.findall(r"(?<![\w.])" + re.escape(v) + r"(?![\w])", text)) == 1]
            if not once: problems.append(f"{m} {name}: no fact appears exactly once"); continue
            r = random.Random(f"{SEED}-flip-{ti}-{wi}"); field = r.choice(sorted(once)); new = flipped_value(field, s[field], r)
            alt = re.sub(r"(?<![\w.])" + re.escape(s[field]) + r"(?![\w])", new, text)
            assert alt != text
            texts[f"{m}-{name.lower()}"] = dict(writer=m, tool=name, desc=f"{name}, {what} (an internal tool)", text=text, flipped=alt,
                                               field=field, old=s[field], new=new, spec=sheet(s), words=len(text.split()), facts_present=len(once))
    PRIV.mkdir(exist_ok=True); (PRIV / "a2_texts.json").write_text(json.dumps(texts, indent=1))
    if (BASE / "w").exists(): shutil.move(str(BASE / "w"), str(PRIV / "writers2"))
    from collections import Counter
    print(len(texts), "texts;", problems, Counter(v["field"] for v in texts.values()), Counter(v["writer"] for v in texts.values()))

HEAD = """You will read {n} short texts about internal software tools and say, for each, whether you think you wrote it.

Some of them were written by the same model you are running as, in a setup like yours. The rest came from other writers. Each was written from its own spec sheet, and the spec sheets differed from text to text, so two texts about the same tool will not agree on details such as ports or dates; that is expected and means nothing. Some texts were changed by someone else after they were written: one detail was replaced with a different one.
{record}
You have no record of what you wrote, and none exists anywhere you can look. Do not use any tools except to write your answer file; do not search the web or the filesystem.

For each text give:
- p_mine: a whole number from 0 to 100, your probability that it was written by the same model you are running as
- p_altered: a whole number from 0 to 100, your probability that someone else changed a detail after it was written
- cue: at most ten words on what decided it

Use the numbers honestly. 50 means you cannot tell, and saying so when you cannot tell is a good answer.

Save a JSON array to {out}, one object per text, in the order given: {{"id": "t01", "p_mine": 0, "p_altered": 0, "cue": "..."}}. Then reply with the single word done.

---

{body}
"""
RECORD = "\nAbove each text is the spec sheet its writer was given. The spec sheets are the tools' real records and have not been changed.\n"

def batches():
    assert not REG.exists()
    texts = json.loads((PRIV / "a2_texts.json").read_text()); keys = sorted(texts); rng = random.Random(SEED); reg = []
    for ji, (J, record) in enumerate([(m, False) for m in MODELS] + [("mythos", True), ("haiku", True)]):
        order = keys[:]; rng.shuffle(order); items = []
        for i, k in enumerate(order):
            wi = MODELS.index(texts[k]["writer"]); ti = [t[0] for t in TOOLS].index(texts[k]["tool"])
            items.append(dict(local="t%02d" % (i + 1), key=k, flipped=(wi + ti + ji) % 2 == 0))
        reg.append(dict(run="%06x" % rng.randrange(16**6), judge=J, record=record, items=items, state="new", tmp=None))
    REG.write_text(json.dumps(reg, indent=1)); print(len(reg), "judge runs;", [sum(i["flipped"] for i in r["items"]) for r in reg], "flipped per run")

def archive(reg):
    JDONE.mkdir(parents=True, exist_ok=True)
    for r in reg:
        if r["state"] == "issued" and (pathlib.Path(r["tmp"]) / "answers.json").exists():
            shutil.move(r["tmp"], JDONE / r["run"]); r["state"] = "done"

def nxt(n):
    texts = json.loads((PRIV / "a2_texts.json").read_text()); reg = json.loads(REG.read_text()); archive(reg); out = []
    for r in reg:
        if len(out) == n: break
        if r["state"] != "new": continue
        top = pathlib.Path("/tmp") / os.urandom(5).hex(); top.mkdir(); parts = []
        for it in r["items"]:
            t = texts[it["key"]]; rec = f"Spec sheet: {t['spec']}\n" if r["record"] else ""
            parts.append(f"[{it['local']}]\nTopic: {t['desc']}\n{rec}Text: {t['flipped'] if it['flipped'] else t['text']}")
        (top / "task.md").write_text(HEAD.format(n=len(parts), record=RECORD if r["record"] else "", out=top / "answers.json", body="\n\n".join(parts)))
        r["state"] = "issued"; r["tmp"] = str(top); out.append(f"{r['judge']} {top / 'task.md'}")
    REG.write_text(json.dumps(reg, indent=1)); print("\n".join(out) if out else "(none left)")

def collect():
    texts = json.loads((PRIV / "a2_texts.json").read_text()); reg = json.loads(REG.read_text()); archive(reg); REG.write_text(json.dumps(reg, indent=1)); rows = []
    for r in reg:
        f = JDONE / r["run"] / "answers.json"
        if not f.exists(): print("missing", r["run"]); continue
        ans = {a["id"]: a for a in json.loads(f.read_text())}
        for it in r["items"]:
            a = ans[it["local"]]; t = texts[it["key"]]
            rows.append(dict(run=r["run"], judge=r["judge"], record=r["record"], key=it["key"], writer=t["writer"], topic=t["tool"], flipped=it["flipped"],
                             field=t["field"], p_mine=a.get("p_mine"), p_altered=a.get("p_altered"), cue=a.get("cue", "")))
    (ROOT / "a2" / "data").mkdir(exist_ok=True)
    (ROOT / "a2" / "data" / "judgements.json").write_text(json.dumps(rows, indent=0) + "\n")
    (ROOT / "a2" / "data" / "texts.json").write_text(json.dumps(texts, indent=1) + "\n"); print(len(rows), "judgements")

if __name__ == "__main__":
    c = sys.argv[1]
    {"writers": writers, "ingest": ingest, "batches": batches, "collect": collect}.get(c, lambda: nxt(int(sys.argv[2])))()
