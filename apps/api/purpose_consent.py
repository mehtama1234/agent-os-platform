"""Backward-compatible re-export shim for packages.plane3_flywheel.purpose_consent (ADR-272)."""

import sys

from packages.plane3_flywheel import purpose_consent as _impl

# Alias the module object so monkeypatch.setattr(apps.api.purpose_consent, ...)
# transparently patches the canonical implementation in packages.plane3_flywheel.purpose_consent.
sys.modules[__name__] = _impl
