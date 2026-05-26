"""Unit tests for evm_toolkit.bytecode."""

from __future__ import annotations

import pytest

from evm_toolkit import (
    BytecodeError,
    is_hex_bytecode,
    load_bytecode_file,
    parse_bytecode,
)


def test_parse_bytecode_accepts_hex_prefix():
    assert parse_bytecode("0x6001") == b"\x60\x01"


def test_parse_bytecode_accepts_bare_hex():
    assert parse_bytecode("6001") == b"\x60\x01"


def test_parse_bytecode_strips_whitespace():
    assert parse_bytecode("60 01\n") == b"\x60\x01"


def test_parse_bytecode_accepts_uppercase_prefix():
    assert parse_bytecode("0X6001") == b"\x60\x01"


def test_parse_bytecode_passthrough_bytes():
    assert parse_bytecode(b"\x60\x01") == b"\x60\x01"


def test_parse_bytecode_passthrough_bytearray():
    assert parse_bytecode(bytearray(b"\x60\x01")) == b"\x60\x01"


def test_parse_bytecode_empty_raises():
    with pytest.raises(BytecodeError):
        parse_bytecode("")


def test_parse_bytecode_whitespace_only_raises():
    with pytest.raises(BytecodeError):
        parse_bytecode("   \n  ")


def test_parse_bytecode_non_hex_raises():
    with pytest.raises(BytecodeError):
        parse_bytecode("zzzz")


def test_parse_bytecode_odd_nibbles_raises():
    with pytest.raises(BytecodeError):
        parse_bytecode("0x601")


def test_is_hex_bytecode_true():
    assert is_hex_bytecode("0xdeadBEEF")
    assert is_hex_bytecode("dead beef\n")


def test_is_hex_bytecode_false_on_empty():
    assert not is_hex_bytecode("")
    assert not is_hex_bytecode("   ")


def test_is_hex_bytecode_false_on_garbage():
    assert not is_hex_bytecode("0xnothex")


def test_load_bytecode_file(tmp_path):
    f = tmp_path / "code.bin"
    f.write_text("0x6001\n")
    assert load_bytecode_file(f) == b"\x60\x01"


def test_load_bytecode_file_missing_raises(tmp_path):
    with pytest.raises(BytecodeError):
        load_bytecode_file(tmp_path / "nope.bin")


def test_load_bytecode_file_bad_hex_raises(tmp_path):
    f = tmp_path / "bad.bin"
    f.write_text("not hex at all")
    with pytest.raises(BytecodeError):
        load_bytecode_file(f)
