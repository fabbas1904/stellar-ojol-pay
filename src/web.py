"""Tiny local web UI (stdlib only). Binds to localhost; testnet only."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

import agent
from fare import quote as make_quote

PAGE = (Path(__file__).resolve().parent.parent / "static" / "index.html")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console clean
        pass

    def _send(self, body: bytes, content_type: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(PAGE.read_bytes(), "text/html; charset=utf-8")
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        form = parse_qs(self.rfile.read(length).decode())
        km = float(form.get("km", ["6.5"])[0])
        hour = int(form.get("hour", ["23"])[0])
        rain = form.get("rain", [""])[0] == "on"
        tip = float(form.get("tip", ["0"])[0])
        if self.path == "/quote":
            result = make_quote(km, hour, rain, tip).to_dict()
        elif self.path == "/pay":
            result = agent.run_order(km, hour, rain, tip)
        else:
            self.send_response(404)
            self.end_headers()
            return
        self._send(json.dumps(result, indent=2).encode(),
                   "application/json")


def serve(port: int = 8000) -> None:
    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"Ojol Pay Agent (Stellar testnet) at http://127.0.0.1:{port}")
    server.serve_forever()
