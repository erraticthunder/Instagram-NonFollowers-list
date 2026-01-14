"""
Comprehensive error handling utilities for Instagram Follower Analyzer.

This module provides centralized error handling, context management,
and error recovery strategies for the entire application.
"""

import sys
import traceback
from typing import Optional, Dict, Any, Callable, Type
from contextlib import contextmanager
from selenium.common.exceptions import WebDriverException
from requests.exceptions import RequestException

from ..models.exceptions import (
    InstagramAnalyzerError,
    AuthenticationError,
    RateLimitError,
    DataExtractionError,
    ValidationError,
    ConfigurationError,
    WebDriverError,
    NetworkError,
    CaptchaError,
    AccountNotFoundError,
    PrivateAccountError
)
from .logging import (
    get_logger,
    log_error_with_context,
    log_critical_error,
    log_session_event
)
from .retry_handler import RetryHandler, RetryConfig


class ErrorContext:
    """Context information for error handling."""
    
    def __init__(
        self,
        operation: str,
        username: str = "",
        page_url: str = "",
        additional_info: Dict[str, Any] = None
    ):
        """
        Initialize error context.
        
        Args:
            operation: Name of the operation being performed
            username: Instagram username being processed
            page_url: Current page URL
            additional_info: Additional context information
        """
        self.operation = operation
        self.username = username
        self.page_url = page_url
        self.additional_info = additional_info or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary."""
        context = {
            "operation": self.operation,
            "username": self.username,
            "page_url": self.page_url
        }
        context.update(self.additional_info)
        return {k: v for k, v in context.items() if v}


class ErrorHandler:
    """Centralized error handling and recovery."""
    
    def __init__(self):
        """Initialize error handler."""
        self.logger = get_logger()
        self.retry_handler = RetryHandler()
        self.error_counts = {}
        self.recovery_strategies = {}
        self._setup_recovery_strategies()
    
    def _setup_recovery_strategies(self) -> None:
        """Set up error recovery strategies."""
        self.recovery_strategies = {
            AuthenticationError: self._handle_auth_error,
            RateLimitError: self._handle_rate_limit_error,
            CaptchaError: self._handle_captcha_error,
            WebDriverError: self._handle_webdriver_error,
            NetworkError: self._handle_network_error,
            DataExtractionError: self._handle_extraction_error
        }
    
    def handle_error(
        self,
        error: Exception,
        context: ErrorContext,
        attempt_recovery: bool = True
    ) -> bool:
        """
        Handle an error with appropriate logging and recovery.
        
        Args:
            error: The exception that occurred
            context: Error context information
            attempt_recovery: Whether to attempt error recovery
            
        Returns:
            True if error was recovered, False otherwise
        """
        # Log the error with context
        log_error_with_context(error, f"Operation: {context.operation}")
        
        # Track error frequency
        error_type = type(error).__name__
        self.error_counts[error_type] = self.error_counts.get(error_type, 0) + 1
        
        # Attempt recovery if enabled
        if attempt_recovery:
            recovery_func = self.recovery_strategies.get(type(error))
            if recovery_func:
                try:
                    return recovery_func(error, context)
                except Exception as recovery_error:
                    self.logger.error(
                        f"Error recovery failed for {error_type}: {recovery_error}"
                    )
        
        return False
    
    def _handle_auth_error(self, error: AuthenticationError, context: ErrorContext) -> bool:
        """Handle authentication errors."""
        self.logger.warning("Authentication failed, session may need refresh")
        log_session_event("authentication_failed", str(error))
        
        # Clear any cached session data
        # This would integrate with the authentication manager
        return False  # Requires user intervention
    
    def _handle_rate_limit_error(self, error: RateLimitError, context: ErrorContext) -> bool:
        """Handle rate limiting errors."""
        retry_after = getattr(error, 'retry_after', None) or 60
        self.logger.warning(f"Rate limit hit, waiting {retry_after} seconds")
        
        # The retry handler will manage the actual waiting
        return True  # Can be recovered with waiting
    
    def _handle_captcha_error(self, error: CaptchaError, context: ErrorContext) -> bool:
        """Handle captcha challenges."""
        self.logger.error("Captcha challenge detected - manual intervention required")
        
        # Log the page URL for manual inspection
        if context.page_url:
            self.logger.info(f"Captcha page URL: {context.page_url}")
        
        return False  # Requires manual intervention
    
    def _handle_webdriver_error(self, error: WebDriverError, context: ErrorContext) -> bool:
        """Handle WebDriver errors."""
        error_msg = str(error).lower()
        
        # Check for recoverable WebDriver errors
        if any(keyword in error_msg for keyword in ['stale', 'timeout', 'not found']):
            self.logger.warning("Recoverable WebDriver error detected")
            return True  # Can be retried
        
        # Critical WebDriver errors
        if any(keyword in error_msg for keyword in ['crash', 'session', 'connection']):
            self.logger.error("Critical WebDriver error - may need restart")
            return False
        
        return True  # Default to recoverable
    
    def _handle_network_error(self, error: NetworkError, context: ErrorContext) -> bool:
        """Handle network errors."""
        self.logger.warning("Network error detected, will retry with backoff")
        return True  # Network errors are generally recoverable
    
    def _handle_extraction_error(self, error: DataExtractionError, context: ErrorContext) -> bool:
        """Handle data extraction errors."""
        # Check if it's a page structure change
        if "not found" in str(error).lower():
            self.logger.warning("Page element not found - possible structure change")
            return True  # Might work with retry
        
        return False  # Most extraction errors are not recoverable
    
    def get_error_summary(self) -> Dict[str, int]:
        """Get summary of error counts."""
        return self.error_counts.copy()
    
    def reset_error_counts(self) -> None:
        """Reset error counters."""
        self.error_counts.clear()


@contextmanager
def error_handling_context(
    operation: str,
    username: str = "",
    page_url: str = "",
    additional_info: Dict[str, Any] = None,
    reraise: bool = True
):
    """
    Context manager for comprehensive error handling.
    
    Args:
        operation: Name of the operation
        username: Instagram username being processed
        page_url: Current page URL
        additional_info: Additional context information
        reraise: Whether to reraise exceptions after handling
    """
    context = ErrorContext(operation, username, page_url, additional_info)
    error_handler = ErrorHandler()
    
    try:
        yield context
    except Exception as e:
        # Handle the error
        recovered = error_handler.handle_error(e, context)
        
        if not recovered and reraise:
            raise
        elif not recovered:
            # Log that we're suppressing the error
            get_logger().warning(f"Suppressing error in {operation}: {e}")


def safe_execute(
    func: Callable,
    operation_name: str,
    context_info: Dict[str, Any] = None,
    default_return: Any = None,
    reraise: bool = False
) -> Any:
    """
    Safely execute a function with comprehensive error handling.
    
    Args:
        func: Function to execute
        operation_name: Name of the operation for logging
        context_info: Additional context information
        default_return: Value to return if function fails
        reraise: Whether to reraise exceptions
        
    Returns:
        Function result or default_return if failed
    """
    try:
        with error_handling_context(
            operation_name,
            additional_info=context_info,
            reraise=True  # Always reraise from context to handle here
        ):
            return func()
    except Exception as e:
        if reraise:
            raise
        
        get_logger().warning(
            f"Function {func.__name__} failed in {operation_name}, "
            f"returning default: {e}"
        )
        return default_return


def handle_critical_error(
    error: Exception,
    operation: str,
    context: Dict[str, Any] = None,
    exit_code: int = 1
) -> None:
    """
    Handle critical errors that should terminate the application.
    
    Args:
        error: The critical error
        operation: Operation that failed
        context: Additional context
        exit_code: Exit code for application termination
    """
    log_critical_error(error, operation, context)
    
    # Print user-friendly error message
    print(f"\nCritical error in {operation}:")
    print(f"  {str(error)}")
    
    if context:
        print("Context:")
        for key, value in context.items():
            print(f"  {key}: {value}")
    
    print("\nThe application will now exit.")
    print("Please check the log file for detailed error information.")
    
    sys.exit(exit_code)


def convert_exception_to_instagram_error(error: Exception, context: ErrorContext) -> InstagramAnalyzerError:
    """
    Convert generic exceptions to Instagram-specific exceptions.
    
    Args:
        error: Original exception
        context: Error context
        
    Returns:
        Instagram-specific exception
    """
    error_msg = str(error)
    error_lower = error_msg.lower()
    
    # Convert WebDriver exceptions
    if isinstance(error, WebDriverException):
        return WebDriverError(
            f"WebDriver error: {error_msg}",
            f"Operation: {context.operation}, URL: {context.page_url}",
            context.operation
        )
    
    # Convert network exceptions
    if isinstance(error, RequestException):
        return NetworkError(
            f"Network error: {error_msg}",
            f"Operation: {context.operation}",
            getattr(error, 'response', {}).get('status_code') if hasattr(error, 'response') else None
        )
    
    # Convert based on error message content
    if any(keyword in error_lower for keyword in ['timeout', 'connection', 'network']):
        return NetworkError(error_msg, f"Operation: {context.operation}")
    
    if any(keyword in error_lower for keyword in ['authentication', 'login', 'credential']):
        return AuthenticationError(error_msg, f"Operation: {context.operation}")
    
    if any(keyword in error_lower for keyword in ['rate limit', 'too many requests']):
        return RateLimitError(error_msg, f"Operation: {context.operation}")
    
    if any(keyword in error_lower for keyword in ['captcha', 'challenge', 'verify']):
        return CaptchaError(error_msg, f"Operation: {context.operation}")
    
    if any(keyword in error_lower for keyword in ['not found', 'does not exist']):
        if context.username:
            return AccountNotFoundError(context.username, error_msg)
        return DataExtractionError(error_msg, f"Operation: {context.operation}", context.page_url)
    
    if any(keyword in error_lower for keyword in ['private', 'permission']):
        if context.username:
            return PrivateAccountError(context.username, error_msg)
        return DataExtractionError(error_msg, f"Operation: {context.operation}", context.page_url)
    
    # Default to generic Instagram error
    return InstagramAnalyzerError(error_msg, f"Operation: {context.operation}")


# Global error handler instance
global_error_handler = ErrorHandler()