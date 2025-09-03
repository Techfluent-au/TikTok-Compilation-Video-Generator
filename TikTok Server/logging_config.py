import logging
import sys

def setup_logging():
    """
    Sets up the logging for the application.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler("server.log"),
            logging.StreamHandler(sys.stdout)
        ]
    )
