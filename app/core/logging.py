import sys
from pathlib import Path

from loguru import logger

from app.core.config import get_settings


def setup_logging() -> None:
    settings = get_settings()
    log_dir = Path("./logs")
    log_dir.mkdir(exist_ok=True)

    logger.remove()

    # Console (coloré en dev, JSON en prod)
    if settings.is_production:
        logger.add(
            sys.stdout,
            level=settings.app_log_level,
            format="{time:YYYY-MM-DDTHH:mm:ss.SSS}Z | {level} | {name}:{line} | {message}",
            serialize=True,
        )
    else:
        logger.add(
            sys.stdout,
            level=settings.app_log_level,
            format=(
                "<green>{time:HH:mm:ss}</green> | "
                "<level>{level: <8}</level> | "
                "<cyan>{name}</cyan>:<cyan>{line}</cyan> | "
                "{message}"
            ),
            colorize=True,
        )

    # Fichier rotatif
    logger.add(
        log_dir / "doc_agent_{time:YYYY-MM-DD}.log",
        level="INFO",
        rotation="00:00",
        retention="14 days",
        compression="gz",
        format="{time:YYYY-MM-DDTHH:mm:ss} | {level} | {name}:{line} | {message}",
    )

    # Fichier erreurs uniquement
    logger.add(
        log_dir / "errors.log",
        level="ERROR",
        rotation="10 MB",
        retention="30 days",
        backtrace=True,
        diagnose=True,
    )

    logger.info(
        "Logging initialisé",
        env=settings.app_env,
        level=settings.app_log_level,
    )
