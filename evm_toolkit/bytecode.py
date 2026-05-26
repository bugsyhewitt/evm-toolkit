"""EVM bytecode loading and hex parsing.

Consolidates three previously-duplicated implementations:
  * omen.sources._clean_hex / load_bytecode
  * oracle.laser.disassembler.parse_bytecode
  * oracle.compiler._read_bin

The contract is deliberately permissive in the same way the originals were:
a 0x prefix is optional, interior whitespace/newlines (common in fixture
files) are stripped, and the result is raw `bytes`.
"""

from __future__ import annotations

import re
from pathlib import Path

_HEX_RE = re.compile(r"^(0[xX])?[0-9a-fA-F]*$")


class BytecodeError(ValueError):
    """Raised when bytecode input is missing or malformed."""


def is_hex_bytecode(text: str) -> bool:
    """Return True if `text` (after whitespace removal) is valid hex.

    An optional 0x/0X prefix is allowed. An empty string is NOT valid hex
    bytecode. Does not check for an even nibble count — use parse_bytecode
    for the strict, byte-producing path.
    """
    cleaned = "".join(text.split())
    if not cleaned:
        return False
    return bool(_HEX_RE.match(cleaned))


def parse_bytecode(hex_or_bytes: str | bytes | bytearray) -> bytes:
    """Coerce a hex string or raw bytes into runtime bytecode `bytes`.

    Accepts:
      * raw ``bytes``/``bytearray`` (returned as ``bytes`` unchanged)
      * a ``0x``-prefixed hex string
      * a bare hex string
      * hex with interior whitespace / newlines (stripped)

    Raises BytecodeError on empty input, non-hex characters, or an odd
    number of hex nibbles.
    """
    if isinstance(hex_or_bytes, (bytes, bytearray)):
        return bytes(hex_or_bytes)

    text = "".join(hex_or_bytes.split())
    if not text:
        raise BytecodeError("empty bytecode")
    if not _HEX_RE.match(text):
        raise BytecodeError("input is not valid hex bytecode")
    if text[:2] in ("0x", "0X"):
        text = text[2:]
    if len(text) % 2 != 0:
        raise BytecodeError("hex bytecode has an odd number of nibbles")
    return bytes.fromhex(text)


def load_bytecode_file(path: str | Path) -> bytes:
    """Read a file containing hex EVM bytecode and return the raw bytes.

    Raises BytecodeError if the file is missing or its contents are not
    valid hex bytecode.
    """
    p = Path(path)
    if not p.is_file():
        raise BytecodeError(f"bytecode file not found: {p}")
    raw = p.read_text(encoding="utf-8", errors="strict")
    return parse_bytecode(raw)
