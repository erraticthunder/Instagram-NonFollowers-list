"""
WebDriver management utilities for Instagram scraping.

This module provides the WebDriverManager class that handles Chrome WebDriver
initialization, configuration, and lifecycle management with anti-detection
measures and rate limiting capabilities.
"""

import time
import random
import logging
from typing import Optional, List
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.remote.webelement import WebElement
from selenium.common.exceptions import (
    TimeoutException,
    WebDriverException,
    NoSuchElementException,
    StaleElementReferenceException
)
from webdriver_manager.chrome import ChromeDriverManager

from ..models.exceptions import RateLimitError, DataExtractionError


logger = logging.getLogger(__name__)


class WebDriverManager:
    """
    Manages Chrome WebDriver lifecycle with anti-detection and rate limiting.
    
    This class provides a robust WebDriver management system that includes:
    - Anti-detection measures through user agent rotation and timing
    - Rate limiting with exponential backoff
    - Element waiting and error recovery
    - Proper resource cleanup
    """
    
    def __init__(
        self,
        headless: bool = True,
        user_agent: Optional[str] = None,
        timeout: int = 30,
        delay_range: tuple = (1.0, 3.0)
    ):
        """
        Initialize WebDriverManager with configuration options.
        
        Args:
            headless: Whether to run browser in headless mode
            user_agent: Custom user agent string (uses default if None)
            timeout: Default timeout for element waiting in seconds
            delay_range: Range for random delays between requests (min, max)
        """
        self.headless = headless
        self.user_agent = user_agent or self._get_default_user_agent()
        self.timeout = timeout
        self.delay_range = delay_range
        self._driver: Optional[webdriver.Chrome] = None
        self._retry_count = 0
        self._max_retries = 3
        
    def _get_default_user_agent(self) -> str:
        """Get a realistic default user agent string."""
        return (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
    
    def _create_chrome_options(self) -> Options:
        """Create Chrome options with anti-detection settings."""
        options = Options()
        
        if self.headless:
            options.add_argument("--headless")
        
        # Anti-detection measures
        options.add_argument(f"--user-agent={self.user_agent}")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        # Performance and stability
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-plugins")
        options.add_argument("--disable-images")
        options.add_argument("--disable-javascript")
        
        # Window size for consistent rendering
        options.add_argument("--window-size=1920,1080")
        
        return options
    
    def get_driver(self) -> webdriver.Chrome:
        """
        Get or create Chrome WebDriver instance.
        
        Returns:
            Chrome WebDriver instance
            
        Raises:
            WebDriverException: If driver creation fails
        """
        if self._driver is None:
            try:
                logger.info("Initializing Chrome WebDriver")
                service = Service(ChromeDriverManager().install())
                options = self._create_chrome_options()
                
                self._driver = webdriver.Chrome(service=service, options=options)
                
                # Execute script to hide automation indicators
                self._driver.execute_script(
                    "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
                )
                
                logger.info("Chrome WebDriver initialized successfully")
                
            except Exception as e:
                logger.error(f"Failed to initialize WebDriver: {e}")
                raise WebDriverException(f"WebDriver initialization failed: {e}")
        
        return self._driver
    
    def close_driver(self) -> None:
        """Close and cleanup WebDriver instance."""
        if self._driver:
            try:
                logger.info("Closing Chrome WebDriver")
                self._driver.quit()
                self._driver = None
                logger.info("Chrome WebDriver closed successfully")
            except Exception as e:
                logger.warning(f"Error closing WebDriver: {e}")
                self._driver = None
    
    def wait_for_element(
        self,
        locator: tuple,
        timeout: Optional[int] = None,
        condition=None
    ) -> WebElement:
        """
        Wait for element to be present and return it.
        
        Args:
            locator: Tuple of (By, value) for element location
            timeout: Timeout in seconds (uses default if None)
            condition: Expected condition to wait for (presence_of_element_located if None)
            
        Returns:
            WebElement when found
            
        Raises:
            TimeoutException: If element not found within timeout
            DataExtractionError: If driver not initialized
        """
        if not self._driver:
            raise DataExtractionError("WebDriver not initialized")
        
        timeout = timeout or self.timeout
        condition = condition or EC.presence_of_element_located(locator)
        
        try:
            logger.debug(f"Waiting for element: {locator}")
            wait = WebDriverWait(self._driver, timeout)
            element = wait.until(condition)
            logger.debug(f"Element found: {locator}")
            return element
            
        except TimeoutException as e:
            logger.error(f"Element not found within {timeout}s: {locator}")
            raise TimeoutException(f"Element not found: {locator}")
    
    def wait_for_elements(
        self,
        locator: tuple,
        timeout: Optional[int] = None,
        min_elements: int = 1
    ) -> List[WebElement]:
        """
        Wait for multiple elements to be present.
        
        Args:
            locator: Tuple of (By, value) for element location
            timeout: Timeout in seconds (uses default if None)
            min_elements: Minimum number of elements expected
            
        Returns:
            List of WebElements when found
            
        Raises:
            TimeoutException: If minimum elements not found within timeout
        """
        if not self._driver:
            raise DataExtractionError("WebDriver not initialized")
        
        timeout = timeout or self.timeout
        
        try:
            logger.debug(f"Waiting for {min_elements}+ elements: {locator}")
            wait = WebDriverWait(self._driver, timeout)
            
            def check_min_elements(driver):
                elements = driver.find_elements(*locator)
                return elements if len(elements) >= min_elements else False
            
            elements = wait.until(check_min_elements)
            logger.debug(f"Found {len(elements)} elements: {locator}")
            return elements
            
        except TimeoutException:
            logger.error(f"Less than {min_elements} elements found: {locator}")
            raise TimeoutException(f"Insufficient elements found: {locator}")
    
    def handle_rate_limiting(self, delay_multiplier: float = 1.0) -> None:
        """
        Handle rate limiting with exponential backoff.
        
        Args:
            delay_multiplier: Multiplier for delay calculation
        """
        base_delay = random.uniform(*self.delay_range)
        delay = base_delay * delay_multiplier * (2 ** self._retry_count)
        
        logger.info(f"Rate limiting: waiting {delay:.2f} seconds")
        time.sleep(delay)
        
        self._retry_count += 1
        if self._retry_count > self._max_retries:
            logger.error("Maximum retry attempts exceeded")
            raise RateLimitError("Maximum retry attempts exceeded")
    
    def reset_retry_count(self) -> None:
        """Reset retry counter after successful operation."""
        self._retry_count = 0
    
    def scroll_to_element(self, element: WebElement) -> None:
        """
        Scroll element into view.
        
        Args:
            element: WebElement to scroll to
        """
        if not self._driver:
            raise DataExtractionError("WebDriver not initialized")
        
        try:
            self._driver.execute_script("arguments[0].scrollIntoView(true);", element)
            # Small delay after scrolling
            time.sleep(0.5)
        except Exception as e:
            logger.warning(f"Failed to scroll to element: {e}")
    
    def safe_click(self, element: WebElement, max_attempts: int = 3) -> bool:
        """
        Safely click an element with retry logic.
        
        Args:
            element: WebElement to click
            max_attempts: Maximum click attempts
            
        Returns:
            True if click successful, False otherwise
        """
        for attempt in range(max_attempts):
            try:
                # Scroll to element first
                self.scroll_to_element(element)
                
                # Wait a moment for any animations
                time.sleep(0.5)
                
                # Click the element
                element.click()
                logger.debug("Element clicked successfully")
                return True
                
            except (StaleElementReferenceException, NoSuchElementException) as e:
                logger.warning(f"Click attempt {attempt + 1} failed: {e}")
                if attempt < max_attempts - 1:
                    time.sleep(1)
                    continue
                else:
                    logger.error("All click attempts failed")
                    return False
            except Exception as e:
                logger.error(f"Unexpected error during click: {e}")
                return False
        
        return False
    
    def is_driver_alive(self) -> bool:
        """
        Check if WebDriver is still alive and responsive.
        
        Returns:
            True if driver is alive, False otherwise
        """
        if not self._driver:
            return False
        
        try:
            # Try to get current URL as a simple health check
            _ = self._driver.current_url
            return True
        except Exception:
            return False
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit with cleanup."""
        self.close_driver()