"""Logging utilities for Instagram Follower Analyzer."""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional

import colorlog

from ..config.settings import LoggingConfig


class InstagramAnalyzerLogger:
    """Custom logger for Instagram Follower Analyzer."""
    
    def __init__(self, name: str = "instagram_analyzer"):
        self.name = name
        self.logger = logging.getLogger(name)
        self._configured = False
    
    def configure(self, config: LoggingConfig) -> None:
        """Configure the logger with the provided settings."""
        if self._configured:
            return
        
        # Clear any existing handlers
        self.logger.handlers.clear()
        
        # Set logging level
        level = getattr(logging, config.level.upper(), logging.INFO)
        self.logger.setLevel(level)
        
        # Create formatters
        console_formatter = colorlog.ColoredFormatter(
            '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            log_colors={
                'DEBUG': 'cyan',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'red,bg_white',
            }
        )
        
        file_formatter = logging.Formatter(
            config.format,
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(console_formatter)
        console_handler.setLevel(level)
        self.logger.addHandler(console_handler)
        
        # File handler (if specified)
        if config.file:
            log_file = Path(config.file)
            log_file.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=config.max_file_size,
                backupCount=config.backup_count,
                encoding='utf-8'
            )
            file_handler.setFormatter(file_formatter)
            file_handler.setLevel(level)
            self.logger.addHandler(file_handler)
        
        self._configured = True
    
    def get_logger(self) -> logging.Logger:
        """Get the configured logger instance."""
        return self.logger


# Global logger instance
_logger_instance: Optional[InstagramAnalyzerLogger] = None


def get_logger(name: str = "instagram_analyzer") -> logging.Logger:
    """Get a logger instance with the specified name."""
    global _logger_instance
    
    if _logger_instance is None:
        _logger_instance = InstagramAnalyzerLogger(name)
    
    return _logger_instance.get_logger()


def configure_logging(config: LoggingConfig, name: str = "instagram_analyzer") -> None:
    """Configure the global logger with the provided settings."""
    global _logger_instance
    
    if _logger_instance is None:
        _logger_instance = InstagramAnalyzerLogger(name)
    
    _logger_instance.configure(config)


def log_function_call(func_name: str, args: tuple = (), kwargs: dict = None) -> None:
    """Log a function call with its arguments."""
    logger = get_logger()
    kwargs = kwargs or {}
    
    args_str = ", ".join(str(arg) for arg in args)
    kwargs_str = ", ".join(f"{k}={v}" for k, v in kwargs.items())
    
    all_args = []
    if args_str:
        all_args.append(args_str)
    if kwargs_str:
        all_args.append(kwargs_str)
    
    args_display = ", ".join(all_args)
    logger.debug(f"Calling {func_name}({args_display})")


def log_execution_time(func_name: str, execution_time: float) -> None:
    """Log the execution time of a function."""
    logger = get_logger()
    logger.debug(f"{func_name} executed in {execution_time:.2f} seconds")


def log_error_with_context(error: Exception, context: str = "") -> None:
    """Log an error with additional context information."""
    logger = get_logger()
    
    error_msg = f"Error: {str(error)}"
    if context:
        error_msg = f"{context} - {error_msg}"
    
    logger.error(error_msg, exc_info=True)


def log_rate_limit_warning(delay: float, attempt: int, max_attempts: int) -> None:
    """Log a rate limiting warning."""
    logger = get_logger()
    logger.warning(
        f"Rate limit encountered. Waiting {delay:.1f}s before retry "
        f"(attempt {attempt}/{max_attempts})"
    )


def log_scraping_progress(current: int, total: int, item_type: str = "items") -> None:
    """Log scraping progress."""
    logger = get_logger()
    percentage = (current / total) * 100 if total > 0 else 0
    logger.info(f"Scraped {current}/{total} {item_type} ({percentage:.1f}%)")


def log_authentication_status(success: bool, username: str = "") -> None:
    """Log authentication status."""
    logger = get_logger()
    
    if success:
        user_info = f" for user {username}" if username else ""
        logger.info(f"Authentication successful{user_info}")
    else:
        logger.error("Authentication failed")


def log_analysis_results(following_count: int, followers_count: int, non_reciprocal_count: int) -> None:
    """Log analysis results summary."""
    logger = get_logger()
    logger.info(
        f"Analysis complete: {following_count} following, {followers_count} followers, "
        f"{non_reciprocal_count} non-reciprocal followers"
    )


def log_data_collection_start(username: str, data_type: str) -> None:
    """Log the start of data collection."""
    logger = get_logger()
    logger.info(f"Starting {data_type} collection for user: {username}")


def log_data_collection_complete(username: str, data_type: str, count: int, duration: float) -> None:
    """Log completion of data collection."""
    logger = get_logger()
    logger.info(f"Completed {data_type} collection for {username}: {count} items in {duration:.2f}s")


def log_pagination_progress(page: int, total_items: int, data_type: str) -> None:
    """Log pagination progress during data collection."""
    logger = get_logger()
    logger.debug(f"Processing page {page} of {data_type}, collected {total_items} items so far")


def log_webdriver_action(action: str, element: str = "", success: bool = True) -> None:
    """Log WebDriver actions for debugging."""
    logger = get_logger()
    status = "SUCCESS" if success else "FAILED"
    element_info = f" on element '{element}'" if element else ""
    logger.debug(f"WebDriver {action}{element_info}: {status}")


def log_network_retry(attempt: int, max_attempts: int, error: str, delay: float) -> None:
    """Log network retry attempts."""
    logger = get_logger()
    logger.warning(
        f"Network error on attempt {attempt}/{max_attempts}: {error}. "
        f"Retrying in {delay:.1f}s"
    )


def log_configuration_loaded(config_source: str, config_path: str = "") -> None:
    """Log successful configuration loading."""
    logger = get_logger()
    source_info = f" from {config_path}" if config_path else ""
    logger.info(f"Configuration loaded from {config_source}{source_info}")


def log_session_event(event: str, details: str = "") -> None:
    """Log session-related events."""
    logger = get_logger()
    detail_info = f": {details}" if details else ""
    logger.info(f"Session {event}{detail_info}")


def log_validation_error(field: str, value: str, reason: str) -> None:
    """Log data validation errors."""
    logger = get_logger()
    logger.error(f"Validation failed for field '{field}' with value '{value}': {reason}")


def log_captcha_detected(page_url: str = "") -> None:
    """Log captcha detection."""
    logger = get_logger()
    url_info = f" on page {page_url}" if page_url else ""
    logger.warning(f"Captcha challenge detected{url_info}. Manual intervention may be required.")


def log_account_status(username: str, is_private: bool, is_verified: bool, follower_count: int = None) -> None:
    """Log account status information."""
    logger = get_logger()
    status_parts = []
    if is_private:
        status_parts.append("private")
    if is_verified:
        status_parts.append("verified")
    
    status = ", ".join(status_parts) if status_parts else "public"
    follower_info = f", {follower_count} followers" if follower_count is not None else ""
    
    logger.info(f"Account @{username}: {status}{follower_info}")


def log_filter_applied(filter_name: str, before_count: int, after_count: int) -> None:
    """Log filter application results."""
    logger = get_logger()
    filtered_count = before_count - after_count
    logger.info(f"Applied {filter_name} filter: {filtered_count} items filtered out ({before_count} -> {after_count})")


def log_report_generation(format_type: str, output_path: str, item_count: int) -> None:
    """Log report generation."""
    logger = get_logger()
    logger.info(f"Generated {format_type} report with {item_count} items: {output_path}")


def log_memory_usage(operation: str, memory_mb: float) -> None:
    """Log memory usage for performance monitoring."""
    logger = get_logger()
    logger.debug(f"Memory usage after {operation}: {memory_mb:.1f} MB")


def log_critical_error(error: Exception, operation: str, context: dict = None) -> None:
    """Log critical errors that cause operation failure."""
    logger = get_logger()
    context_info = ""
    if context:
        context_items = [f"{k}={v}" for k, v in context.items()]
        context_info = f" (Context: {', '.join(context_items)})"
    
    logger.critical(f"Critical error in {operation}{context_info}: {str(error)}", exc_info=True)