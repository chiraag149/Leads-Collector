# ============================================================
# utils/logger.py
# ------------------------------------------------------------
# Sets up a logger that writes to BOTH the terminal AND a file.
# Every other module imports `get_logger()` from here.
# ============================================================

import logging
import os
import sys
from config.settings import LOG_FILE, LOG_LEVEL


def get_logger(name: str = "linkedin_scraper") -> logging.Logger:
    """
    Return a logger configured with:
      - Console handler  → coloured output in the terminal
      - File handler     → persistent log saved to logs/scraper.log
    """
    logger = logging.getLogger(name)

    # Avoid adding duplicate handlers if get_logger() is called more than once
    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))

    formatter = logging.Formatter(
        fmt="%(asctime)s  [%(levelname)-8s]  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ── Console handler ──────────────────────────────────────
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # ── File handler ─────────────────────────────────────────
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
