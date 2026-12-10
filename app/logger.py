"""
logger.py
---------
Singleton logger that writes application events to logs/app.log.
"""

import logging
from pathlib import Path


class AppLogger:
    """Singleton logger for the FastAPI application."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AppLogger, cls).__new__(cls)
            cls._instance._setup()
        return cls._instance

    def _setup(self):
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        log_file = log_dir / "app.log"

        self.logger = logging.getLogger("AppLogger")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False

        for handler in list(self.logger.handlers):
            self.logger.removeHandler(handler)

        file_handler = logging.FileHandler(
            log_file, mode="a", encoding="utf-8", delay=False
        )
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        )
        file_handler.setLevel(logging.INFO)

        if not log_file.exists():
            log_file.touch()

        self.logger.addHandler(file_handler)
        self.logger.info("Logger initialized.")
        file_handler.flush()

    def get_logger(self):
        return self.logger


logger = AppLogger().get_logger()
