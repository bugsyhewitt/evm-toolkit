"""A minimal mock Ethereum JSON-RPC server for evm_toolkit.rpc tests.

Speaks just enough for eth_getCode: returns a configurable bytecode hex for
any address. No live network — binds 127.0.0.1 on an ephemeral port.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer


class _Handler(BaseHTTPRequestHandler):
    bytecode_hex = "0x"

    def log_message(self, *args, **kwargs):  # silence test noise
        pass

    def do_POST(self) -> None:  # noqa: N802 (http.server API)
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        try:
            req = json.loads(body)
        except json.JSONDecodeError:
            self._send({"error": {"code": -32700, "message": "parse error"}}, rid=None)
            return

        method = req.get("method")
        rid = req.get("id")

        if method == "eth_getCode":
            self._send({"result": self.bytecode_hex}, rid=rid)
        else:
            self._send(
                {"error": {"code": -32601, "message": f"unknown method {method}"}},
                rid=rid,
            )

    def _send(self, payload: dict, rid) -> None:
        payload.setdefault("jsonrpc", "2.0")
        payload["id"] = rid
        data = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class MockRpcServer:
    """Context-manager mock RPC returning a fixed bytecode for eth_getCode."""

    def __init__(self, bytecode_hex: str = "0x6001"):
        handler = type("BoundHandler", (_Handler,), {"bytecode_hex": bytecode_hex})
        self._server = HTTPServer(("127.0.0.1", 0), handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        host, port = self._server.server_address
        return f"http://{host}:{port}"

    def __enter__(self) -> "MockRpcServer":
        self._thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self._server.shutdown()
        self._server.server_close()
