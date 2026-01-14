"""Tests for logging utilities."""

import pytest
import logging
import tempfile
from pathlib import Path

from instagram_follower_analyzer.utils.logging import (
    InstagramAnalyzerLogger,
    get_logger,
    configure_logging,
    log_function_call,
    log_execution_time,
    log_error_with_context
)
from instagram_follower_analyzer.config.settings import LoggingConfig


class TestInstagramAnalyzerLogger:
    """Test custom logger functionality."""
    
    def test_logger_creation(self):
        """Test logger instance creation."""
        logger_instance = InstagramAnalyzerLogger("test_logger")
        assert logger_instance.name == "test_logger"
        assert isinstance(logger_instance.get_logger(), logging.Logger)
    
    def test_logger_configuration(self):
        """Test logger configuration."""
        config = LoggingConfig(level="DEBUG", file=None)
        logger_instance = InstagramAnalyzerLogger("test_config")
        
        logger_instance.configure(config)
        logger = logger_instance.get_logger()
        
        assert logger.level == logging.DEBUG
        assert len(logger.handlers) == 1  # Console handler only
    
    def test_logger_with_file_handler(self):
        """Test logger configuration with file handler."""
        with tempfile.NamedTemporaryFile(suffix='.log', delete=False) as f:
            log_file = f.name
        
        try:
            config = LoggingConfig(level="INFO", file=log_file)
            logger_instance = InstagramAnalyzerLogger("test_file")
            
            logger_instance.configure(config)
            logger = logger_instance.get_logger()
            
            assert len(logger.handlers) == 2  # Console and file handlers
            
            # Test logging to file
            logger.info("Test message")
            
            # Close handlers to release file lock on Windows
            for handler in logger.handlers:
                if hasattr(handler, 'close'):
                    handler.close()
            
            # Check if file was created and contains the message
            log_path = Path(log_file)
            assert log_path.exists()
            
            content = log_path.read_text()
            assert "Test message" in content
            
        finally:
            # Clear handlers before deleting file
            logger = logging.getLogger("test_file")
            for handler in logger.handlers[:]:
                handler.close()
                logger.removeHandler(handler)
            Path(log_file).unlink(missing_ok=True)


class TestLoggingUtilities:
    """Test logging utility functions."""
    
    def test_get_logger(self):
        """Test getting logger instance."""
        logger = get_logger("test_util")
        assert isinstance(logger, logging.Logger)
    
    def test_log_function_call(self, caplog):
        """Test function call logging."""
        with caplog.at_level(logging.DEBUG):
            log_function_call("test_function", (1, 2), {"key": "value"})
        
        assert "Calling test_function(1, 2, key=value)" in caplog.text
    
    def test_log_execution_time(self, caplog):
        """Test execution time logging."""
        with caplog.at_level(logging.DEBUG):
            log_execution_time("test_function", 1.23)
        
        assert "test_function executed in 1.23 seconds" in caplog.text
    
    def test_log_error_with_context(self, caplog):
        """Test error logging with context."""
        error = ValueError("Test error")
        
        with caplog.at_level(logging.ERROR):
            log_error_with_context(error, "Test context")
        
        assert "Test context - Error: Test error" in caplog.text