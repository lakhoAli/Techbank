"""Launch the Job Portal AI Agents web application.

Usage:
    python run.py

Environment variables (optional):
    HOST   - bind address (default 127.0.0.1; use 0.0.0.0 in Docker)
    PORT   - port (default 8000)

Then open http://127.0.0.1:8000 in your browser.
"""

import os

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8000")),
        reload=False,
        log_level="info",
    )
