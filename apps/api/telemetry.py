"""Low-cardinality, tenant-scoped pilot telemetry."""

from collections import Counter
from threading import Lock


class PilotTelemetry:
    def __init__(self):
        self._lock = Lock()
        self._counts = Counter()

    def increment(self, event, tenant):
        with self._lock:
            self._counts[(tenant, event)] += 1

    def snapshot(self, tenant):
        with self._lock:
            return {
                "enrollments": self._counts[(tenant, "enrollment")],
                "evidence_opened": self._counts[(tenant, "evidence")],
                "judgments_recorded": self._counts[(tenant, "judgment")],
                "seals": self._counts[(tenant, "seal")],
                "exports": self._counts[(tenant, "export")],
                "rejections": self._counts[(tenant, "rejection")],
            }
