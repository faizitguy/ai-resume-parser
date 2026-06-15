"""Centralized loguru logging configuration.

Import the ready-to-use `logger` from this module everywhere:

    from app.utils.logger import logger
    logger.info("message")
"""

import sys

from loguru import logger

from app.config import settings

# Replace loguru's default handler with one honoring LOG_LEVEL and a clean,
# timestamped console format.
logger.remove()
logger.add(
    sys.stderr,
    level=settings.log_level.upper(),
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    ),
    backtrace=True,
    diagnose=False,
)

__all__ = ["logger"]
