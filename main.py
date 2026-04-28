import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import yaml
from pathlib import Path
from loguru import logger
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from qasync import QEventLoop

from app.window import PetWindow


def load_config() -> dict:
    config_path = Path(__file__).parent / "config.yaml"
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {}


def setup_logging():
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="DEBUG"
    )
    log_dir = Path(__file__).parent / "logs"
    log_dir.mkdir(exist_ok=True)
    logger.add(
        log_dir / "pet_{time:YYYY-MM-DD}.log",
        rotation="00:00",
        retention="7 days",
        encoding="utf-8",
        level="DEBUG"
    )


def main():
    setup_logging()
    logger.info("Starting AI Desktop Pet...")
    
    config = load_config()
    logger.debug(f"Config loaded: {config.get('pet', {}).get('name', 'Unknown')}")
    
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)
    
    window = PetWindow(config)
    window.show()
    
    logger.info("Application started successfully")
    
    with loop:
        loop.run_forever()


if __name__ == "__main__":
    import asyncio
    main()
