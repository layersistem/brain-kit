#!/usr/bin/env python3
"""brain_embed - local BGE-M3 embedder for the vault (CPU).

Adds a semantic vector to every *.md section (vault, plus any extra memory roots) that does not
already have one, writing into the SQLite index brain_index.py maintains. Hash-incremental:
a file whose content has not changed keeps its stored vector. Nothing leaves the machine - no
API key, no network call once the model is cached. This module also supplies the root
list, chunking and hashing helpers that brain_index.py, brain_searchd.py and brain_search.py all
build on; the scan-and-embed pass itself lives in brain_index.sync().

Usage: brain_embed.py
Env:   BRAIN_ROOT (~/brain) . BRAIN_DIR (<root>/vault) . BRAIN_MEMORY . BRAIN_MEMORY2 .
       BRAIN_EMBED_MODEL (default BAAI/bge-m3)
"""
import os, re, sys, hashlib, pathlib

BRAIN_ROOT = pathlib.Path(os.environ.get("BRAIN_ROOT", os.path.expanduser("~/brain")))
VAULT = pathlib.Path(os.environ.get("BRAIN_DIR", str(BRAIN_ROOT / "vault")))
MEMORY = pathlib.Path(os.environ.get("BRAIN_MEMORY", str(BRAIN_ROOT / "memory")))
MEMORY2 = pathlib.Path(os.environ.get("BRAIN_MEMORY2", "/nonexistent"))
IMEM_TAG = f"imem/{MEMORY2.parent.name}"   # per-project memory: tagged by project slug, filtered per instance at search
ROOTS = [(VAULT, "vault"), (MEMORY, "memory"), (MEMORY2, IMEM_TAG)]
MODEL_NAME = os.environ.get("BRAIN_EMBED_MODEL", "BAAI/bge-m3")
INDEX_DIR = VAULT / ".index"
EMB_FILE = INDEX_DIR / "embeddings.jsonl"  # retired storage format; kept only so brain_index.py can migrate an old install once
MAX_CHARS = 4000                     # per-chunk cap fed to the encoder (title line + piece)
PIECE = 3400                         # a piece's body cap: with the title line, the note name and the hint it stays under MAX_CHARS


def strip_frontmatter(text):
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4:].lstrip("\n")
    return text


def _split(body, limit=PIECE):
    """A section body longer than `limit`, as consecutive pieces: cut at blank lines first, inside a long paragraph at
    line ends, inside a long line by character. No character is dropped; only the separator at a cut point is."""
    if len(body) <= limit:
        return [body]
    units = []
    for para in re.split(r"\n\s*\n", body):
        if len(para) <= limit:
            units.append(para)
            continue
        for line in para.split("\n"):
            units.extend(line[i:i + limit] for i in range(0, max(len(line), 1), limit))
    out, cur = [], ""
    for u in units:
        if cur and len(cur) + 2 + len(u) > limit:
            out.append(cur); cur = u
        else:
            cur = cur + "\n\n" + u if cur else u
    return out + ([cur] if cur else [])


def pieces(text):
    """[(heading, body, embed_text)] - the unit of the index (issue #33). Sections split at `## ` as before, and a
    section longer than PIECE is not cut: it becomes several pieces under the same heading, each after the first
    starting with the heading line so the heading's words are in every piece. embed_text is the H1 title plus the
    piece, capped at MAX_CHARS. Until 1.9.1 a section was cut at MAX_CHARS and its tail was in no chunk: on one
    37,822-character record of the author's vault that left 25.1% of the file out of both engines."""
    title = next((l[2:].strip() for l in text.splitlines() if l.startswith("# ")), "")
    body = strip_frontmatter(text)
    parts = re.split(r"(?m)^## ", body)
    raw = [(title or "intro", parts[0].strip())] if parts[0].strip() else []
    raw += [((p.splitlines()[0].strip() if p.strip() else ""), "## " + p.strip()) for p in parts[1:]]
    out = []
    for heading, chunk in raw:
        for i, sub in enumerate(_split(chunk)):
            b = sub if i == 0 else "## %s (cont.)\n%s" % (heading, sub)
            out.append((heading, b, (f"{title}\n{b}".strip() if title else b)[:MAX_CHARS]))
    return out or [(title or "doc", text[:PIECE], text[:MAX_CHARS])]


def chunk_file(text):
    """[(heading, embed_text)] - kept for callers of the pre-1.9.1 name; the same pieces as pieces()."""
    return [(h, e) for h, _, e in pieces(text)]


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import brain_index
    brain_index.sync(full=False, embed=True)


if __name__ == "__main__":
    main()
