"""Tenant-filtered journal. Compare-and-swap commits state and its events together."""

from sqlalchemy import (
    JSON,
    Column,
    Integer,
    MetaData,
    String,
    Table,
    insert,
    select,
    update,
)
from sqlalchemy.ext.asyncio import create_async_engine

metadata = MetaData()
records = Table(
    "run_journal",
    metadata,
    Column("tenant", String, primary_key=True),
    Column("id", String, primary_key=True),
    Column("revision", Integer, nullable=False),
    Column("document", JSON, nullable=False),
)


class Conflict(Exception):
    pass


class Journal:
    def __init__(self, url):
        options = {"connect_args": {"timeout": 30}} if url.startswith("sqlite+") else {}
        self.engine = create_async_engine(url, **options)

    async def open(self):
        async with self.engine.begin() as connection:
            if self.engine.dialect.name == "sqlite":
                await connection.exec_driver_sql("PRAGMA journal_mode=WAL")
            await connection.run_sync(metadata.create_all)

    async def create(self, tenant, key, document):
        async with self.engine.begin() as connection:
            await connection.execute(
                insert(records).values(
                    tenant=tenant, id=key, revision=0, document=document
                )
            )

    async def load(self, tenant, key):
        async with self.engine.connect() as connection:
            result = await connection.execute(
                select(records.c.revision, records.c.document).where(
                    records.c.tenant == tenant, records.c.id == key
                )
            )
            return result.one_or_none()

    async def save(self, tenant, key, revision, document):
        async with self.engine.begin() as connection:
            result = await connection.execute(
                update(records)
                .where(
                    records.c.tenant == tenant,
                    records.c.id == key,
                    records.c.revision == revision,
                )
                .values(document=document, revision=revision + 1)
            )
            if result.rowcount != 1:
                raise Conflict()
