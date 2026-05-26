"""Main entry point for the Japan Tourist Attractions application."""

from japan_tourist.config import get_config
from japan_tourist.logging_config import get_logger, setup_logging


def main() -> None:
    """Main entry point."""
    config = get_config()
    setup_logging(level=config.logging.level, use_json=(config.logging.format == "json"))

    logger = get_logger(__name__)
    logger.info("Starting Japan Tourist Attractions Encyclopedia")

    # TODO: Initialize and run the application
    print("Japan Tourist Attractions Encyclopedia - Ready")


if __name__ == "__main__":
    main()
