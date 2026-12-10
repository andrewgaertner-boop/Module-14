"""
Playwright settings used by pytest-playwright.
E2E tests expect the FastAPI app to already be running at E2E_BASE_URL.
"""

import os

BASE_URL = os.getenv("E2E_BASE_URL", "http://127.0.0.1:8000")
