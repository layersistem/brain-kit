#!/usr/bin/env python3
"""brain_searchd - warm BGE-M3 dense-recall daemon (the dense half of hybrid recall).

HTTP 127.0.0.1:8799   GET /search?q=<text>&k=5&scope=<project-slug>   GET /health   GET /count?name=<note basename>
Source: <vault>/.index/brain.db, the SQLite index brain_index.py maintains (`chunks.embedding`,
kept fresh by the embed hook). Reloads automatically when the file's mtime changes - a plain
read-only connection, so there is no half-written-line failure mode to guard against. Cosine
only - no reranker (measured: slower and worse on this corpus). CPU on purpose: the model stays
resident at ~2-3 GB and a warm query takes ~80 ms.
Scope: `vault/` and `memory/` entries are visible to everyone; `imem/<slug>/` (per-project memory)
only to the instance whose slug matches. If the daemon is down, brain_recall.py falls back to BM25.
/count (23 Sep 2026): the usage counter's remote path. A session on a second machine that reads the vault
over a network share sets BRAIN_RECALL_REMOTE=1 and its Read hook calls this instead of writing
recall_counts.json itself - one writer for that file, on the machine that owns the vault
(scripts/brain_usage_count.py, bump()). Name only; no path, no content.

Env:  BRAIN_ROOT (~/brain) . BRAIN_DIR (<root>/vault) . BRAIN_EMBED_MODEL (BAAI/bge-m3) . BRAIN_SEARCHD_PORT (8799)
      BRAIN_EMB_MAX_TOKENS (192) / BRAIN_Q_MAX_CHARS (1500) - query length caps, see the note below
      BRAIN_WIKI_SCOPE_RX / _RXS - docs-root visibility per session (scripts/brain_wiki.py)
Run:  <venv>/bin/python scripts/brain_searchd.py   (launchd / systemd unit: see docs/DENSE_RECALL.md)"""
import os, json, time, pathlib, sqlite3, threading, urllib.parse, warnings
from http.server import BaseHTTPRequestHandler, HTTPServer
warnings.filterwarnings("ignore")
import numpy as np
np.seterr(all="ignore")
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import brain_wiki as bw
import brain_usage_count as buc   # /count: the usage counter's single-writer endpoint
try:
    from brain_bm25 import SUP_W  # the superseded penalty, one value for both engines (issue #35)
except Exception:
    SUP_W = 0.5

BRAIN_ROOT = pathlib.Path(os.environ.get("BRAIN_ROOT", os.path.expanduser("~/brain")))
VAULT = pathlib.Path(os.environ.get("BRAIN_DIR", str(BRAIN_ROOT / "vault")))
EMB_FILE = VAULT / ".index" / "brain.db"
EMB_MODEL = os.environ.get("BRAIN_EMBED_MODEL", "BAAI/bge-m3")
# Query length caps (23 Sep 2026). CPU encode time is linear in query length and the model's own default
# window is 8192 tokens, so nothing stopped a pasted document from being encoded in full: measured on an
# idle 24-core box, 20 words 0.38 s, 100 words 1.08 s, 300 words 2.8 s, 800 words 10.3 s, 2000 words 30 s.
# Two things break at once. The client gives up after its short timeout and loses the dense half; and this
# server is single-threaded, so the encode it abandoned keeps running and every other session's query waits
# behind it. With the caps in place all five lengths answer in 0.35-0.73 s. A query is a question, not a
# document: 192 tokens is roughly 130 words, and the gold sets (mean 15.7 words) are untouched - hit@1,
# hit@3 and MRR were identical before and after on both of them.
EMB_MAX_TOKENS = int(os.environ.get("BRAIN_EMB_MAX_TOKENS", "192"))
Q_MAX_CHARS = int(os.environ.get("BRAIN_Q_MAX_CHARS", "1500"))
PORT = int(os.environ.get("BRAIN_SEARCHD_PORT", "8799"))
_LOCK = threading.Lock()
_S = {"mtime": 0.0, "entries": [], "mat": None, "mult": None, "loaded_at": 0.0}
_RELOADING = {"on": False}


def _load_blocking(mt):
    """brain.db -> memory: a read-only connection against brain_index.py's `chunks` table."""
    ent, vecs, mult = [], [], []
    with sqlite3.connect(f"file:{EMB_FILE}?mode=ro", uri=True) as c:
        for rel, note, heading, text, dord, sup, blob in c.execute(
                "SELECT c.rel, f.note, c.heading, c.text600, f.dord, f.sup, c.embedding FROM chunks c JOIN files f ON f.rel = c.rel "
                "WHERE c.embedding IS NOT NULL ORDER BY c.id"):
            # dord (the note's frontmatter date, brain_bm25._date_ord's scale) rides along so a dense-only
            # hit can be weighed for freshness in the fusion, the way a BM25 hit already can.
            ent.append({"path": rel, "note": note, "heading": heading or "", "text": text or "", "dord": dord, "sup": bool(sup)})
            vecs.append(np.frombuffer(blob, dtype="float32"))
            # The superseded penalty (issue #35): a note whose status line says it is replaced or stale (files.sup,
            # read by brain_bm25._meta) has its cosine multiplied by SUP_W before ordering, as both BM25 paths do to
            # their score. Until 1.9.1 the dense half ranked by cosine alone and a superseded note lost nothing here.
            # No age decay on this side: the cosine is compared with absolute thresholds in the fusion (DENSE_MIN,
            # DENSE_JOIN), and an age factor pushed old but correct notes under them when it was tried.
            mult.append(SUP_W if sup else 1.0)
    with _LOCK:
        _S["entries"] = ent
        _S["mat"] = np.vstack(vecs) if vecs else None
        _S["mult"] = np.array(mult, dtype="float32") if mult else None
        _S["mtime"], _S["loaded_at"] = mt, time.time()
    print(f"brain_searchd: index loaded, {len(ent)} chunks", flush=True)


def _load():
    """brain.db -> memory, only when its mtime changed. Hot-swap: once an index is already
    resident, a reload runs on a background thread and queries keep answering from the old index
    until it finishes - a synchronous reload (~1-2 s on a few thousand chunks) could outlast the
    client's short HTTP timeout and surface as a BrokenPipe with an empty dense-recall result for
    that turn. Only the very first load (no index yet) is synchronous, since there is nothing to
    fall back to."""
    try:
        mt = EMB_FILE.stat().st_mtime
    except OSError:
        return
    if mt == _S["mtime"] or _RELOADING["on"]:
        return
    if _S["mat"] is None:
        return _load_blocking(mt)  # first load: no prior index to serve from, must block
    _RELOADING["on"] = True

    def _bg():
        try:
            _load_blocking(mt)
        finally:
            _RELOADING["on"] = False

    threading.Thread(target=_bg, daemon=True).start()


def _visible(path, scope):
    """vault/ and memory/ to everyone; imem/<slug>/ only to its own session; a docs root (wiki/, wiki2/, ...)
    to everyone unless its scope regex (BRAIN_WIKI_SCOPE_RX / _RXS, brain_wiki.py) narrows it to sessions
    whose slug matches - the same knobs brain_index_search applies on the sparse side."""
    if path.startswith("imem/"):
        return bool(scope) and path.startswith(f"imem/{scope}/")
    top = path.split("/", 1)[0]
    if bw.is_wiki(top):
        return bw.visible(top, scope)
    return True


def search(q, k=5, scope=""):
    q = q[:Q_MAX_CHARS]                  # long-prompt cap; see the EMB_MAX_TOKENS note
    _load()
    with _LOCK:
        ent, mat, mult = _S["entries"], _S["mat"], _S.get("mult")
    if mat is None:
        return []
    qv = np.array(EMB.encode([q], normalize_embeddings=True)[0], dtype="float32")
    cos = mat @ qv
    if mult is not None:
        cos = cos * mult                 # superseded penalty, then the ordering below sees the penalised value
    out, seen = [], set()
    for i in cos.argsort()[::-1]:
        e = ent[i]
        if not _visible(e["path"], scope) or e["note"] in seen:
            continue
        seen.add(e["note"])
        top = e["path"].split("/", 1)[0]  # docs-root hits keep their root tag (wiki, wiki2, ...) - the renderer resolves the real path
        root = "memory" if top == "memory" or e["path"].startswith("imem/") else (top if bw.is_wiki(top) else "brain")
        out.append({"root": root, "note": e["note"], "heading": e.get("heading", ""), "path": e["path"],
                    "score": round(float(cos[i]), 3), "text": e["text"][:600], "dord": e.get("dord")})
        if len(out) >= k:
            break
    return out


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        try:
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        except BrokenPipeError:
            print("client-gone (timed out before response?)", flush=True)  # one line, not a traceback

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); p = urllib.parse.parse_qs(u.query)
        if u.path == "/health":
            _load()
            # `vault` lets brain_recall.py verify this daemon serves ITS vault: two installs on one
            # machine both default to :8799, and without this check the second one silently recalls
            # the first one's notes (found 2026-09-03 in an isolated-install test).
            return self._send({"ok": True, "entries": len(_S["entries"]), "index_mtime": _S["mtime"],
                               "model": EMB_MODEL, "vault": str(VAULT.resolve())})
        if u.path == "/count":
            try:
                return self._send({"ok": buc.bump(p.get("name", [""])[0])})
            except Exception as ex:
                return self._send({"ok": False, "err": type(ex).__name__})
        q = (p.get("q", [""])[0]).strip(); k = int(p.get("k", ["5"])[0]); scope = p.get("scope", [""])[0]
        try:
            r = search(q, k, scope) if q else []
        except Exception as ex:
            r = []; print("search-err:", ex, flush=True)
        self._send(r)


if __name__ == "__main__":
    print(f"brain_searchd: loading {EMB_MODEL} ...", flush=True)
    from sentence_transformers import SentenceTransformer
    EMB = SentenceTransformer(EMB_MODEL, device="cpu")
    EMB.max_seq_length = EMB_MAX_TOKENS          # encode-time ceiling; see the EMB_MAX_TOKENS note
    EMB.encode(["warm-up"], normalize_embeddings=True)
    _load()
    print(f"brain_searchd: ready on http://127.0.0.1:{PORT}", flush=True)
    HTTPServer(("127.0.0.1", PORT), H).serve_forever()
