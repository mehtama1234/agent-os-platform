"""Serve the production browser bundle and real API on one loopback origin for Playwright."""

import uvicorn
from fastapi.staticfiles import StaticFiles

from apps.api.main import app
from packages.products.base import ROOT


if __name__ == "__main__":
    app.mount("/", StaticFiles(directory=ROOT / "apps/web/dist", html=True))
    uvicorn.run(app, host="127.0.0.1", port=4186)
