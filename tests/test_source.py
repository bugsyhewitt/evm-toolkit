"""Unit tests for evm_toolkit.source.

These cover the solc-free paths (sidecar precedence, discovery error) so the
suite stays hermetic — no solc binary required.
"""

from __future__ import annotations

import pytest

from evm_toolkit import (
    SolcUnavailableError,
    find_solc,
    load_runtime_bytecode,
)
from evm_toolkit.source import sidecar_path, solc_status


def test_sidecar_path():
    assert str(sidecar_path("/x/Contract.sol")) == "/x/Contract.bin"


def test_load_runtime_bytecode_prefers_sidecar(tmp_path):
    sol = tmp_path / "Foo.sol"
    sol.write_text("contract Foo {}")  # never compiled — sidecar wins
    (tmp_path / "Foo.bin").write_text("0x6001")
    assert load_runtime_bytecode(sol) == b"\x60\x01"


def test_load_runtime_bytecode_sidecar_strips_whitespace(tmp_path):
    sol = tmp_path / "Foo.sol"
    sol.write_text("contract Foo {}")
    (tmp_path / "Foo.bin").write_text("60 01\n")
    assert load_runtime_bytecode(sol) == b"\x60\x01"


def test_find_solc_absent_raises(monkeypatch):
    # Force shutil.which to find nothing.
    monkeypatch.setenv("PATH", "")
    with pytest.raises(SolcUnavailableError):
        find_solc()


def test_solc_status_absent(monkeypatch):
    monkeypatch.setenv("PATH", "")
    status = solc_status()
    assert status.available is False
    assert status.path is None


def test_load_runtime_bytecode_no_sidecar_no_solc_raises(tmp_path, monkeypatch):
    # No sidecar AND no solc AND no solcx -> SolcUnavailableError.
    import sys

    monkeypatch.setenv("PATH", "")
    monkeypatch.setitem(sys.modules, "solcx", None)  # simulate ImportError
    sol = tmp_path / "Bar.sol"
    sol.write_text("contract Bar {}")
    with pytest.raises(SolcUnavailableError):
        load_runtime_bytecode(sol)
