"""Verify the pure-Python Keccak-256 against known Ethereum test vectors.

Critical: this must be Keccak (0x01 domain suffix), NOT NIST SHA3 (0x06).
The empty-input vector below is the canonical distinguishing test.
"""

from __future__ import annotations

from evm_toolkit._keccak import keccak_256


def test_keccak_empty():
    # keccak256("") — the well-known Ethereum empty hash.
    assert (
        keccak_256(b"").hex()
        == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"
    )


def test_keccak_abc():
    # keccak256("abc")
    assert (
        keccak_256(b"abc").hex()
        == "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45"
    )


def test_keccak_is_not_sha3():
    import hashlib

    # FIPS SHA3-256("") differs from Keccak-256(""); proves correct domain.
    assert keccak_256(b"").hex() != hashlib.sha3_256(b"").hexdigest()
