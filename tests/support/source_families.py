"""Synthetic source-family registrations for persistence integration fixtures."""

from hashlib import sha256


async def register_synthetic_source_family(registry, tenant_id: str, family_id: str):
    products = ("forgeproof", "vaultops", "citedesk", "scottystudio")
    members = [
        {
            "product": product,
            "record_id": f"{family_id}-{product}",
            "record_digest": sha256(
                f"{family_id}:{product}".encode()
            ).hexdigest(),
            "record_version": "synthetic-fixture-v1",
            "source_ref": None,
            "source_sha256": None,
        }
        for product in products
    ]
    return await registry.register(
        tenant_id,
        family_id,
        authority_ref=f"synthetic-fixture:{tenant_id}:{family_id}",
        authority_sha256=sha256(
            f"authority:{tenant_id}:{family_id}".encode()
        ).hexdigest(),
        registered_by="synthetic-fixture-owner",
        members=members,
    )
