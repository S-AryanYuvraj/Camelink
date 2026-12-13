"""Vercel entrypoint for the public demo.

The real app lives in backend/app. This file only puts backend/ on the
path and re-exports the FastAPI app so Vercel's Python runtime can serve
it. Demo behaviour itself is switched on with PUBLIC_DEMO=1 in the
environment, never by this file.
"""

import os
import sys

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend")
)

from app.main import app  # noqa: E402,F401
