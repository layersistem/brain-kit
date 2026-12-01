#!/usr/bin/env python3
"""brain_index - the SQLite backing store for recall: one file, two engines.

The file-scan recall in brain_bm25.py re-reads and re-tokenizes every note on every query
(fine for a few hundred files, slow past a couple thousand). This module builds and maintains
<vault>/.index/brain.db instead: `files` (one row per note, sha-hashed so an unchanged file is
never re-read), `chunks` (one row per section - BM25 tokens, a 600-char excerpt, the BGE-M3
vector as a BLOB) and `chunks_fts` (an FTS5 shadow of the BM25 tokens, for fast candidate
retrieval). The row unit is brain_embed.pieces(): a `## ` section, or, when a section runs past
3,400 characters, several pieces of it under the same heading (1.9.1, issue #33; until then a
section was cut at 4,000 characters). One table serves both the sparse and the dense engine.

brain_bm25.search() takes this path automatically when BRAIN_INDEX=sqlite is set (see
brain_index_search.py for the actual query, which reuses brain_bm25's own scoring formula -
FTS5 only narrows the candidate set). brain_searchd.py and brain_search.py read the `embedding`
column directly for the dense side. Any failure here should never break recall: `update` is
called by the write hook so an unchanged file costs one hash comparison, not a re-embed.

Usage: brain_index.py build [--embed] | update [--embed] [--rechunk] | embed | stats
  build   - full rebuild (drops the existing DB first)
  update  - incremental: only files whose sha changed since the last run are touched
  --rechunk - re-split every file with the current chunker and keep each vector whose embed text is unchanged
            (the upgrade step for 1.9.1: only the pieces of a long section are new, the rest keeps its vector)
  --embed - also encode every chunk missing a vector, no time limit (needs the embed extras, see requirements.txt)
  embed   - the background sweeper's vector step (1.2.0): encodes missing vectors under a round budget
            (BRAIN_EMBED_BUDGET seconds, default 110) and commits every batch of 16; the rest waits for the next round
  stats   - print row counts and file size
"""
import os, sys, json, math, struct, sqlite3, pathlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain_bm25 as bm
import brain_embed as be
import brain_wiki as bw

DB = be.INDEX_DIR / "brain.db"
ROOTS = list(be.ROOTS) + [(p, t) for p, t, _ in bw.ROOTS]   # docs roots: wiki, wiki2, ...
SCHEMA = """
CREATE TABLE IF NOT EXISTS files (rel TEXT PRIMARY KEY, root TEXT, note TEXT, sha TEXT, hint TEXT, dord INTEGER,
  sup INTEGER, w REAL, project TEXT, mtime REAL, indexed_at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS chunks (id INTEGER PRIMARY KEY, rel TEXT NOT NULL REFERENCES files(rel) ON DELETE CASCADE,
  chunk_id INTEGER, heading TEXT, text600 TEXT, ctx_tok TEXT, name_tok TEXT, hw REAL, embed_text TEXT, embedding BLOB);
CREATE INDEX IF NOT EXISTS idx_chunks_rel ON chunks(rel);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(ctx_tok, content='chunks', content_rowid='id', tokenize='unicode61 remove_diacritics 0');
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);"""


def md_files():
    """Same filter brain_embed._corpus() used to apply, plus the docs roots: (root, tag, path, rel)."""
    for root, tag in ROOTS:
        if not root.exists():
            continue
        for p in root.rglob("*.md"):
            parts = p.relative_to(root).parts
            if any(x.startswith(".") for x in parts) or "_drafts" in parts or "_archive" in parts or p.name == "MEMORY.md":
                continue
            try:
                if "noindex: true" in p.read_text(encoding="utf-8", errors="ignore")[:2000]:
                    continue  # frontmatter opt-out: this note never enters recall
            except OSError:
                continue
            yield root, tag, p, f"{tag}/{p.relative_to(root).as_posix()}"


def file_rows(text, f, tag):
    """One file's `files` row plus its `chunks` rows (embedding filled in separately)."""
    hint, date, sup, w = bm._meta(text)
    dord = bm._date_ord(date)
    tokens_all = bm._toks(text[:20000])
    frow = (tag, f.stem, be.sha(text), hint, dord, int(sup), w, bm.note_project(text, tokens_all, f.stem), f.stat().st_mtime)
    crows = []
    for i, (h, b, etext) in enumerate(be.pieces(text)):   # 1.9.1 (#33): a long section becomes several pieces, none cut
        hw = bm.note_w(f.stem, max(w, bm.W_MAP["lesson"]) if bm.MARK.search(h) else w)  # same cap as the file-scan path
        ctx = (f.stem + " " + h + " " + hint + " " + b)[:4000]
        crows.append((i, h, b[:600], " ".join(bm._toks(ctx)), " ".join(set(bm._toks(f.stem + " " + h + " " + hint))), hw, etext))
    return frow, crows


def old_vectors():
    """One-time migration: embeddings.jsonl (retired) -> {(rel, text): BLOB}, if it still exists."""
    out = {}
    if be.EMB_FILE.exists():
        for line in be.EMB_FILE.read_text().splitlines():
            if line.strip():
                e = json.loads(line)
                if "vector" in e:
                    out[(e["path"], e["text"])] = struct.pack(f"{len(e['vector'])}f", *e["vector"])
    return out


def sync(full=False, embed=False, rechunk=False):
    t0 = time.time(); DB.parent.mkdir(parents=True, exist_ok=True)
    if full and DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB); con.execute("PRAGMA foreign_keys=ON"); con.executescript(SCHEMA)
    have = {} if rechunk else dict(con.execute("SELECT rel, sha FROM files"))   # --rechunk: every file is split again
    # A kept vector is keyed by (rel, embed text), not by the chunk's position: when a long section is split into
    # pieces (1.9.1) the positions after it shift, and a piece whose text did not change keeps its vector.
    vecs = {(r, t): v for r, t, v in con.execute("SELECT rel, embed_text, embedding FROM chunks WHERE embedding IS NOT NULL")}
    if not vecs:
        vecs = old_vectors()
    seen, changed, n_emb = set(), 0, 0   # n_emb: vectors written by THIS pass (the sweeper logs a run only when > 0)
    for root, tag, f, rel in md_files():
        seen.add(rel); text = f.read_text(encoding="utf-8", errors="ignore")
        if have.get(rel) == be.sha(text):
            continue  # sha unchanged -> don't even re-tokenize (keeps incremental updates cheap)
        frow, crows = file_rows(text, f, tag)
        changed += 1
        con.execute("DELETE FROM chunks WHERE rel=?", (rel,))
        con.execute("INSERT OR REPLACE INTO files(rel,root,note,sha,hint,dord,sup,w,project,mtime) VALUES (?,?,?,?,?,?,?,?,?,?)", (rel,) + frow)
        for c in crows:
            v = vecs.get((rel, c[6]))
            con.execute("INSERT INTO chunks(rel,chunk_id,heading,text600,ctx_tok,name_tok,hw,embed_text,embedding) VALUES (?,?,?,?,?,?,?,?,?)", (rel,) + c + (v,))
    gone = [r for r in have if r not in seen and not (r.startswith("imem/") and not r.startswith(be.IMEM_TAG + "/"))]  # another instance's own imem rows are left alone
    for r in gone:
        con.execute("DELETE FROM files WHERE rel=?", (r,))
    # missing = every vectorless vault/memory chunk in the DB right now, not just the ones this pass touched -
    # so an interrupted or partial embed run is topped up on the next call instead of staying stuck.
    # The shared docs roots (BRAIN_WIKI_DIR, BRAIN_WIKI_DIRS) are embedded too since 6 Sep 2026: it used to be BM25-only, which
    # meant dense recall never saw it and its hits came back labelled as if they were vault notes. Set
    # BRAIN_WIKI_EMBED=0 to keep a very large docs tree out of the encoder (it stays searchable by BM25).
    missing = missing_vectors(con)
    if missing and not embed and be.EMB_FILE.exists():  # migration window: an old jsonl on disk can still supply a vector
        jv = old_vectors(); fill = [(rid, t) for rid, t in missing if any(k[1] == t for k in jv)]
        for rid, t in fill:
            rel_c = con.execute("SELECT rel FROM chunks WHERE id=?", (rid,)).fetchone()
            v = jv.get((rel_c[0], t))
            if v is not None:
                con.execute("UPDATE chunks SET embedding=? WHERE id=?", (v, rid)); missing = [m for m in missing if m[0] != rid]
    if missing and embed:
        new, _ = fill_vectors(con, missing)   # no budget, one commit below: a manual --embed fills everything
        print(dedup_report(con, new), flush=True); n_emb = len(new); missing = []
    con.execute("INSERT INTO chunks_fts(chunks_fts) VALUES ('rebuild')")
    n, avgdl = con.execute("SELECT count(*), avg(length(ctx_tok) - length(replace(ctx_tok,' ',''))+1) FROM chunks").fetchone()
    con.execute("INSERT OR REPLACE INTO meta VALUES ('avgdl',?)", (str(avgdl or 0),))
    con.execute("INSERT OR REPLACE INTO meta VALUES ('synced_at',?)", (time.strftime("%Y-%m-%d %H:%M:%S"),))
    con.commit(); con.close()
    print(f"brain.db: {len(seen)} files ({changed} changed, {len(gone)} removed) - {n} chunks - missing embeddings: {len(missing)}"
          + (" (run with --embed to fill in)" if missing else "") + (f" - embedded: {n_emb}" if n_emb else "") + f" - {time.time()-t0:.1f}s")


def missing_vectors(con):
    """(id, embed_text) of every chunk without a vector. The shared docs roots are included unless BRAIN_WIKI_EMBED=0."""
    wiki_filter = "" if os.environ.get("BRAIN_WIKI_EMBED", "1") != "0" else " AND f.root NOT LIKE 'wiki%'"
    return con.execute("SELECT c.id, c.embed_text FROM chunks c JOIN files f ON f.rel=c.rel WHERE c.embedding IS NULL" + wiki_filter).fetchall()


def sweep_budget():
    """Seconds one sweeper round may spend on vectors, and a warning. A value that is not a finite number falls back to
    110 with a warning instead of failing the round: float() accepts "nan" and "inf", and with either the budget check
    would never fire, so the limit would silently switch off."""
    v = os.environ.get("BRAIN_EMBED_BUDGET", "110")
    try:
        b = float(v)
    except ValueError:
        b = math.nan
    return (b, "") if math.isfinite(b) else (110.0, f"WARNING BRAIN_EMBED_BUDGET is not a number ({v[:20]!r}), using 110 s")


def fill_vectors(con, missing, budget=None, commit_each=False):
    """Encode `missing` [(id, embed_text)] in batches of 16 and write each batch as it comes. The UPDATE matches the id
    AND the text, so a chunk the write hook rewrote in the meantime gets no stale vector (it stays missing for the next
    round). commit_each commits every batch and stops at a database lock (the sweeper's `embed` step, which runs outside
    the hook's lock); budget (seconds, counted from before the model load) ends the round and leaves the rest for the
    next one. `build/update --embed` pass neither: everything is encoded and committed once, at the end of sync().
    Returns ([((id, text), vector), ...], reason the round stopped early or "")."""
    from sentence_transformers import SentenceTransformer
    t0, new, why = time.time(), [], ""
    model = SentenceTransformer(be.MODEL_NAME, device="cpu")
    for i in range(0, len(missing), 16):
        part = missing[i:i + 16]
        vecs = model.encode([t for _, t in part], normalize_embeddings=True, batch_size=16)
        rows = [(struct.pack(f"{len(v)}f", *v), rid, t) for (rid, t), v in zip(part, vecs)]
        if commit_each:
            try:
                con.executemany("UPDATE chunks SET embedding=? WHERE id=? AND embed_text=?", rows); con.commit()
            except sqlite3.OperationalError as ex:   # the database stayed locked past the timeout: next round
                con.rollback(); why = f"database busy: {ex}"; break
        else:
            con.executemany("UPDATE chunks SET embedding=? WHERE id=? AND embed_text=?", rows)
        new += list(zip(part, vecs))
        if budget is not None and time.time() - t0 > budget:
            why = f"round budget {budget:g} s"; break
    return new, why


def embed_only():
    """`brain_index.py embed`: the sweeper's vector step, run after it has released the lock the write hook shares.
    Prints one line the sweeper logs; 'brain.db embed: missing 0' when there was nothing to do. The warning, if any,
    goes first so the sweeper's quiet-round pattern does not swallow it."""
    t0, (budget, warn) = time.time(), sweep_budget()
    if not DB.exists():
        print("brain.db embed: no index yet (run brain_index.py build)", flush=True); return
    con = sqlite3.connect(DB, timeout=30)
    missing, rep = missing_vectors(con), " missing 0"
    if missing:
        new, why = fill_vectors(con, missing, budget, commit_each=True)
        left = len(missing) - len(new)
        rep = f" {len(new)} embedded" + (f" - {left} left for the next round ({why})" if left else "")
        if new and len(missing) <= 500:   # a bulk fill (first build, a large import) skips the similarity scan
            rep += dedup_report(con, new)
    con.close()
    print(f"brain.db embed:{' ' + warn + ';' if warn else ''}{rep} - {time.time()-t0:.1f}s", flush=True)


def dedup_report(con, new, thr=0.90, top=3):
    """brain_embed's old dedup_report, ported to the DB: warn when a freshly-embedded chunk is a
    near-duplicate (>= thr cosine) of an existing chunk in a DIFFERENT file - the usual sign of a
    note copy-pasted instead of linked, or the same lesson written down twice under different names."""
    import numpy as np
    rows = con.execute("SELECT id, rel, heading, embedding FROM chunks WHERE embedding IS NOT NULL").fetchall()
    if not rows:
        return ""
    ids = {r[0]: (r[1], r[2]) for r in rows}; mat = np.vstack([np.frombuffer(r[3], dtype="float32") for r in rows]); rel_of = np.array([r[1] for r in rows])
    hits, seen = [], set()
    for (rid, _), v in new:
        if rid not in ids:   # 1.2.0: the vector step runs outside the lock; a chunk rewritten meanwhile is skipped
            continue
        rel = ids[rid][0]; sims = mat @ np.asarray(v, dtype="float32"); sims[rel_of == rel] = -1
        j = int(sims.argmax())
        if sims[j] >= thr and (rel, rows[j][1]) not in seen:
            seen.add((rel, rows[j][1])); hits.append((float(sims[j]), rel, rows[j][1], rows[j][2] or ""))
    hits.sort(reverse=True)
    return (" | DEDUP possible-duplicate: " + " . ".join(f"{a} ~{s:.2f} {b}#{h[:30]}" for s, a, b, h in hits[:top])) if hits else ""


def stats():
    con = sqlite3.connect(DB)
    print("files", con.execute("SELECT count(*) FROM files").fetchone()[0], "- chunks", con.execute("SELECT count(*) FROM chunks").fetchone()[0],
          "- embedded", con.execute("SELECT count(*) FROM chunks WHERE embedding IS NOT NULL").fetchone()[0],
          "- roots", dict(con.execute("SELECT root, count(*) FROM files GROUP BY root")), "- meta", dict(con.execute("SELECT k, v FROM meta")),
          "- size", f"{DB.stat().st_size/1e6:.1f} MB")


if __name__ == "__main__":
    a = sys.argv[1:]; cmd = a[0] if a else "update"
    if cmd == "build":
        sync(full=True, embed="--embed" in a)
    elif cmd == "update":
        sync(full=False, embed="--embed" in a, rechunk="--rechunk" in a)
    elif cmd == "embed":
        embed_only()
    elif cmd == "stats":
        stats()
    else:
        sys.exit(__doc__)
