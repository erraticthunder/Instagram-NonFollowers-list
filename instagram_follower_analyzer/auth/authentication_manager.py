"""
Instagram authentication management using Selenium WebDriver.

This module provides the AuthenticationManager class that handles Instagram
login flows, two-factor authentication, session management, and secure
credential handling through web automation.
"""

import time
import logging
import getpass
from typing import Optional, Dict, Any
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException
)

from ..utils.webdriver_manager import WebDriverManager
from ..models.exceptions import (
    AuthenticationError,
    RateLimitError,
    CaptchaError,
    NetworkError
)


logger = logging.getLogger(__name__)


class AuthenticationManager:
    """
    Manages Instagram authentication using Selenium WebDriver.
    
    This class handles the complete Instagram login flow including:
    - Standard username/password authentication
    - Two-factor authentication (2FA) support
    - Session cookie management
    - Secure credential handling
    - Login verification and error handling
    """
    
    # Instagram URLs and selectors
    LOGIN_URL = "https://www.instagram.com/accounts/login/"
    HOME_URL = "https://www.instagram.com/"
    
    # Login form selectors
    USERNAME_SELECTOR = "input[name='username']"
    PASSWORD_SELECTOR = "input[name='password']"
    LOGIN_BUTTON_SELECTOR = "button[type='submit']"
    
    # Two-factor authentication selectors
    TWO_FACTOR_CODE_SELECTOR = "input[name='verificationCode']"
    TWO_FACTOR_SUBMIT_SELECTOR = "button[type='submit']"
    
    # Error and success indicators
    ERROR_MESSAGE_SELECTOR = "#slfErrorAlert"
    LOGGED_IN_INDICATOR_SELECTOR = "svg[aria-label='Home']"
    CAPTCHA_INDICATOR_SELECTOR = "[data-testid='captcha']"
    
    # Rate limiting indicators
    RATE_LIMIT_INDICATORS = [
        "Please wait a few minutes before you try again",
        "Try Again Later",
        "We restrict certain activity"
    ]
    
    def __init__(self, driver_manager: WebDriverManager):
        """
        Initialize AuthenticationManager with WebDriver manager.
        
        Args:
            driver_manager: WebDriverManager instance for browser control
        """
        self.driver_manager = driver_manager
        self._is_authenticated = False
        self._session_cookies: Optional[Dict[str, Any]] = None
        self._current_username: Optional[str] = None
        
    def login(self, username: str, password: str) -> bool:
        """
        Authenticate with Instagram using username and password.
        
        Args:
            username: Instagram username or email
            password: Instagram password
            
        Returns:
            True if authentication successful, False otherwise
            
        Raises:
            AuthenticationError: If login fails due to invalid credentials
            RateLimitError: If rate limiting is encountered
            CaptchaError: If captcha challenge is presented
            NetworkError: If network issues occur
        """
        logger.info(f"Starting authentication for user: {username}")
        
        try:
            driver = self.driver_manager.get_driver()
            
            # Navigate to login page
            logger.debug("Navigating to Instagram login page")
            driver.get(self.LOGIN_URL)
            
            # Wait for login form to load
            self._wait_for_login_form()
            
            # Fill in credentials
            self._fill_credentials(username, password)
            
            # Submit login form
            self._submit_login_form()
            
            # Handle potential 2FA or errors
            if self._check_for_two_factor_auth():
                logger.info("Two-factor authentication required")
                if not self.handle_two_factor_auth():
                    raise AuthenticationError("Two-factor authentication failed")
            
            # Verify successful login
            if self._verify_login_success():
                self._is_authenticated = True
                self._current_username = username
                self._save_session_cookies()
                logger.info("Authentication successful")
                return True
            else:
                # Check for specific error conditions
                self._check_for_errors()
                raise AuthenticationError("Login verification failed")
                
        except (RateLimitError, CaptchaError, AuthenticationError, NetworkError):
            # Re-raise specific Instagram-related errors without wrapping
            raise
        except (TimeoutException, WebDriverException) as e:
            logger.error(f"WebDriver error during authentication: {e}")
            raise NetworkError(f"Browser error during login: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during authentication: {e}")
            raise AuthenticationError(f"Login failed: {e}")
    
    def _wait_for_login_form(self) -> None:
        """Wait for login form elements to be present."""
        try:
            self.driver_manager.wait_for_element(
                (By.CSS_SELECTOR, self.USERNAME_SELECTOR),
                timeout=15
            )
            self.driver_manager.wait_for_element(
                (By.CSS_SELECTOR, self.PASSWORD_SELECTOR),
                timeout=5
            )
            logger.debug("Login form loaded successfully")
        except TimeoutException:
            raise AuthenticationError("Login form failed to load")
    
    def _fill_credentials(self, username: str, password: str) -> None:
        """
        Fill username and password fields.
        
        Args:
            username: Instagram username or email
            password: Instagram password
        """
        driver = self.driver_manager.get_driver()
        
        try:
            # Clear and fill username
            username_field = driver.find_element(By.CSS_SELECTOR, self.USERNAME_SELECTOR)
            username_field.clear()
            username_field.send_keys(username)
            
            # Add small delay between fields
            time.sleep(0.5)
            
            # Clear and fill password
            password_field = driver.find_element(By.CSS_SELECTOR, self.PASSWORD_SELECTOR)
            password_field.clear()
            password_field.send_keys(password)
            
            logger.debug("Credentials filled successfully")
            
        except NoSuchElementException as e:
            raise AuthenticationError(f"Login form elements not found: {e}")
    
    def _submit_login_form(self) -> None:
        """Submit the login form."""
        driver = self.driver_manager.get_driver()
        
        try:
            login_button = driver.find_element(By.CSS_SELECTOR, self.LOGIN_BUTTON_SELECTOR)
            
            # Use safe click from WebDriverManager
            if not self.driver_manager.safe_click(login_button):
                raise AuthenticationError("Failed to click login button")
            
            # Wait for page to process login
            time.sleep(3)
            logger.debug("Login form submitted")
            
        except NoSuchElementException:
            raise AuthenticationError("Login button not found")
    
    def _check_for_two_factor_auth(self) -> bool:
        """
        Check if two-factor authentication is required.
        
        Returns:
            True if 2FA is required, False otherwise
        """
        driver = self.driver_manager.get_driver()
        
        try:
            # Look for 2FA code input field
            driver.find_element(By.CSS_SELECTOR, self.TWO_FACTOR_CODE_SELECTOR)
            return True
        except NoSuchElementException:
            return False
    
    def handle_two_factor_auth(self) -> bool:
        """
        Handle two-factor authentication flow.
        
        Returns:
            True if 2FA successful, False otherwise
        """
        logger.info("Handling two-factor authentication")
        
        try:
            # Prompt user for 2FA code
            two_factor_code = getpass.getpass("Enter your two-factor authentication code: ")
            
            if not two_factor_code or len(two_factor_code.strip()) == 0:
                logger.error("No 2FA code provided")
                return False
            
            driver = self.driver_manager.get_driver()
            
            # Fill 2FA code
            code_field = driver.find_element(By.CSS_SELECTOR, self.TWO_FACTOR_CODE_SELECTOR)
            code_field.clear()
            code_field.send_keys(two_factor_code.strip())
            
            # Submit 2FA form
            submit_button = driver.find_element(By.CSS_SELECTOR, self.TWO_FACTOR_SUBMIT_SELECTOR)
            if not self.driver_manager.safe_click(submit_button):
                logger.error("Failed to click 2FA submit button")
                return False
            
            # Wait for 2FA processing
            time.sleep(5)
            
            # Clear the 2FA code from memory
            two_factor_code = None
            del two_factor_code
            
            logger.info("Two-factor authentication code submitted")
            return True
            
        except NoSuchElementException as e:
            logger.error(f"2FA elements not found: {e}")
            return False
        except Exception as e:
            logger.error(f"Error during 2FA: {e}")
            return False
    
    def _verify_login_success(self) -> bool:
        """
        Verify that login was successful.
        
        Returns:
            True if login successful, False otherwise
        """
        driver = self.driver_manager.get_driver()
        
        try:
            # Wait for home page indicator or redirect
            WebDriverWait(driver, 10).until(
                EC.any_of(
                    EC.presence_of_element_located((By.CSS_SELECTOR, self.LOGGED_IN_INDICATOR_SELECTOR)),
                    EC.url_contains("/accounts/onetap/")  # Sometimes redirects here after login
                )
            )
            
            # Additional check: ensure we're not still on login page
            current_url = driver.current_url
            if "accounts/login" in current_url:
                logger.warning("Still on login page after submission")
                return False
            
            logger.debug("Login success verified")
            return True
            
        except TimeoutException:
            logger.warning("Login success verification timed out")
            return False
    
    def _check_for_errors(self) -> None:
        """
        Check for specific error conditions and raise appropriate exceptions.
        
        Raises:
            AuthenticationError: For invalid credentials
            RateLimitError: For rate limiting
            CaptchaError: For captcha challenges
        """
        driver = self.driver_manager.get_driver()
        
        # Check for captcha
        try:
            driver.find_element(By.CSS_SELECTOR, self.CAPTCHA_INDICATOR_SELECTOR)
            raise CaptchaError("Captcha challenge detected - manual intervention required")
        except NoSuchElementException:
            pass
        
        # Check for error messages
        try:
            error_element = driver.find_element(By.CSS_SELECTOR, self.ERROR_MESSAGE_SELECTOR)
            error_text = error_element.text
            
            # Check for rate limiting
            for rate_limit_text in self.RATE_LIMIT_INDICATORS:
                if rate_limit_text.lower() in error_text.lower():
                    raise RateLimitError(f"Rate limiting detected: {error_text}")
            
            # Generic authentication error
            raise AuthenticationError(f"Login failed: {error_text}")
            
        except NoSuchElementException:
            # No specific error message found
            pass
        
        # Check page source for rate limiting indicators
        page_source = driver.page_source.lower()
        for rate_limit_text in self.RATE_LIMIT_INDICATORS:
            if rate_limit_text.lower() in page_source:
                raise RateLimitError(f"Rate limiting detected in page content")
    
    def _save_session_cookies(self) -> None:
        """Save session cookies for future use."""
        try:
            driver = self.driver_manager.get_driver()
            self._session_cookies = driver.get_cookies()
            logger.debug("Session cookies saved")
        except Exception as e:
            logger.warning(f"Failed to save session cookies: {e}")
    
    def _restore_session_cookies(self) -> bool:
        """
        Restore previously saved session cookies.
        
        Returns:
            True if cookies restored successfully, False otherwise
        """
        if not self._session_cookies:
            return False
        
        try:
            driver = self.driver_manager.get_driver()
            
            # Navigate to Instagram first
            driver.get(self.HOME_URL)
            
            # Add each cookie
            for cookie in self._session_cookies:
                try:
                    driver.add_cookie(cookie)
                except Exception as e:
                    logger.warning(f"Failed to add cookie: {e}")
            
            # Refresh page to apply cookies
            driver.refresh()
            time.sleep(2)
            
            logger.debug("Session cookies restored")
            return True
            
        except Exception as e:
            logger.error(f"Failed to restore session cookies: {e}")
            return False
    
    def is_authenticated(self) -> bool:
        """
        Check if currently authenticated with Instagram.
        
        Returns:
            True if authenticated, False otherwise
        """
        if not self._is_authenticated:
            return False
        
        # In test environment or when driver is not available, trust internal state
        try:
            driver = self.driver_manager.get_driver()
            if not driver:
                return self._is_authenticated
        except Exception:
            # If we can't get driver, trust internal state
            return self._is_authenticated
        
        # Verify authentication is still valid by checking for logged-in indicator
        try:
            # Navigate to home page
            driver.get(self.HOME_URL)
            
            # Check for logged-in indicator
            try:
                WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, self.LOGGED_IN_INDICATOR_SELECTOR))
                )
                return True
            except TimeoutException:
                # Authentication may have expired
                self._is_authenticated = False
                return False
                
        except Exception as e:
            logger.error(f"Error checking authentication status: {e}")
            # Don't change internal state on verification errors - might be temporary
            return self._is_authenticated
    
    def logout(self) -> None:
        """
        Log out from Instagram and clear session data.
        """
        logger.info("Logging out from Instagram")
        
        try:
            if self._is_authenticated:
                driver = self.driver_manager.get_driver()
                
                # Navigate to home page first
                driver.get(self.HOME_URL)
                
                # Try to find and click logout (this is complex in Instagram's UI)
                # For now, we'll clear cookies which effectively logs out
                driver.delete_all_cookies()
                
            # Clear internal state
            self._is_authenticated = False
            self._session_cookies = None
            self._current_username = None
            
            logger.info("Logout completed")
            
        except Exception as e:
            logger.error(f"Error during logout: {e}")
            # Still clear internal state even if logout failed
            self._is_authenticated = False
            self._session_cookies = None
            self._current_username = None
    
    def get_current_username(self) -> Optional[str]:
        """
        Get the username of the currently authenticated user.
        
        Returns:
            Username if authenticated, None otherwise
        """
        return self._current_username if self._is_authenticated else None
    
    def clear_sensitive_data(self) -> None:
        """
        Clear all sensitive data from memory.
        
        This method should be called when authentication is no longer needed
        to ensure passwords and session data are not kept in memory.
        """
        logger.debug("Clearing sensitive authentication data")
        
        # Clear session cookies
        if self._session_cookies:
            self._session_cookies.clear()
            self._session_cookies = None
        
        # Clear authentication state
        self._is_authenticated = False
        self._current_username = None
        
        # Force garbage collection to help clear memory
        import gc
        gc.collect()
        
        logger.debug("Sensitive data cleared")