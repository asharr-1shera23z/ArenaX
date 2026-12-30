"""Start the single-worker Render process on the platform-assigned port."""

import os

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "10000")),
        workers=1,
        proxy_headers=False,
        access_log=False,
        limit_concurrency=32,
    )
