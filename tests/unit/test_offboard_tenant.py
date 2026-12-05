import pytest

from scripts.offboard_tenant import IMMUTABLE_DELETE_GUARDS, run_tenant_database_offboarding


def test_tenant_offboarding_disables_new_purpose_use_retention_guards():
    assert (
        "purpose_consent_uses",
        "purpose_consent_uses_expiry_guard",
    ) in IMMUTABLE_DELETE_GUARDS
    assert (
        "purpose_consent_uses",
        "purpose_consent_uses_tombstone",
    ) in IMMUTABLE_DELETE_GUARDS
    assert (
        "purpose_consent_use_tombstones",
        "purpose_consent_use_tombstones_immutable",
    ) in IMMUTABLE_DELETE_GUARDS


def test_tenant_offboarding_apply_requires_exact_confirmation_and_preconditions():
    with pytest.raises(ValueError, match="exact tenant confirmation"):
        run_tenant_database_offboarding(
            "postgresql://admin@db.example/source",
            "app",
            "tenant-a",
            apply=True,
            confirm_tenant="tenant-b",
            writers_stopped=True,
            recovery_backup_verified=True,
        )
    with pytest.raises(ValueError, match="writers to be stopped"):
        run_tenant_database_offboarding(
            "postgresql://admin@db.example/source",
            "app",
            "tenant-a",
            apply=True,
            confirm_tenant="tenant-a",
            recovery_backup_verified=True,
        )
    with pytest.raises(ValueError, match="recovery backup"):
        run_tenant_database_offboarding(
            "postgresql://admin@db.example/source",
            "app",
            "tenant-a",
            apply=True,
            confirm_tenant="tenant-a",
            writers_stopped=True,
        )


def test_tenant_offboarding_rejects_empty_tenant_before_database_access():
    with pytest.raises(ValueError, match="non-empty"):
        run_tenant_database_offboarding(
            "postgresql://admin@db.example/source", "app", "  "
        )
