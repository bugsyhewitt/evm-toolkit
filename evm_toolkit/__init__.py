"""evm-toolkit — shared EVM/Solidity handling primitives for the necromancer suite.

A zero-runtime-dependency library that consolidates the EVM loading code that
was previously duplicated across `oracle` (symbolic execution) and `omen`
(trace vulnerability scanner):

  * bytecode  — parse hex / load runtime bytecode from a file
  * rpc       — minimal stdlib-only JSON-RPC client for eth_getCode
  * source    — Solidity source -> runtime bytecode dispatch (solc / sidecar)

Nothing here imports web3, eth-keys, or coincurve, so the package installs
cleanly on the exact Python (3.13) that oracle is pinned to.
"""

from __future__ import annotations

__version__ = "0.1.0"

from .bytecode import (
    BytecodeError,
    is_hex_bytecode,
    load_bytecode_file,
    parse_bytecode,
)
from .rpc import (
    RpcError,
    eth_get_code,
    is_address,
    normalize_address,
)
from .source import (
    SolcUnavailableError,
    SourceCompileError,
    compile_source_to_runtime,
    find_solc,
    load_runtime_bytecode,
)

__all__ = [
    "__version__",
    # bytecode
    "BytecodeError",
    "parse_bytecode",
    "load_bytecode_file",
    "is_hex_bytecode",
    # rpc
    "RpcError",
    "eth_get_code",
    "is_address",
    "normalize_address",
    # source
    "SolcUnavailableError",
    "SourceCompileError",
    "find_solc",
    "compile_source_to_runtime",
    "load_runtime_bytecode",
]
