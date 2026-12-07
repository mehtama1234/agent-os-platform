"""Ensure the runtime schema guard requires the current Alembic head."""

from alembic.config import Config
from alembic.script import ScriptDirectory

from packages.core.database import SCHEMA_REVISION


def main() -> int:
    config = Config("alembic.ini")
    heads = ScriptDirectory.from_config(config).get_heads()
    if len(heads) != 1:
        print(f"Expected one Alembic head for runtime startup, found: {heads}")
        return 1
    if SCHEMA_REVISION != heads[0]:
        print(
            "Runtime schema guard is stale: "
            f"SCHEMA_REVISION={SCHEMA_REVISION!r}, Alembic head={heads[0]!r}"
        )
        return 1
    print(f"Runtime schema guard matches Alembic head {heads[0]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
