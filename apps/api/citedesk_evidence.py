"""Backward-compatible re-export shim for packages.products.citedesk.evidence (ADR-272)."""

import sys

from packages.products.citedesk import evidence as _impl

# Alias the module object so monkeypatch.setattr(apps.api.citedesk_evidence, ...)
# transparently patches the canonical implementation in packages.products.citedesk.evidence.
sys.modules[__name__] = _impl
