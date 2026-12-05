"""
logger.py  --  shared logging setup.

Logs replace scattered print() calls: every line gets a timestamp and a level
(INFO, WARNING, ERROR), which makes it possible to see what happened and when,
for example how long each LLM call took. Other files do:  from logger import logger
"""
import logging


# Configure the root logger once: show INFO and above, with this line format:
# 2026-12-05 08:49:08,548 | INFO | message
logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(message)s"
    )
)


# A named logger for this application.
logger = logging.getLogger(
    "agent"
)
