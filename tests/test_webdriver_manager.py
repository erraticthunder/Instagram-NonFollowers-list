"""
Property-based and unit tests for WebDriverManager.

This module contains tests for the WebDriverManager class, including
property-based tests for rate limiting behavior and unit tests for
core functionality.
"""

import time
import pytest
from unittest.mock import Mock, patch, MagicMock
from hypothesis import given, strategies as st, settings
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By

from instagram_follower_analyzer.utils.webdriver_manager import WebDriverManager
from instagram_follower_analyzer.models.exceptions import RateLimitError, DataExtractionError


class TestWebDriverManagerProperties:
    """Property-based tests for WebDriverManager."""
    
    @given(
        delay_multiplier=st.floats(min_value=0.1, max_value=5.0),
        retry_count=st.integers(min_value=0, max_value=2)
    )
    @settings(max_examples=100, deadline=None)
    def test_rate_limiting_response(self, delay_multiplier, retry_count):
        """
        Property 5: Rate Limiting Response
        For any rate limiting scenario, the system should implement exponential backoff 
        and continue processing after appropriate delays.
        
        **Feature: instagram-follower-analyzer, Property 5: Rate Limiting Response**
        **Validates: Requirements 2.3, 3.3**
        """
        manager = WebDriverManager(delay_range=(0.1, 0.2))  # Short delays for testing
        manager._retry_count = retry_count
        
        start_time = time.time()
        
        with patch('time.sleep') as mock_sleep:
            try:
                manager.handle_rate_limiting(delay_multiplier)
                
                # Verify sleep was called with appropriate delay
                assert mock_sleep.called
                called_delay = mock_sleep.call_args[0][0]
                
                # Verify exponential backoff calculation
                base_delay = 0.2  # Max of delay_range
                expected_min_delay = 0.1 * delay_multiplier * (2 ** retry_count)
                expected_max_delay = base_delay * delay_multiplier * (2 ** retry_count)
                
                assert expected_min_delay <= called_delay <= expected_max_delay
                
                # Verify retry count was incremented
                assert manager._retry_count == retry_count + 1
                
            except RateLimitError:
                # Should only raise if retry count exceeds maximum
                assert retry_count >= manager._max_retries


class TestWebDriverManagerUnit:
    """Unit tests for WebDriverManager core functionality."""
    
    def test_initialization_with_defaults(self):
        """Test WebDriverManager initialization with default parameters."""
        manager = WebDriverManager()
        
        assert manager.headless is True
        assert manager.timeout == 30
        assert manager.delay_range == (1.0, 3.0)
        assert manager._driver is None
        assert manager._retry_count == 0
        assert manager._max_retries == 3
    
    def test_initialization_with_custom_params(self):
        """Test WebDriverManager initialization with custom parameters."""
        custom_user_agent = "Custom User Agent"
        manager = WebDriverManager(
            headless=False,
            user_agent=custom_user_agent,
            timeout=60,
            delay_range=(2.0, 5.0)
        )
        
        assert manager.headless is False
        assert manager.user_agent == custom_user_agent
        assert manager.timeout == 60
        assert manager.delay_range == (2.0, 5.0)
    
    def test_default_user_agent(self):
        """Test default user agent generation."""
        manager = WebDriverManager()
        user_agent = manager._get_default_user_agent()
        
        assert "Mozilla/5.0" in user_agent
        assert "Chrome" in user_agent
        assert "Safari" in user_agent
    
    def test_chrome_options_creation(self):
        """Test Chrome options creation with anti-detection settings."""
        manager = WebDriverManager(headless=True, user_agent="Test Agent")
        options = manager._create_chrome_options()
        
        # Check that options are properly configured
        assert "--headless" in options.arguments
        assert "--user-agent=Test Agent" in options.arguments
        assert "--no-sandbox" in options.arguments
        assert "--disable-blink-features=AutomationControlled" in options.arguments
    
    @patch('instagram_follower_analyzer.utils.webdriver_manager.ChromeDriverManager')
    @patch('instagram_follower_analyzer.utils.webdriver_manager.webdriver.Chrome')
    def test_get_driver_success(self, mock_chrome, mock_driver_manager):
        """Test successful WebDriver creation."""
        mock_driver_instance = Mock()
        mock_chrome.return_value = mock_driver_instance
        mock_driver_manager.return_value.install.return_value = "/path/to/chromedriver"
        
        manager = WebDriverManager()
        driver = manager.get_driver()
        
        assert driver == mock_driver_instance
        assert manager._driver == mock_driver_instance
        mock_chrome.assert_called_once()
        mock_driver_instance.execute_script.assert_called_once()
    
    @patch('instagram_follower_analyzer.utils.webdriver_manager.ChromeDriverManager')
    @patch('instagram_follower_analyzer.utils.webdriver_manager.webdriver.Chrome')
    def test_get_driver_failure(self, mock_chrome, mock_driver_manager):
        """Test WebDriver creation failure."""
        mock_chrome.side_effect = Exception("Driver creation failed")
        
        manager = WebDriverManager()
        
        with pytest.raises(WebDriverException, match="WebDriver initialization failed"):
            manager.get_driver()
    
    def test_close_driver_success(self):
        """Test successful WebDriver cleanup."""
        manager = WebDriverManager()
        mock_driver = Mock()
        manager._driver = mock_driver
        
        manager.close_driver()
        
        mock_driver.quit.assert_called_once()
        assert manager._driver is None
    
    def test_close_driver_with_error(self):
        """Test WebDriver cleanup with error."""
        manager = WebDriverManager()
        mock_driver = Mock()
        mock_driver.quit.side_effect = Exception("Quit failed")
        manager._driver = mock_driver
        
        # Should not raise exception, just log warning
        manager.close_driver()
        assert manager._driver is None
    
    def test_wait_for_element_no_driver(self):
        """Test wait_for_element when driver not initialized."""
        manager = WebDriverManager()
        
        with pytest.raises(DataExtractionError, match="WebDriver not initialized"):
            manager.wait_for_element((By.ID, "test"))
    
    @patch('instagram_follower_analyzer.utils.webdriver_manager.WebDriverWait')
    def test_wait_for_element_success(self, mock_wait):
        """Test successful element waiting."""
        manager = WebDriverManager()
        mock_driver = Mock()
        manager._driver = mock_driver
        
        mock_element = Mock()
        mock_wait.return_value.until.return_value = mock_element
        
        result = manager.wait_for_element((By.ID, "test"))
        
        assert result == mock_element
        mock_wait.assert_called_once_with(mock_driver, manager.timeout)
    
    @patch('instagram_follower_analyzer.utils.webdriver_manager.WebDriverWait')
    def test_wait_for_element_timeout(self, mock_wait):
        """Test element waiting timeout."""
        manager = WebDriverManager()
        mock_driver = Mock()
        manager._driver = mock_driver
        
        mock_wait.return_value.until.side_effect = TimeoutException("Timeout")
        
        with pytest.raises(TimeoutException, match="Element not found"):
            manager.wait_for_element((By.ID, "test"))
    
    def test_reset_retry_count(self):
        """Test retry counter reset."""
        manager = WebDriverManager()
        manager._retry_count = 5
        
        manager.reset_retry_count()
        
        assert manager._retry_count == 0
    
    def test_scroll_to_element_no_driver(self):
        """Test scroll_to_element when driver not initialized."""
        manager = WebDriverManager()
        mock_element = Mock()
        
        with pytest.raises(DataExtractionError, match="WebDriver not initialized"):
            manager.scroll_to_element(mock_element)
    
    @patch('time.sleep')
    def test_scroll_to_element_success(self, mock_sleep):
        """Test successful element scrolling."""
        manager = WebDriverManager()
        mock_driver = Mock()
        manager._driver = mock_driver
        mock_element = Mock()
        
        manager.scroll_to_element(mock_element)
        
        mock_driver.execute_script.assert_called_once_with(
            "arguments[0].scrollIntoView(true);", mock_element
        )
        mock_sleep.assert_called_once_with(0.5)
    
    @patch('time.sleep')
    def test_safe_click_success(self, mock_sleep):
        """Test successful safe click."""
        manager = WebDriverManager()
        mock_driver = Mock()
        manager._driver = mock_driver
        mock_element = Mock()
        
        result = manager.safe_click(mock_element)
        
        assert result is True
        mock_element.click.assert_called_once()
    
    def test_is_driver_alive_no_driver(self):
        """Test driver health check when no driver exists."""
        manager = WebDriverManager()
        
        assert manager.is_driver_alive() is False
    
    def test_is_driver_alive_healthy_driver(self):
        """Test driver health check with healthy driver."""
        manager = WebDriverManager()
        mock_driver = Mock()
        mock_driver.current_url = "https://example.com"
        manager._driver = mock_driver
        
        assert manager.is_driver_alive() is True
    
    def test_is_driver_alive_unhealthy_driver(self):
        """Test driver health check with unhealthy driver."""
        from unittest.mock import PropertyMock
        
        manager = WebDriverManager()
        mock_driver = Mock()
        # Configure the property to raise an exception when accessed
        type(mock_driver).current_url = PropertyMock(side_effect=Exception("Driver dead"))
        manager._driver = mock_driver
        
        assert manager.is_driver_alive() is False
    
    def test_context_manager(self):
        """Test WebDriverManager as context manager."""
        with patch.object(WebDriverManager, 'close_driver') as mock_close:
            with WebDriverManager() as manager:
                assert isinstance(manager, WebDriverManager)
            
            mock_close.assert_called_once()