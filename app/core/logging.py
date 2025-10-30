import os
from loguru import logger

LOG_DIR = os.path.join(os.getcwd(), "logs")
LOG_FILE = os.path.join(LOG_DIR, "deployer.log")


def configure_logging() -> None:
	os.makedirs(LOG_DIR, exist_ok=True)
	logger.remove()
	logger.add(
		LOG_FILE,
		rotation="20 MB",
		retention="14 days",
		compression="zip",
		enqueue=True,
		backtrace=False,
		diagnose=False,
		level="INFO",
	)
	logger.add(
		lambda msg: print(msg, end=""),
		level="INFO",
	)
