import logging
import sys
from typing import Optional

def setup_logger(name: str = "forex_bot", level: int = logging.INFO) -> logging.Logger:
    """
    Configures and returns a logger with a standard format.
    """
    logger = logging.getLogger(name)
    
    # If logger already has handlers, assume it's already configured
    if logger.handlers:
        return logger
        
    logger.setLevel(level)
    
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File Handler (optional, could be added here)
    
    return logger

# Create a default logger instance for easy import
logger = setup_logger()
