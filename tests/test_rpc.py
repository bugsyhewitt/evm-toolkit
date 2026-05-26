"""Unit tests for evm_toolkit.rpc using a local mock JSON-RPC server."""

from __future__ import annotations

import pytest

from evm_toolkit import RpcError, eth_get_code, is_address, normalize_address
from evm_toolkit.rpc import to_checksum_address

from mock_rpc import MockRpcServer

# A canonical EIP-55 checksummed address (from the EIP-55 spec examples).
_LOWER = "0x5aaeb6053f3e94c9b9a09f33669435e7ef1beaed"
_CHECKSUM = "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed"


def test_is_address_valid():
    assert is_address(_LOWER)
    assert is_address(_CHECKSUM)


def test_is_address_invalid():
    assert not is_address("0x1234")
    assert not is_address("not-an-address")
    assert not is_address("5aaeb6053f3e94c9b9a09f33669435e7ef1beaed")  # no 0x


def test_checksum_address_matches_eip55():
    assert to_checksum_address(_LOWER) == _CHECKSUM


def test_normalize_address_checksums():
    assert normalize_address(_LOWER) == _CHECKSUM


def test_normalize_address_rejects_garbage():
    with pytest.raises(RpcError):
        normalize_address("0xdead")


def test_eth_get_code_returns_bytes():
    with MockRpcServer(bytecode_hex="0x60016002") as server:
        code = eth_get_code(server.url, _LOWER)
    assert code == b"\x60\x01\x60\x02"


def test_eth_get_code_empty_raises():
    # An address with no deployed code (eth_getCode -> "0x").
    with MockRpcServer(bytecode_hex="0x") as server:
        with pytest.raises(RpcError):
            eth_get_code(server.url, _LOWER)


def test_eth_get_code_requires_url():
    with pytest.raises(RpcError):
        eth_get_code("", _LOWER)


def test_eth_get_code_invalid_address_raises():
    with MockRpcServer() as server:
        with pytest.raises(RpcError):
            eth_get_code(server.url, "0xnotvalid")


def test_eth_get_code_unreachable_rpc_raises():
    # Nothing listening on this port.
    with pytest.raises(RpcError):
        eth_get_code("http://127.0.0.1:1", _LOWER, timeout=1.0)
