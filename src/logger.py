# Logging utilities for the algorithmic-architecture-visualizer

import logging
import sys
from typing import Optional

from .config import config


class ColoredFormatter(logging.Formatter):
    """A formatter that adds color to log levels for better readability in console."""

    # ANSI escape codes for colors
    COLORS = {
        'DEBUG': '\033[94m',  # Blue
        'INFO': '\033[92m',   # Green
        'WARNING': '\033[93m',  # Yellow
        'ERROR': '\033[91m',   # Red
        'CRITICAL': '\033[91m\033[1m'  # Bold Red
    }
    RESET = '\033[0m'

    def format(self, record):
        """Format a log record with color."""
        if sys.stdout.isatty():  # Only add color if output is a terminal
            log_color = self.COLORS.get(record.levelname, '')
            record.levelname = f"{log_color}{record.levelname}{self.RESET}"
        return super().format(record)


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """Get a configured logger instance.

    Args:
        name: Name of the logger. If None, the root logger is returned.

    Returns:
        A configured logger instance.
    """
    logger = logging.getLogger(name)

    # If logger already has handlers, it's already configured
    if logger.handlers:
        return logger

    # Determine log level from configuration
    log_level = logging.INFO
    if config.debug:
        log_level = logging.DEBUG

    logger.setLevel(log_level)

    # Create console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)

    # Create formatter
    if config.debug:
        format_str = '[%(asctime)s] %(levelname)-8s %(name)s - %(message)s (%(filename)s:%(lineno)d)'
    else:
        format_str = '[%(asctime)s] %(levelname)-8s - %(message)s'

    if sys.stdout.isatty():
        formatter = ColoredFormatter(format_str)
    else:
        formatter = logging.Formatter(format_str)

    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger


# Configure the root logger at import time
root_logger = get_logger('aav')


def log_function_call(func):
    """Decorator to log function calls for debugging purposes.

    Args:
        func: The function to decorate.

    Returns:
        The wrapped function with logging added.
    """
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        logger.debug(f"Calling {func.__name__} with args={args}, kwargs={kwargs}")
        try:
            result = func(*args, **kwargs)
            logger.debug(f"{func.__name__} completed successfully")
            return result
        except Exception as e:
            logger.error(f"{func.__name__} raised an exception: {str(e)}")
            raise

    return wrapper


def set_log_level(level: str) -> None:
    """Set the log level for all loggers.

    Args:
        level: The log level to set (DEBUG, INFO, WARNING, ERROR, CRITICAL).
    """
    level_map = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR,
        'CRITICAL': logging.CRITICAL
    }

    if level.upper() not in level_map:
        root_logger.warning(f"Invalid log level: {level}. Using INFO instead.")
        log_level = logging.INFO
    else:
        log_level = level_map[level.upper()]

    # Update all loggers
    for name in logging.Logger.manager.loggerDict:
        if isinstance(logging.Logger.manager.loggerDict[name], logging.Logger):
            logging.getLogger(name).setLevel(log_level)

    root_logger.info(f"Log level set to {level}")
