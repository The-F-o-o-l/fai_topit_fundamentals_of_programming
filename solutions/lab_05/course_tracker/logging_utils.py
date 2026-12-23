"""Настройка логирования и декораторы для сервисных операций."""

import logging
from functools import wraps
from pathlib import Path


def setup_logging(log_path: Path) -> logging.Logger:
    """Настраивает логгер приложения с записью в файл."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("course_tracker")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.FileHandler(log_path, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


def log_action(func):
    """Декоратор, записывающий в лог вызов, успех и ошибку функции."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        logger = logging.getLogger("course_tracker")
        logger.info("Вызов %s", func.__name__)
        try:
            result = func(*args, **kwargs)
            logger.info("Успех %s", func.__name__)
            return result
        except Exception as exc:
            logger.error("Ошибка в %s: %s", func.__name__, exc)
            raise
    return wrapper