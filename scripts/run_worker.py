"""Dedicated out-of-band background worker process for multi-replica deployments (ADR-272).

Runs telemetry retention, SLO alert dispatch, and (when live provider is configured) VaultOps
outbox recovery separately from stateless HTTP API replicas. Pair with
`AGENT_DISABLE_IN_PROCESS_WORKERS=1` on API replicas so N HTTP workers do not compete on
in-process maintenance loops.
"""

from __future__ import annotations

import asyncio
import logging
import os
import signal

from apps.api import vaultops_writes
from apps.api.runtime_config import (
    load_runtime_config,
    parse_json_mapping,
    validate_slo_alert_webhooks,
    validate_slo_thresholds,
    validate_tenant_keys,
)
from apps.api.service_slo_alerts import SloAlertDispatcher
from apps.api.service_telemetry import ServiceTelemetryStore
from apps.api.vaultops_controls import VaultOpsWriteControls
from packages.core.database import Journal

logger = logging.getLogger("agent_os.worker")


async def run_worker_forever() -> None:
    for key in ("MIGRATION_DATABASE_URL", "APP_DATABASE_PASSWORD", "APP_DATABASE_ROLE"):
        os.environ.pop(key, None)

    runtime = load_runtime_config(explicit_access=False)
    database_url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///agent-os.sqlite3")
    tokens = parse_json_mapping(os.getenv("AGENT_TENANT_KEYS", "{}"), "AGENT_TENANT_KEYS")
    validate_tenant_keys(tokens, runtime.environment)
    slo_thresholds = parse_json_mapping(os.getenv("PILOT_SLO_THRESHOLDS", "{}"), "PILOT_SLO_THRESHOLDS")
    validate_slo_thresholds(slo_thresholds, tokens.keys())
    slo_webhooks = parse_json_mapping(os.getenv("PILOT_SLO_ALERT_WEBHOOKS", "{}"), "PILOT_SLO_ALERT_WEBHOOKS")
    validate_slo_alert_webhooks(slo_webhooks, tokens.keys())

    journal = Journal(database_url)
    await journal.open()
    write_controls = VaultOpsWriteControls(database_url)
    service_telemetry = ServiceTelemetryStore(journal.engine)
    slo_dispatcher = SloAlertDispatcher(
        journal.engine,
        service_telemetry,
        slo_thresholds,
        slo_webhooks,
    )

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            pass

    tasks: list[asyncio.Task] = []
    if tokens:
        tasks.append(asyncio.create_task(service_telemetry.run_retention_worker(list(tokens.keys()))))
    if set(slo_thresholds) & set(slo_webhooks):
        tasks.append(asyncio.create_task(slo_dispatcher.run_worker()))
    if tokens and vaultops_writes.live_recovery_provider_ready():
        tasks.append(asyncio.create_task(vaultops_writes.run_outbox_worker(tokens.keys(), controls=write_controls)))

    logger.info("Agent OS dedicated worker started with %d active background loops", len(tasks))
    try:
        await stop_event.wait()
    finally:
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        await journal.engine.dispose()
        logger.info("Agent OS dedicated worker shut down cleanly")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_worker_forever())
