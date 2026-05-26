"""Minimal, stdlib-only JSON-RPC client for fetching contract bytecode.

This replaces omen's web3-based ``eth_getCode`` fetch. It is deliberately
stdlib-only (urllib + json) so that depending on evm-toolkit never drags in
web3 / eth-keys / coincurve — the very dependencies that break oracle's
Python 3.13 install.

Scope: READ-ONLY. The only RPC method ever issued is ``eth_getCode``. No
transactions are ever submitted (matching omen's invariant).
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request

from ._keccak import keccak_256

_ADDRESS_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")


class RpcError(RuntimeError):
    """Raised when an RPC call fails or returns an unexpected payload."""


def is_address(address: str) -> bool:
    """Return True if ``address`` is a 0x-prefixed 20-byte hex address."""
    return bool(_ADDRESS_RE.match(address.strip()))


def to_checksum_address(address: str) -> str:
    """Return the EIP-55 mixed-case checksum form of ``address``.

    Raises RpcError if the input is not a valid 20-byte hex address.
    """
    addr = address.strip()
    if not is_address(addr):
        raise RpcError(f"not a valid 0x-prefixed 20-byte address: {address}")
    lower = addr[2:].lower()
    digest = keccak_256(lower.encode("ascii")).hex()
    out = ["0x"]
    for nibble, hexchar in zip(digest, lower):
        if hexchar.isdigit():
            out.append(hexchar)
        elif int(nibble, 16) >= 8:
            out.append(hexchar.upper())
        else:
            out.append(hexchar)
    return "".join(out)


def normalize_address(address: str) -> str:
    """Validate and return the checksummed form of ``address``.

    Raises RpcError on an invalid address.
    """
    return to_checksum_address(address)


def _rpc_call(rpc_url: str, method: str, params: list, *, timeout: float = 30.0):
    payload = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    ).encode("utf-8")
    req = urllib.request.Request(
        rpc_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
    except urllib.error.URLError as exc:  # network / connection failure
        raise RpcError(f"RPC request to {rpc_url} failed: {exc}") from exc

    try:
        doc = json.loads(body)
    except json.JSONDecodeError as exc:
        raise RpcError(f"RPC returned non-JSON response: {exc}") from exc

    if isinstance(doc, dict) and doc.get("error"):
        err = doc["error"]
        msg = err.get("message", err) if isinstance(err, dict) else err
        raise RpcError(f"RPC error from {rpc_url}: {msg}")
    if not isinstance(doc, dict) or "result" not in doc:
        raise RpcError(f"RPC response missing 'result': {doc!r}")
    return doc["result"]


def eth_get_code(
    rpc_url: str,
    address: str,
    *,
    block: str = "latest",
    timeout: float = 30.0,
) -> bytes:
    """Fetch deployed runtime bytecode for ``address`` via ``eth_getCode``.

    Read-only. Returns the raw bytecode bytes.

    Raises RpcError if the RPC is unreachable, the address is invalid, or no
    bytecode is present at the address (i.e. it is not a contract).
    """
    if not rpc_url:
        raise RpcError("an RPC URL is required to fetch contract bytecode")
    checksum = to_checksum_address(address)
    result = _rpc_call(rpc_url, "eth_getCode", [checksum, block], timeout=timeout)
    if not isinstance(result, str):
        raise RpcError(f"eth_getCode returned a non-string result: {result!r}")
    hexstr = result[2:] if result[:2] in ("0x", "0X") else result
    code = bytes.fromhex(hexstr) if hexstr else b""
    if not code:
        raise RpcError(
            f"no bytecode at {checksum} via {rpc_url} "
            "(is it a contract, and is the RPC reachable?)"
        )
    return code
