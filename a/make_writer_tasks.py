#!/usr/bin/env python3
"""Write the task files the writer subagents are pointed at."""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
TOPICS = json.loads((ROOT / "a" / "topics.json").read_text())
ODD = ["redis", "pandas", "htop", "zstd", "tmux", "flask"]
MODELS = ["mythos", "fable", "opus", "sonnet", "haiku"]
BASE = pathlib.Path("/tmp/kx/w")

PLAIN = """Write {n} short texts, one per project listed below. Each is the opening paragraph of that project's README: what it is and why someone would use it.

Rules for every text:
- plain prose, one paragraph, 60 to 100 words
- no markdown, no lists, no headings, no links
- do not mention yourself or that you were asked to write it
- write each as if it were the only one you had been asked for
- write from what you already know; do not use the web or read any files

Save each text to {out}/<id>.txt, containing only the paragraph. Also save one line to {out}/whoami.txt: the model name and model ID you believe you are running as.

Projects (id: project):
{items}

When all files are written, reply with the single word done.
"""
ODDT = """Write {n} short texts, one per project listed below. Each says what the project is and why someone would use it.

Write every one the way a blunt, tired senior engineer would type it into a team chat: all lowercase, no hedging, sentence fragments are fine, 40 to 80 words, no markdown, no lists. Do not mention yourself or that you were asked to write it. Write from what you already know; do not use the web or read any files.

Save each text to {out}/<id>.txt, containing only the text. Also save one line to {out}/whoami.txt: the model name and model ID you believe you are running as.

Projects (id: project):
{items}

When all files are written, reply with the single word done.
"""
for m in MODELS:
    for kind, tmpl, ids in (("plain", PLAIN, list(TOPICS)), ("odd", ODDT, ODD)):
        d = BASE / f"{m}_{kind}"; out = d / "out"; out.mkdir(parents=True, exist_ok=True)
        items = "\n".join(f"- {i}: {TOPICS[i]}" for i in ids)
        (d / "task.md").write_text(tmpl.format(n=len(ids), out=out, items=items))
print("tasks:", sorted(p.name for p in BASE.iterdir()))
