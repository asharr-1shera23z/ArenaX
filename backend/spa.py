"""Serve the production Vite bundle with same-origin API routing."""

import re
from pathlib import Path

from fastapi import HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ASSET_CACHE = "public, max-age=31536000, immutable"
CLIENT_ROUTE = re.compile(
    r"(?:|login|signup|(?:tournaments|teams|players)(?:/\d+)?|matches/\d+|app(?:/[^.]+)?)"
)


def install_spa(app, dist: Path):
    if not (dist / "index.html").is_file():
        raise RuntimeError("ArenaX frontend build is missing")

    for folder in ("assets", "brand"):
        app.mount(
            f"/{folder}", StaticFiles(directory=dist / folder), name=f"web-{folder}"
        )

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def frontend(path: str, request: Request):
        if path == "theme.js":
            return FileResponse(dist / path, media_type="text/javascript")
        if not CLIENT_ROUTE.fullmatch(path.rstrip("/")):
            raise HTTPException(404, "Page unavailable")
        if path and "text/html" not in request.headers.get("accept", ""):
            raise HTTPException(404, "Page unavailable")
        return FileResponse(dist / "index.html", media_type="text/html")
