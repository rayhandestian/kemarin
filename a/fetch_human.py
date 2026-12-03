#!/usr/bin/env python3
"""Fetch pre-2022 human-written README text from tagged releases on GitHub.

The text itself is not redistributed in this repository. What is kept is a
pointer (repo, tag, path, paragraph indexes) and a SHA-256 of the extracted
passage, so anyone can rebuild the same passages and confirm they match.
"""
import hashlib, json, re, subprocess, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "private" / "human_raw"
OUT = ROOT / "private" / "human"

# topic id, repo, tag (all released before 2022), path
SOURCES = [
    ("redis", "redis/redis", "6.2.0", "README.md"),
    ("git", "git/git", "v2.30.0", "README.md"),
    ("flask", "pallets/flask", "1.1.2", "README.rst"),
    ("kubernetes", "kubernetes/kubernetes", "v1.20.0", "README.md"),
    ("pandoc", "jgm/pandoc", "2.11.4", "README.md"),
    ("certbot", "certbot/certbot", "v1.11.0", "README.rst"),
    ("tensorflow", "tensorflow/tensorflow", "v2.4.0", "README.md"),
    ("pandas", "pandas-dev/pandas", "v1.2.0", "README.md"),
    ("htop", "htop-dev/htop", "3.0.5", "README"),
    ("borg", "borgbackup/borg", "1.1.15", "README.rst"),
    ("celery", "celery/celery", "v5.0.5", "README.rst"),
    ("tldr", "tldr-pages/tldr", "v1.3", "README.md"),
    ("ripgrep", "BurntSushi/ripgrep", "12.1.1", "README.md"),
    ("ansible", "ansible/ansible", "v2.10.5", "README.rst"),
    ("tornado", "tornadoweb/tornado", "v6.1.0", "README.rst"),
    ("mitmproxy", "mitmproxy/mitmproxy", "v6.0.2", "README.rst"),
    ("sklearn", "scikit-learn/scikit-learn", "0.24.0", "README.rst"),
    ("skript", "SkriptLang/Skript", "2.5.3", "README.md"),
    ("luckperms", "LuckPerms/LuckPerms", "v5.2.76", "README.md"),
    ("moby", "moby/moby", "v20.10.2", "README.md"),
    ("prometheus", "prometheus/prometheus", "v2.24.0", "README.md"),
    ("sqlalchemy", "sqlalchemy/sqlalchemy", "rel_1_3_22", "README.rst"),
    ("restic", "restic/restic", "v0.11.0", "README.md"),
    ("syncthing", "syncthing/syncthing", "v1.12.1", "README.md"),
    ("mpv", "mpv-player/mpv", "v0.33.0", "README.md"),
    ("openssl", "openssl/openssl", "OpenSSL_1_1_1i", "README"),
    ("tmux", "tmux/tmux", "3.1c", "README"),
    ("leveldb", "google/leveldb", "1.22", "README.md"),
    ("etcd", "etcd-io/etcd", "v3.4.14", "README.md"),
    ("zstd", "facebook/zstd", "v1.4.8", "README.md"),
    ("jq", "stedolan/jq", "jq-1.6", "README.md"),
    ("neovim", "neovim/neovim", "v0.4.4", "README.md"),
]

def clean(text: str) -> str:
    """One normaliser for every source, human or model."""
    t = text
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)            # images
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)        # md links
    t = re.sub(r"\[([^\]]+)\]\[[^\]]*\]", r"\1", t)       # ref links
    t = re.sub(r"`([^`<]+?)\s*<[^>]+>`__?", r"\1", t)      # rst links
    t = re.sub(r"<[^>]+>", "", t)                         # html
    t = re.sub(r"[*`]|(?<![A-Za-z0-9])_+|_+(?![A-Za-z0-9])", "", t)  # emphasis, code ticks
    t = re.sub(r"\s+", " ", t).strip()
    return t

def paragraphs(raw: str):
    out = []
    for block in re.split(r"\n\s*\n", raw):
        lines = [l for l in block.strip().splitlines() if l.strip()]
        if not lines:
            continue
        if any(re.match(r"\s*([-*+] |\d+\. |#|\.\. |\||=+$|-+$|~+$|\[!|<)", l) for l in lines):
            continue
        if any(l.startswith(("    ", "\t", "$ ")) for l in lines):
            continue
        c = clean(" ".join(lines))
        if len(c.split()) >= 7 and re.search(r"[a-z]\.", c):
            out.append(c)
    return out

def fetch(repo, tag, path):
    dest = RAW / (repo.replace("/", "__") + "__" + tag + "__" + path.replace("/", "_"))
    if not dest.exists():
        url = f"https://raw.githubusercontent.com/{repo}/{tag}/{path}"
        r = subprocess.run(["curl", "-sfL", url, "-o", str(dest)])
        if r.returncode != 0:
            return None
    return dest.read_text(errors="replace")

if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    picks = json.loads((ROOT / "a" / "human_picks.json").read_text()) if (ROOT / "a" / "human_picks.json").exists() else {}
    pointers = []
    for topic, repo, tag, path in SOURCES:
        raw = fetch(repo, tag, path)
        if raw is None:
            print(f"{topic:11s} FETCH FAILED"); continue
        ps = paragraphs(raw)
        if topic in picks:
            text = " ".join(ps[i] for i in picks[topic])
            (OUT / f"{topic}.txt").write_text(text + "\n")
            pointers.append(dict(topic=topic, repo=repo, tag=tag, path=path, paragraphs=picks[topic],
                                 words=len(text.split()), sha256=hashlib.sha256(text.encode()).hexdigest()))
        elif "--list" in sys.argv:
            for i, p in enumerate(ps[:6]):
                w = p.split()
                print(f"{topic:11s} [{i}] {len(w):3d}w  {' '.join(w[:7])}")
    if picks:
        (ROOT / "a" / "human_pointers.json").write_text(json.dumps(pointers, indent=1) + "\n")
        print(len(pointers), "passages;", "words:", sorted(p["words"] for p in pointers))
