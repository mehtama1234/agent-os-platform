"""Drop deployment-only database credentials before starting the API process."""

import os

for key in ("MIGRATION_DATABASE_URL", "APP_DATABASE_PASSWORD", "APP_DATABASE_ROLE"):
    os.environ.pop(key, None)

os.execvp("uvicorn", ["uvicorn", "apps.api.main:app", "--host", "0.0.0.0", "--port", "8000"])
