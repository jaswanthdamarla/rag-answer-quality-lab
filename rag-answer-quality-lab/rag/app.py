"""Tiny web UI + JSON API using only the standard library.

    python -m rag.app                # http://127.0.0.1:8000
    curl -s localhost:8000/api/ask -d '{"question":"What is the minimum password length?"}'
"""
from __future__ import annotations

import argparse
import json
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .metrics import faithfulness
from .pipeline import RAG, Config

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>RAG Answer Quality Lab</title>
<style>
:root{color-scheme:light dark;--bg:#fafaf8;--fg:#1c1c1a;--mut:#6b6b66;--card:#fff;--bd:#dcdcd4;--ac:#0b6e4f;--bad:#b3261e}
@media(prefers-color-scheme:dark){:root{--bg:#161614;--fg:#ececE6;--mut:#9a9a92;--card:#201f1d;--bd:#34332f;--ac:#4cc9a0;--bad:#ff8a80}}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,sans-serif}
main{max-width:760px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:1.3rem;margin:0 0 4px}p.sub{color:var(--mut);margin:0 0 18px}
form{display:flex;gap:8px;flex-wrap:wrap}input[type=text]{flex:1 1 320px;padding:10px;border:1px solid var(--bd);border-radius:8px;background:var(--card);color:var(--fg);font:inherit}
select,button{padding:10px 12px;border:1px solid var(--bd);border-radius:8px;background:var(--card);color:var(--fg);font:inherit}
button{background:var(--ac);color:#fff;border-color:var(--ac);cursor:pointer}
.card{background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:14px 16px;margin-top:16px}
.badge{display:inline-block;padding:2px 8px;border-radius:99px;border:1px solid var(--bd);font-size:.8rem;color:var(--mut);margin-right:6px}
.chunk{border-top:1px solid var(--bd);padding:10px 0;font-size:.92rem}.chunk b{color:var(--ac)}.sup{color:var(--bad)}
label{font-size:.85rem;color:var(--mut);display:flex;align-items:center;gap:6px}
</style><main>
<h1>RAG Answer Quality Lab</h1><p class=sub>Ask about the 27 Tidewell handbook documents. Every answer shows what was retrieved and how faithful it is to that context.</p>
<form id=f><input type=text id=q placeholder="e.g. How many days of annual leave do I get?" required autofocus>
<select id=r><option>hybrid</option><option>bm25</option><option>tfidf</option><option>lsa</option></select>
<label><input type=checkbox id=s> hide superseded docs</label><button>Ask</button></form><div id=out></div></main>
<script>
const esc=s=>s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
document.getElementById('f').onsubmit=async e=>{e.preventDefault();
 const out=document.getElementById('out');out.innerHTML='<div class=card>Thinking...</div>';
 const res=await fetch('/api/ask',{method:'POST',body:JSON.stringify({question:q.value,retriever:r.value,exclude_superseded:s.checked})});
 const d=await res.json();if(d.error){out.innerHTML='<div class=card>'+esc(d.error)+'</div>';return}
 const faith=d.faithfulness===null?'n/a (abstained)':d.faithfulness.toFixed(2);
 out.innerHTML='<div class=card><span class=badge>faithfulness '+faith+'</span><span class=badge>'+(d.abstained?'abstained':'answered')+'</span><p>'+esc(d.answer)+'</p>'
 +d.unsupported.map(u=>'<p class=sup>Unsupported claim: '+esc(u.claim)+' ('+esc(u.reason)+')</p>').join('')+'</div>'
 +'<div class=card><b>Retrieved context</b>'+d.sources.map(c=>'<div class=chunk><b>'+esc(c.chunk_id)+'</b> '+esc(c.title)+' &rsaquo; '+esc(c.section||'text')+' <span class=badge>score '+c.score.toFixed(3)+'</span><br>'+esc(c.text)+'</div>').join('')+'</div>'};
</script>"""


def make_handler(base: RAG):
    cache: dict[tuple, RAG] = {}

    def engine(retriever: str, exclude: bool) -> RAG:
        key = (retriever, exclude)
        if key not in cache:
            cache[key] = RAG(cfg=replace(base.cfg, retriever=retriever, exclude_superseded=exclude), docs=base.docs)
        return cache[key]

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802
            if self.path in ("/", "/index.html"):
                self._send(200, PAGE.encode(), "text/html; charset=utf-8")
            elif self.path == "/health":
                self._send(200, b'{"ok": true}', "application/json")
            else:
                self._send(404, b"not found", "text/plain")

        def do_POST(self):  # noqa: N802
            if self.path != "/api/ask":
                return self._send(404, b"not found", "text/plain")
            try:
                data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                question = str(data.get("question", "")).strip()
                if not question:
                    raise ValueError("question is required")
                retriever = data.get("retriever", "hybrid")
                if retriever not in ("bm25", "tfidf", "lsa", "hybrid"):
                    raise ValueError("unknown retriever")
                res = engine(retriever, bool(data.get("exclude_superseded"))).ask(question)
                score, checks = faithfulness(res.answer.text, [c.text for c in res.contexts])
                body = {"answer": res.answer.text, "abstained": res.answer.abstained, "faithfulness": score,
                        "unsupported": [{"claim": c.claim, "reason": c.reason} for c in checks if not c.supported],
                        "sources": [{"chunk_id": h.chunk.chunk_id, "title": h.chunk.title, "section": h.chunk.section,
                                     "text": h.chunk.text, "score": h.score} for h in res.hits]}
                self._send(200, json.dumps(body).encode(), "application/json")
            except (ValueError, json.JSONDecodeError) as err:
                self._send(400, json.dumps({"error": str(err)}).encode(), "application/json")

        def log_message(self, *args):  # keep the console quiet
            pass

    return Handler


def serve(host: str = "127.0.0.1", port: int = 8000, cfg: Config | None = None) -> ThreadingHTTPServer:
    base = RAG(cfg=cfg or Config())
    return ThreadingHTTPServer((host, port), make_handler(base))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    server = serve(args.host, args.port)
    print(f"RAG Answer Quality Lab running at http://{args.host}:{args.port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
