"""
Central structured logger.

Import LOGGER from here everywhere — never instantiate a logger
directly with logging.getLogger() in application code, so log format
and level stay consistent across every module.
"""

import logging
import sys

from src.core.config import settings

_FMT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FMT = "%Y-%m-%d %H:%M:%S"


def _build_logger(name: str = "nlsql") -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(_FMT, datefmt=_DATE_FMT))
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG if settings.DEBUG else logging.INFO)
    logger.propagate = False
    return logger


LOGGER = _build_logger()
