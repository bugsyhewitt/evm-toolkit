"""Shared pytest fixtures for evm_toolkit tests."""

from __future__ import annotations

import sys
from pathlib import Path

# Make the local mock_rpc importable as a bare module name in tests.
sys.path.insert(0, str(Path(__file__).parent))
