"""Standard-library HTTP API; runs without a package installation for dissertation demos."""
from __future__ import annotations
import json
import threading
import time
import tracemalloc
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from backend.algorithms.core import ALGORITHMS
from backend.validation.graph_tools import normalise, report

# tracemalloc is process-global, so measured solver runs must not overlap.
_measurement_lock = threading.Lock()


def execute_algorithm(algorithm_id, adj, *, trace_enabled=True, root=None):
    """Run one core solver and record elapsed time and peak Python allocations."""
    with _measurement_lock:
        tracemalloc.start()
        try:
            started = time.perf_counter()
            output = ALGORITHMS[algorithm_id](
                adj,
                trace_enabled=trace_enabled,
                root=root,
            )
            output.metrics.elapsed_ms = round((time.perf_counter() - started) * 1000, 3)
            _, peak_bytes = tracemalloc.get_traced_memory()
            output.metrics.peak_memory_bytes = peak_bytes
            return output
        finally:
            tracemalloc.stop()

class Handler(BaseHTTPRequestHandler):
    def reply(self, code, payload):
        body=json.dumps(payload,ensure_ascii=False).encode(); self.send_response(code); self.send_header("Content-Type","application/json"); self.send_header("Access-Control-Allow-Origin","*"); self.send_header("Access-Control-Allow-Headers","Content-Type"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_OPTIONS(self):
        self.send_response(204); self.send_header("Access-Control-Allow-Origin","*"); self.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS"); self.send_header("Access-Control-Allow-Headers","Content-Type"); self.end_headers()
    def do_GET(self):
        if self.path=="/api/health": return self.reply(200,{"status":"ok"})
        self.reply(404,{"detail":"Not found"})
    def do_POST(self):
        try:
            data=json.loads(self.rfile.read(int(self.headers.get("Content-Length","0"))) or b"{}")
            adj=normalise(data.get("graph",data))
            if self.path=="/api/classify": return self.reply(200,report(adj))
            if self.path=="/api/run":
                aid=data.get("algorithm_id")
                if aid not in ALGORITHMS: raise ValueError("Unknown algorithm_id.")
                output=execute_algorithm(aid,adj,trace_enabled=data.get("trace_enabled",True),root=data.get("root"))
                return self.reply(200,output.json())
            self.reply(404,{"detail":"Not found"})
        except (ValueError,KeyError) as e: self.reply(400,{"detail":str(e)})
        except Exception as e: self.reply(500,{"detail":f"Algorithm execution failed: {e}"})

def serve(port=8000):
    print(f"IPC API available at http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()
if __name__=="__main__": serve()
