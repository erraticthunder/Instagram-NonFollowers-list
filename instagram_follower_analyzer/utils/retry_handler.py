"""
Network error handling and retry logic for Instagram Follower Analyzer.

This module provides comprehensive retry mechanisms with exponential backoff
for handling network failures, Instagram-specific errors, and rate limiting.
"""

import time
import random
from typing import Callable, Any, Optional, Type, Union, List
from functools import wraps
from selenium.common.exceptions import (
    TimeoutException, 
    NoSuchElementException, 
    WebDriverException,
    StaleElementReferenceException
)
from requests.exceptions import (
    RequestException, 
    ConnectionError, 
    Timeout, 
    HTTPError
)

from ..models.exceptions import (
    NetworkError,
    RateLimitError,
    CaptchaError,
    DataExtractionError,
    WebDriverError
)
from .logging import (
    get_logger,
    log_network_retry,
    log_rate_limit_warning,
    log_captcha_detected,
    log_critical_error
)


class RetryConfig:
    """Configuration for retry behavior."""
    
    def __init__(
        self,
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True,
        backoff_factor: float = 1.0
    ):
        """
        Initialize retry configuration.
        
        Args:
            max_attempts: Maximum number of retry attempts
            base_delay: Base delay in seconds before first retry
            max_delay: Maximum delay in seconds between retries
            exponential_base: Base for exponential backoff calculation
            jitter: Whether to add random jitter to delays
            backoff_factor: Multiplier for backoff delays
        """
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.backoff_factor = backoff_factor


class RetryHandler:
    """Handles retry logic with exponential backoff."""
    
    def __init__(self, config: RetryConfig = None):
        """Initialize retry handler with configuration."""
        self.config = config or RetryConfig()
        self.logger = get_logger()
    
    def calculate_delay(self, attempt: int) -> float:
        """
        Calculate delay for the given attempt number.
        
        Args:
            attempt: Current attempt number (1-based)
            
        Returns:
            Delay in seconds
        """
        # Exponential backoff: base_delay * (exponential_base ^ (attempt - 1))
        delay = self.config.base_delay * (
            self.config.exponential_base ** (attempt - 1)
        ) * self.config.backoff_factor
        
        # Cap at maximum delay
        delay = min(delay, self.config.max_delay)
        
        # Add jitter to prevent thundering herd
        if self.config.jitter:
            jitter_range = delay * 0.1  # 10% jitter
            delay += random.uniform(-jitter_range, jitter_range)
        
        return max(0, delay)
    
    def should_retry(self, exception: Exception, attempt: int) -> bool:
        """
        Determine if an exception should trigger a retry.
        
        Args:
            exception: The exception that occurred
            attempt: Current attempt number
            
        Returns:
            True if should retry, False otherwise
        """
        if attempt >= self.config.max_attempts:
            return False
        
        # Network-related exceptions that should be retried
        retryable_exceptions = (
            ConnectionError,
            Timeout,
            TimeoutException,
            StaleElementReferenceException,
            NetworkError
        )
        
        # Instagram-specific exceptions that should be retried
        instagram_retryable = (
            RateLimitError,
            DataExtractionError
        )
        
        # Don't retry certain exceptions
        non_retryable = (
            CaptchaError,  # Requires manual intervention
            KeyboardInterrupt,  # User interruption
            SystemExit  # System shutdown
        )
        
        if isinstance(exception, non_retryable):
            return False
        
        if isinstance(exception, (retryable_exceptions + instagram_retryable)):
            return True
        
        # For WebDriverException, check the message for specific errors
        if isinstance(exception, WebDriverException):
            error_msg = str(exception).lower()
            retryable_messages = [
                'timeout',
                'connection',
                'network',
                'stale element',
                'element not found',
                'no such element'
            ]
            return any(msg in error_msg for msg in retryable_messages)
        
        # For HTTPError, retry on server errors (5xx) but not client errors (4xx)
        if isinstance(exception, HTTPError):
            if hasattr(exception, 'response') and exception.response:
                return 500 <= exception.response.status_code < 600
        
        return False
    
    def execute_with_retry(
        self, 
        func: Callable, 
        *args, 
        **kwargs
    ) -> Any:
        """
        Execute a function with retry logic.
        
        Args:
            func: Function to execute
            *args: Positional arguments for the function
            **kwargs: Keyword arguments for the function
            
        Returns:
            Function result
            
        Raises:
            The last exception if all retries fail
        """
        last_exception = None
        
        for attempt in range(1, self.config.max_attempts + 1):
            try:
                return func(*args, **kwargs)
            
            except Exception as e:
                last_exception = e
                
                if not self.should_retry(e, attempt):
                    # Log critical error for non-retryable exceptions
                    if attempt == 1:  # Only log on first attempt to avoid spam
                        log_critical_error(
                            e, 
                            getattr(func, '__name__', str(func)),
                            {"attempt": attempt, "max_attempts": self.config.max_attempts}
                        )
                    raise
                
                if attempt < self.config.max_attempts:
                    delay = self.calculate_delay(attempt)
                    log_network_retry(
                        attempt, 
                        self.config.max_attempts, 
                        str(e), 
                        delay
                    )
                    time.sleep(delay)
                else:
                    # Final attempt failed
                    log_critical_error(
                        e,
                        f"{func.__name__}",
                        {"final_attempt": attempt, "max_attempts": self.config.max_attempts}
                    )
        
        # All retries exhausted
        raise last_exception


def retry_on_network_error(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_base: float = 2.0
):
    """
    Decorator for automatic retry on network errors.
    
    Args:
        max_attempts: Maximum number of retry attempts
        base_delay: Base delay in seconds
        max_delay: Maximum delay in seconds
        exponential_base: Base for exponential backoff
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            config = RetryConfig(
                max_attempts=max_attempts,
                base_delay=base_delay,
                max_delay=max_delay,
                exponential_base=exponential_base
            )
            handler = RetryHandler(config)
            return handler.execute_with_retry(func, *args, **kwargs)
        
        return wrapper
    return decorator


class InstagramErrorHandler:
    """Handles Instagram-specific errors and responses."""
    
    def __init__(self):
        """Initialize Instagram error handler."""
        self.logger = get_logger()
    
    def detect_rate_limit(self, page_source: str, response_code: int = None) -> bool:
        """
        Detect if Instagram is rate limiting requests.
        
        Args:
            page_source: HTML page source
            response_code: HTTP response code
            
        Returns:
            True if rate limiting detected
        """
        rate_limit_indicators = [
            "rate limit",
            "too many requests",
            "please wait",
            "try again later",
            "temporarily blocked",
            "unusual activity"
        ]
        
        page_lower = page_source.lower()
        
        # Check for rate limit indicators in page content
        if any(indicator in page_lower for indicator in rate_limit_indicators):
            return True
        
        # Check HTTP status codes
        if response_code in [429, 503]:  # Too Many Requests, Service Unavailable
            return True
        
        return False
    
    def detect_captcha(self, page_source: str, current_url: str = "") -> bool:
        """
        Detect if Instagram is showing a captcha challenge.
        
        Args:
            page_source: HTML page source
            current_url: Current page URL
            
        Returns:
            True if captcha detected
        """
        captcha_indicators = [
            "captcha",
            "security check",
            "verify you're human",
            "prove you're not a robot",
            "challenge_required",
            "checkpoint_required"
        ]
        
        # URL patterns that indicate captcha/challenge pages
        captcha_url_patterns = [
            "/challenge/",
            "/checkpoint/",
            "challenge_required",
            "checkpoint_required"
        ]
        
        page_lower = page_source.lower()
        url_lower = current_url.lower()
        
        # Check for captcha indicators in page content
        if any(indicator in page_lower for indicator in captcha_indicators):
            log_captcha_detected(current_url)
            return True
        
        # Check for captcha URL patterns
        if any(pattern in url_lower for pattern in captcha_url_patterns):
            log_captcha_detected(current_url)
            return True
        
        return False
    
    def detect_login_required(self, page_source: str, current_url: str = "") -> bool:
        """
        Detect if Instagram requires login.
        
        Args:
            page_source: HTML page source
            current_url: Current page URL
            
        Returns:
            True if login required
        """
        login_indicators = [
            "log in",
            "sign in",
            "login",
            "authentication required",
            "/accounts/login/"
        ]
        
        page_lower = page_source.lower()
        url_lower = current_url.lower()
        
        return any(indicator in page_lower or indicator in url_lower 
                  for indicator in login_indicators)
    
    def detect_account_not_found(self, page_source: str) -> bool:
        """
        Detect if the requested account was not found.
        
        Args:
            page_source: HTML page source
            
        Returns:
            True if account not found
        """
        not_found_indicators = [
            "user not found",
            "page not found",
            "this page isn't available",
            "sorry, this page isn't available",
            "the link you followed may be broken"
        ]
        
        page_lower = page_source.lower()
        return any(indicator in page_lower for indicator in not_found_indicators)
    
    def detect_private_account(self, page_source: str) -> bool:
        """
        Detect if the account is private and not accessible.
        
        Args:
            page_source: HTML page source
            
        Returns:
            True if private account detected
        """
        private_indicators = [
            "this account is private",
            "follow to see their photos",
            "user is private",
            "private account"
        ]
        
        page_lower = page_source.lower()
        return any(indicator in page_lower for indicator in private_indicators)
    
    def handle_instagram_error(
        self, 
        page_source: str, 
        current_url: str = "",
        response_code: int = None
    ) -> None:
        """
        Analyze page content and raise appropriate Instagram-specific exceptions.
        
        Args:
            page_source: HTML page source
            current_url: Current page URL
            response_code: HTTP response code
            
        Raises:
            Appropriate Instagram-specific exception
        """
        if self.detect_captcha(page_source, current_url):
            raise CaptchaError("Instagram captcha challenge detected", current_url)
        
        if self.detect_rate_limit(page_source, response_code):
            # Extract retry-after time if available
            retry_after = self._extract_retry_after(page_source)
            raise RateLimitError(
                "Instagram rate limit exceeded", 
                f"Page: {current_url}",
                retry_after
            )
        
        if self.detect_account_not_found(page_source):
            raise DataExtractionError(
                "Instagram account not found",
                f"Page: {current_url}",
                current_url
            )
        
        if self.detect_private_account(page_source):
            raise DataExtractionError(
                "Instagram account is private",
                f"Page: {current_url}",
                current_url
            )
        
        if self.detect_login_required(page_source, current_url):
            raise DataExtractionError(
                "Instagram login required",
                f"Page: {current_url}",
                current_url
            )
    
    def _extract_retry_after(self, page_source: str) -> Optional[int]:
        """
        Extract retry-after time from page content.
        
        Args:
            page_source: HTML page source
            
        Returns:
            Retry-after time in seconds, or None if not found
        """
        import re
        
        # Look for common retry-after patterns
        patterns = [
            r"try again in (\d+) minutes?",
            r"wait (\d+) minutes?",
            r"please wait (\d+) seconds?",
            r"retry after (\d+)"
        ]
        
        page_lower = page_source.lower()
        
        for pattern in patterns:
            match = re.search(pattern, page_lower)
            if match:
                time_value = int(match.group(1))
                # Convert minutes to seconds if needed
                if "minute" in pattern:
                    time_value *= 60
                return time_value
        
        return None


# Global instances for easy access
default_retry_handler = RetryHandler()
instagram_error_handler = InstagramErrorHandler()


def handle_instagram_page_errors(page_source: str, current_url: str = "") -> None:
    """
    Convenience function to handle Instagram page errors.
    
    Args:
        page_source: HTML page source
        current_url: Current page URL
    """
    instagram_error_handler.handle_instagram_error(page_source, current_url)


def retry_with_exponential_backoff(func: Callable, *args, **kwargs) -> Any:
    """
    Convenience function to retry a function with default exponential backoff.
    
    Args:
        func: Function to execute
        *args: Positional arguments
        **kwargs: Keyword arguments
        
    Returns:
        Function result
    """
    return default_retry_handler.execute_with_retry(func, *args, **kwargs)