import logging
import sys

def setup_logging(level=logging.INFO) -> logging.Logger:
    """Configure and return the root package logger directing logs to sys.stderr."""
    logger = logging.getLogger("scraper")
    if not logger.handlers:
        logger.setLevel(level)
        handler = logging.StreamHandler(sys.stderr)
        formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger

logger = setup_logging()
