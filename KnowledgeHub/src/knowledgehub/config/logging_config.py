"""Simple logging setup."""

import logging

from knowledgehub.config.settings import get_settings


def configure_logging() -> logging.Logger:
    level = getattr(logging, get_settings().LOG_LEVEL.upper(), logging.INFO)
    logging.basicConfig(level=level, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    return logging.getLogger("knowledgehub")
