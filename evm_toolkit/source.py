"""Solidity source -> runtime bytecode dispatch.

Consolidates the source-compilation concern shared by oracle and omen:

  * oracle.compiler.load_runtime_bytecode — sidecar `.bin` precedence, then
    compile via py-solc-x.
  * omen.solc_env.{solc_status,require_solc} — discover a `solc` binary on
    PATH and raise an actionable error when none exists.

Design (anti-abstraction): consumers that only need solc *discovery* call
``find_solc`` / catch ``SolcUnavailableError``. Consumers that need source ->
runtime bytecode call ``load_runtime_bytecode``, which preserves oracle's
hermetic behavior: a precompiled ``<source>.bin`` sidecar wins over invoking
any compiler, keeping test suites solc-free.
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from .bytecode import parse_bytecode


class SolcUnavailableError(RuntimeError):
    """Raised when source compilation is requested but no solc is available."""


class SourceCompileError(RuntimeError):
    """Raised when solc is present but compilation fails or finds no contract."""


@dataclass
class SolcStatus:
    available: bool
    path: str | None


def solc_status() -> SolcStatus:
    """Report whether a ``solc`` binary is reachable on PATH."""
    path = shutil.which("solc")
    return SolcStatus(available=path is not None, path=path)


def find_solc() -> str:
    """Return the path to a usable ``solc`` binary, or raise.

    The error message tells the user how to install one with solc-select,
    matching omen's previous guidance.
    """
    status = solc_status()
    if status.available and status.path is not None:
        return status.path
    raise SolcUnavailableError(
        "source-mode analysis needs a `solc` binary on PATH but none was found.\n"
        "Install and select one with solc-select (bundled via slither):\n"
        "    solc-select install 0.8.19\n"
        "    solc-select use 0.8.19\n"
        "Or analyze EVM bytecode / an on-chain address instead, which needs no solc."
    )


def sidecar_path(source_path: str | Path) -> Path:
    """Return the ``<source>.bin`` sidecar path next to a ``.sol`` file."""
    p = Path(source_path)
    return p.with_suffix(".bin")


def load_runtime_bytecode(
    source_path: str | Path,
    contract_name: str | None = None,
) -> bytes:
    """Resolve a Solidity source path to runtime bytecode.

    Precedence (preserving oracle's hermetic test path):
      1. If a precompiled ``<source>.bin`` sidecar exists, use it — no solc.
      2. Otherwise compile the source to runtime bytecode (solc required).
    """
    sidecar = sidecar_path(source_path)
    if sidecar.exists():
        return parse_bytecode(sidecar.read_text(encoding="utf-8"))
    source = Path(source_path).read_text(encoding="utf-8")
    return compile_source_to_runtime(source, contract_name)


def compile_source_to_runtime(
    source: str,
    contract_name: str | None = None,
) -> bytes:
    """Compile Solidity ``source`` to a contract's runtime bytecode.

    Prefers py-solc-x (which can fetch solc on demand) if installed; otherwise
    requires a ``solc`` binary on PATH and shells out via --combined-json.

    Raises SolcUnavailableError if no compiler is available, or
    SourceCompileError on a compile failure / missing contract.
    """
    try:
        import solcx  # type: ignore
    except ImportError:
        return _compile_with_solc_binary(source, contract_name)
    return _compile_with_solcx(solcx, source, contract_name)


def _compile_with_solcx(solcx, source: str, contract_name: str | None) -> bytes:
    _ensure_solcx_version(solcx)
    compiled = solcx.compile_source(source, output_values=["bin-runtime"])
    items = list(compiled.items())  # keys look like "<stdin>:ContractName"
    if not items:
        raise SourceCompileError("solc produced no contracts from the source")
    if contract_name:
        for key, val in items:
            if key.endswith(":" + contract_name):
                return bytes.fromhex(_strip0x(val["bin-runtime"]))
        raise SourceCompileError(f"contract {contract_name!r} not found in source")
    _, val = items[-1]  # default: last contract (typically the top-level one)
    return bytes.fromhex(_strip0x(val["bin-runtime"]))


def _ensure_solcx_version(solcx) -> None:  # pragma: no cover - network/binary fetch
    try:
        solcx.get_solc_version()
    except Exception:
        solcx.install_solc()
        solcx.set_solc_version(solcx.get_installed_solc_versions()[-1])


def _compile_with_solc_binary(source: str, contract_name: str | None) -> bytes:
    """Compile via a `solc` binary on PATH using --combined-json bin-runtime."""
    import json
    import subprocess
    import tempfile

    solc = find_solc()  # raises SolcUnavailableError if absent
    with tempfile.TemporaryDirectory() as td:
        src_file = os.path.join(td, "contract.sol")
        Path(src_file).write_text(source, encoding="utf-8")
        try:
            proc = subprocess.run(
                [solc, "--combined-json", "bin-runtime", src_file],
                capture_output=True,
                text=True,
                check=True,
            )
        except subprocess.CalledProcessError as exc:  # pragma: no cover
            raise SourceCompileError(f"solc failed: {exc.stderr.strip()}") from exc
        try:
            doc = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:  # pragma: no cover
            raise SourceCompileError("could not parse solc output") from exc

    contracts = doc.get("contracts", {})
    if not contracts:
        raise SourceCompileError("solc produced no contracts from the source")
    if contract_name:
        for key, val in contracts.items():
            if key.endswith(":" + contract_name):
                return bytes.fromhex(_strip0x(val["bin-runtime"]))
        raise SourceCompileError(f"contract {contract_name!r} not found in source")
    _, val = list(contracts.items())[-1]
    return bytes.fromhex(_strip0x(val["bin-runtime"]))


def _strip0x(text: str) -> str:
    text = text.strip()
    return text[2:] if text[:2] in ("0x", "0X") else text
