"""
Tests for retry handler and network error handling.

This module contains tests for the retry logic, exponential backoff,
and Instagram-specific error detection and handling.
"""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException,
    StaleElementReferenceException
)
from requests.exceptions import ConnectionError, Timeout, HTTPError

from instagram_follower_analyzer.utils.retry_handler import (
    RetryConfig,
    RetryHandler,
    InstagramErrorHandler,
    retry_on_network_error,
    handle_instagram_page_errors
)
from instagram_follower_analyzer.models.exceptions import (
    NetworkError,
    RateLimitError,
    CaptchaError,
    DataExtractionError
)


class TestRetryConfig:
    """Tests for RetryConfig class."""
    
    def test_default_config(self):
        """Test default retry configuration."""
        config = RetryConfig()
        assert config.max_attempts == 3
        assert config.base_delay == 1.0
        assert config.max_delay == 60.0
        assert config.exponential_base == 2.0
        assert config.jitter is True
        assert config.backoff_factor == 1.0
    
    def test_custom_config(self):
        """Test custom retry configuration."""
        config = RetryConfig(
            max_attempts=5,
            base_delay=2.0,
            max_delay=120.0,
            exponential_base=3.0,
            jitter=False,
            backoff_factor=1.5
        )
        assert config.max_attempts == 5
        assert config.base_delay == 2.0
        assert config.max_delay == 120.0
        assert config.exponential_base == 3.0
        assert config.jitter is False
        assert config.backoff_factor == 1.5


class TestRetryHandler:
    """Tests for RetryHandler class."""
    
    def test_calculate_delay(self):
        """Test delay calculation with exponential backoff."""
        config = RetryConfig(
            base_delay=1.0,
            exponential_base=2.0,
            max_delay=60.0,
            jitter=False,
            backoff_factor=1.0
        )
        handler = RetryHandler(config)
        
        # Test exponential backoff: 1, 2, 4, 8, 16, ...
        assert handler.calculate_delay(1) == 1.0
        assert handler.calculate_delay(2) == 2.0
        assert handler.calculate_delay(3) == 4.0
        assert handler.calculate_delay(4) == 8.0
    
    def test_calculate_delay_with_max_limit(self):
        """Test delay calculation respects maximum delay."""
        config = RetryConfig(
            base_delay=10.0,
            exponential_base=2.0,
            max_delay=15.0,
            jitter=False
        )
        handler = RetryHandler(config)
        
        # Should be capped at max_delay
        assert handler.calculate_delay(3) == 15.0  # Would be 40.0 without cap
    
    def test_calculate_delay_with_jitter(self):
        """Test delay calculation with jitter."""
        config = RetryConfig(base_delay=10.0, jitter=True)
        handler = RetryHandler(config)
        
        # With jitter, delay should vary slightly
        delays = [handler.calculate_delay(1) for _ in range(10)]
        
        # All delays should be close to base_delay but not identical
        assert all(8.0 <= delay <= 12.0 for delay in delays)
        assert len(set(delays)) > 1  # Should have some variation
    
    def test_should_retry_retryable_exceptions(self):
        """Test that retryable exceptions return True."""
        handler = RetryHandler()
        
        retryable_exceptions = [
            ConnectionError("Connection failed"),
            Timeout("Request timeout"),
            TimeoutException("Element timeout"),
            StaleElementReferenceException("Stale element"),
            NetworkError("Network error"),
            RateLimitError("Rate limited"),
            DataExtractionError("Extraction failed")
        ]
        
        for exception in retryable_exceptions:
            assert handler.should_retry(exception, 1) is True
    
    def test_should_retry_non_retryable_exceptions(self):
        """Test that non-retryable exceptions return False."""
        handler = RetryHandler()
        
        non_retryable_exceptions = [
            CaptchaError("Captcha required"),
            KeyboardInterrupt("User interrupted"),
            SystemExit("System exit")
        ]
        
        for exception in non_retryable_exceptions:
            assert handler.should_retry(exception, 1) is False
    
    def test_should_retry_max_attempts_exceeded(self):
        """Test that max attempts limit is respected."""
        config = RetryConfig(max_attempts=3)
        handler = RetryHandler(config)
        
        # Should not retry when max attempts reached
        assert handler.should_retry(ConnectionError("Test"), 3) is False
        assert handler.should_retry(ConnectionError("Test"), 4) is False
    
    def test_should_retry_webdriver_exceptions(self):
        """Test WebDriver exception retry logic."""
        handler = RetryHandler()
        
        # Retryable WebDriver exceptions
        retryable_webdriver = [
            WebDriverException("timeout occurred"),
            WebDriverException("connection lost"),
            WebDriverException("element not found"),
            WebDriverException("stale element reference")
        ]
        
        for exception in retryable_webdriver:
            assert handler.should_retry(exception, 1) is True
        
        # Non-retryable WebDriver exceptions
        non_retryable_webdriver = [
            WebDriverException("invalid session id"),
            WebDriverException("chrome not reachable")
        ]
        
        for exception in non_retryable_webdriver:
            assert handler.should_retry(exception, 1) is False
    
    def test_should_retry_http_errors(self):
        """Test HTTP error retry logic."""
        handler = RetryHandler()
        
        # Mock HTTP response for server errors (5xx) - should retry
        server_error = HTTPError("Server error")
        server_error.response = Mock()
        server_error.response.status_code = 500
        assert handler.should_retry(server_error, 1) is True
        
        # Mock HTTP response for client errors (4xx) - should not retry
        client_error = HTTPError("Client error")
        client_error.response = Mock()
        client_error.response.status_code = 404
        assert handler.should_retry(client_error, 1) is False
    
    @patch('time.sleep')
    def test_execute_with_retry_success(self, mock_sleep):
        """Test successful execution without retries."""
        handler = RetryHandler()
        
        mock_func = Mock(return_value="success")
        result = handler.execute_with_retry(mock_func, "arg1", kwarg1="value1")
        
        assert result == "success"
        mock_func.assert_called_once_with("arg1", kwarg1="value1")
        mock_sleep.assert_not_called()
    
    @patch('time.sleep')
    def test_execute_with_retry_eventual_success(self, mock_sleep):
        """Test eventual success after retries."""
        config = RetryConfig(max_attempts=3, base_delay=1.0, jitter=False)
        handler = RetryHandler(config)
        
        # Fail twice, then succeed
        mock_func = Mock(side_effect=[
            ConnectionError("Failed"),
            ConnectionError("Failed again"),
            "success"
        ])
        
        result = handler.execute_with_retry(mock_func)
        
        assert result == "success"
        assert mock_func.call_count == 3
        assert mock_sleep.call_count == 2  # Two retries
        
        # Check delay progression: 1.0, 2.0
        expected_delays = [1.0, 2.0]
        actual_delays = [call[0][0] for call in mock_sleep.call_args_list]
        assert actual_delays == expected_delays
    
    @patch('time.sleep')
    def test_execute_with_retry_all_attempts_fail(self, mock_sleep):
        """Test failure after all retry attempts."""
        config = RetryConfig(max_attempts=2)
        handler = RetryHandler(config)
        
        mock_func = Mock(side_effect=ConnectionError("Always fails"))
        
        with pytest.raises(ConnectionError, match="Always fails"):
            handler.execute_with_retry(mock_func)
        
        assert mock_func.call_count == 2
        assert mock_sleep.call_count == 1  # One retry
    
    @patch('time.sleep')
    def test_execute_with_retry_non_retryable_error(self, mock_sleep):
        """Test immediate failure for non-retryable errors."""
        handler = RetryHandler()
        
        mock_func = Mock(side_effect=CaptchaError("Captcha required"))
        
        with pytest.raises(CaptchaError, match="Captcha required"):
            handler.execute_with_retry(mock_func)
        
        assert mock_func.call_count == 1
        mock_sleep.assert_not_called()


class TestRetryDecorator:
    """Tests for retry decorator."""
    
    @patch('time.sleep')
    def test_retry_decorator_success(self, mock_sleep):
        """Test retry decorator with successful function."""
        @retry_on_network_error(max_attempts=3)
        def test_function():
            return "success"
        
        result = test_function()
        assert result == "success"
        mock_sleep.assert_not_called()
    
    @patch('time.sleep')
    def test_retry_decorator_with_retries(self, mock_sleep):
        """Test retry decorator with eventual success."""
        call_count = 0
        
        @retry_on_network_error(max_attempts=3, base_delay=1.0)
        def test_function():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ConnectionError("Network error")
            return "success"
        
        result = test_function()
        assert result == "success"
        assert call_count == 3
        assert mock_sleep.call_count == 2


class TestInstagramErrorHandler:
    """Tests for Instagram-specific error detection."""
    
    def test_detect_rate_limit_in_content(self):
        """Test rate limit detection in page content."""
        handler = InstagramErrorHandler()
        
        rate_limit_pages = [
            "<html>Rate limit exceeded. Please try again later.</html>",
            "<div>Too many requests. Please wait.</div>",
            "<p>Unusual activity detected. Please wait before trying again.</p>",
            "<span>You are temporarily blocked from performing this action.</span>"
        ]
        
        for page_content in rate_limit_pages:
            assert handler.detect_rate_limit(page_content) is True
        
        # Normal page should not trigger rate limit detection
        normal_page = "<html><body>Welcome to Instagram</body></html>"
        assert handler.detect_rate_limit(normal_page) is False
    
    def test_detect_rate_limit_by_status_code(self):
        """Test rate limit detection by HTTP status code."""
        handler = InstagramErrorHandler()
        
        normal_page = "<html>Normal content</html>"
        
        # Rate limit status codes
        assert handler.detect_rate_limit(normal_page, 429) is True
        assert handler.detect_rate_limit(normal_page, 503) is True
        
        # Normal status codes
        assert handler.detect_rate_limit(normal_page, 200) is False
        assert handler.detect_rate_limit(normal_page, 404) is False
    
    def test_detect_captcha(self):
        """Test captcha detection in page content."""
        handler = InstagramErrorHandler()
        
        captcha_pages = [
            "<html>Please complete the captcha to continue</html>",
            "<div>Security check required. Verify you're human.</div>",
            "<p>Prove you're not a robot</p>",
            "<span>challenge_required</span>",
            "<div>checkpoint_required</div>"
        ]
        
        for page_content in captcha_pages:
            assert handler.detect_captcha(page_content) is True
        
        # Test URL-based detection
        captcha_urls = [
            "https://instagram.com/challenge/",
            "https://instagram.com/accounts/challenge/",
            "https://instagram.com/checkpoint/"
        ]
        
        for url in captcha_urls:
            assert handler.detect_captcha("normal content", url) is True
    
    def test_detect_login_required(self):
        """Test login requirement detection."""
        handler = InstagramErrorHandler()
        
        login_pages = [
            "<html>Please log in to continue</html>",
            "<div>Sign in to Instagram</div>",
            "<p>Authentication required</p>"
        ]
        
        for page_content in login_pages:
            assert handler.detect_login_required(page_content) is True
        
        # Test URL-based detection
        login_url = "https://instagram.com/accounts/login/"
        assert handler.detect_login_required("content", login_url) is True
    
    def test_detect_account_not_found(self):
        """Test account not found detection."""
        handler = InstagramErrorHandler()
        
        not_found_pages = [
            "<html>User not found</html>",
            "<div>This page isn't available</div>",
            "<p>Sorry, this page isn't available.</p>",
            "<span>The link you followed may be broken</span>"
        ]
        
        for page_content in not_found_pages:
            assert handler.detect_account_not_found(page_content) is True
    
    def test_detect_private_account(self):
        """Test private account detection."""
        handler = InstagramErrorHandler()
        
        private_pages = [
            "<html>This account is private</html>",
            "<div>Follow to see their photos and videos</div>",
            "<p>User is private</p>",
            "<span>Private account</span>"
        ]
        
        for page_content in private_pages:
            assert handler.detect_private_account(page_content) is True
    
    def test_handle_instagram_error_captcha(self):
        """Test Instagram error handling for captcha."""
        handler = InstagramErrorHandler()
        
        captcha_page = "<html>Please complete the captcha</html>"
        
        with pytest.raises(CaptchaError, match="captcha challenge detected"):
            handler.handle_instagram_error(captcha_page, "https://instagram.com/test")
    
    def test_handle_instagram_error_rate_limit(self):
        """Test Instagram error handling for rate limits."""
        handler = InstagramErrorHandler()
        
        rate_limit_page = "<html>Rate limit exceeded</html>"
        
        with pytest.raises(RateLimitError, match="rate limit exceeded"):
            handler.handle_instagram_error(rate_limit_page, "https://instagram.com/test")
    
    def test_handle_instagram_error_account_not_found(self):
        """Test Instagram error handling for account not found."""
        handler = InstagramErrorHandler()
        
        not_found_page = "<html>User not found</html>"
        
        with pytest.raises(DataExtractionError, match="account not found"):
            handler.handle_instagram_error(not_found_page, "https://instagram.com/test")
    
    def test_handle_instagram_error_private_account(self):
        """Test Instagram error handling for private accounts."""
        handler = InstagramErrorHandler()
        
        private_page = "<html>This account is private</html>"
        
        with pytest.raises(DataExtractionError, match="account is private"):
            handler.handle_instagram_error(private_page, "https://instagram.com/test")
    
    def test_handle_instagram_error_login_required(self):
        """Test Instagram error handling for login requirement."""
        handler = InstagramErrorHandler()
        
        login_page = "<html>Please log in to continue</html>"
        
        with pytest.raises(DataExtractionError, match="login required"):
            handler.handle_instagram_error(login_page, "https://instagram.com/test")
    
    def test_extract_retry_after_minutes(self):
        """Test retry-after time extraction from page content."""
        handler = InstagramErrorHandler()
        
        page_with_minutes = "<html>Please try again in 5 minutes</html>"
        retry_after = handler._extract_retry_after(page_with_minutes)
        assert retry_after == 300  # 5 minutes = 300 seconds
    
    def test_extract_retry_after_seconds(self):
        """Test retry-after time extraction in seconds."""
        handler = InstagramErrorHandler()
        
        page_with_seconds = "<html>Please wait 30 seconds before trying again</html>"
        retry_after = handler._extract_retry_after(page_with_seconds)
        assert retry_after == 30
    
    def test_extract_retry_after_not_found(self):
        """Test retry-after extraction when no time is specified."""
        handler = InstagramErrorHandler()
        
        normal_page = "<html>Some error occurred</html>"
        retry_after = handler._extract_retry_after(normal_page)
        assert retry_after is None


class TestConvenienceFunctions:
    """Tests for convenience functions."""
    
    def test_handle_instagram_page_errors(self):
        """Test convenience function for handling Instagram page errors."""
        captcha_page = "<html>Please complete the captcha</html>"
        
        with pytest.raises(CaptchaError):
            handle_instagram_page_errors(captcha_page, "https://instagram.com/test")
    
    @patch('time.sleep')
    def test_retry_with_exponential_backoff(self, mock_sleep):
        """Test convenience function for retry with exponential backoff."""
        from instagram_follower_analyzer.utils.retry_handler import retry_with_exponential_backoff
        
        call_count = 0
        
        def test_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Network error")
            return "success"
        
        result = retry_with_exponential_backoff(test_function)
        assert result == "success"
        assert call_count == 2
        assert mock_sleep.call_count == 1