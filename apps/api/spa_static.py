"""Static frontend serving with safe client-side route fallback."""

from starlette.exceptions import HTTPException
from starlette.staticfiles import StaticFiles


class SPAStaticFiles(StaticFiles):
    """Serve the frontend entry point for browser routes, keeping API 404s JSON."""

    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except HTTPException as exc:
            accept = next(
                (value.decode("latin-1") for key, value in scope.get("headers", ()) if key == b"accept"),
                "",
            )
            if (
                exc.status_code != 404
                or scope.get("method") not in {"GET", "HEAD"}
                or "text/html" not in accept
                or path == "v1"
                or path.startswith("v1/")
            ):
                raise
            return await super().get_response("index.html", scope)
