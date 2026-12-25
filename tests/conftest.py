"""Shared pytest configuration for Agent OS Platform unit and integration tests.

Pins ``anyio_backend`` to ``asyncio`` so local environments with ``trio``
installed do not fail ``aiosqlite``-backed async tests.
"""

from __future__ import annotations

import pytest


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
