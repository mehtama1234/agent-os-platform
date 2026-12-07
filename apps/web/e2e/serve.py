"""Serve the production browser bundle and real API on one loopback origin for Playwright."""

import uvicorn
from apps.api.main import app
from apps.api.spa_static import SPAStaticFiles
from packages.products.base import ROOT


if __name__ == "__main__":
    app.mount("/", SPAStaticFiles(directory=ROOT / "apps/web/dist", html=True))
    uvicorn.run(app, host="127.0.0.1", port=4186)
