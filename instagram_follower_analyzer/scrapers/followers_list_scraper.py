"""
Followers List Scraper for Instagram Follower Analyzer.

This module provides the FollowersListScraper class that extracts the complete
list of followers of a target Instagram account through web scraping.
"""

import time
import logging
from typing import List, Optional, Set
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    StaleElementReferenceException,
    WebDriverException
)

from ..models.user import InstagramUser
from ..models.exceptions import (
    DataExtractionError,
    AccountNotFoundError,
    PrivateAccountError,
    RateLimitError
)
from ..utils.webdriver_manager import WebDriverManager


logger = logging.getLogger(__name__)


class FollowersListScraper:
    """
    Scrapes the followers list from Instagram profiles.
    
    This class handles navigation to Instagram followers pages, pagination
    through all followers, and extraction of user profile information
    including username, display name, and other available details.
    """
    
    def __init__(self, driver_manager: WebDriverManager):
        """
        Initialize the FollowersListScraper.
        
        Args:
            driver_manager: WebDriverManager instance for browser control
        """
        self.driver_manager = driver_manager
        self.driver = None
        
        # Instagram selectors (these may need updates if Instagram changes their UI)
        self.FOLLOWERS_LINK_SELECTOR = 'a[href*="/followers/"]'
        self.USER_LIST_CONTAINER_SELECTOR = 'div[role="dialog"] div[style*="flex-direction: column"]'
        self.USER_ITEM_SELECTOR = 'div[role="dialog"] div[style*="flex-direction: column"] > div'
        self.USERNAME_SELECTOR = 'a[role="link"]'
        self.DISPLAY_NAME_SELECTOR = 'div > div > div:nth-child(2) > div:nth-child(1)'
        self.VERIFIED_BADGE_SELECTOR = 'svg[aria-label="Verified"]'
        self.FOLLOW_BUTTON_SELECTOR = 'button'
        self.CLOSE_DIALOG_SELECTOR = 'svg[aria-label="Close"]'
        
        # Pagination and loading
        self.LOADING_INDICATOR_SELECTOR = 'svg[aria-label="Loading..."]'
        self.max_scroll_attempts = 200  # Increased for large lists (1000+ users)
        self.scroll_pause_time = 1.5  # Slightly faster but still safe
        self.extraction_delay = 0.5
    
    def scrape_followers_list(self, username: str) -> List[InstagramUser]:
        """
        Scrape the complete followers list for a given username.
        
        Args:
            username: Instagram username to analyze
            
        Returns:
            List of InstagramUser objects representing followers
            
        Raises:
            AccountNotFoundError: If the target account doesn't exist
            PrivateAccountError: If the account is private and inaccessible
            DataExtractionError: If scraping fails due to technical issues
        """
        logger.info(f"Starting to scrape followers list for @{username}")
        
        try:
            self.driver = self.driver_manager.get_driver()
            
            # Navigate to user profile
            profile_url = f"https://www.instagram.com/{username}/"
            logger.debug(f"Navigating to profile: {profile_url}")
            self.driver.get(profile_url)
            
            # Wait for page to load and check if account exists
            self._verify_account_exists(username)
            
            # Check if account is private and accessible
            self._check_account_accessibility(username)
            
            # Navigate to followers page
            self._navigate_to_followers_page()
            
            # Extract all followers with pagination
            followers = self._extract_all_followers()
            
            logger.info(f"Successfully scraped {len(followers)} followers for @{username}")
            return followers
            
        except (AccountNotFoundError, PrivateAccountError, DataExtractionError):
            # Re-raise known exceptions
            raise
        except Exception as e:
            logger.error(f"Unexpected error while scraping followers list: {e}")
            raise DataExtractionError(
                f"Failed to scrape followers list for @{username}",
                details=str(e)
            )
        finally:
            self._cleanup_dialog()
    
    def _verify_account_exists(self, username: str) -> None:
        """
        Verify that the Instagram account exists.
        
        Args:
            username: Username to verify
            
        Raises:
            AccountNotFoundError: If account doesn't exist
        """
        try:
            # Wait for profile page to load
            self.driver_manager.wait_for_element(
                (By.TAG_NAME, "main"),
                timeout=10
            )
            
            # Check for "Sorry, this page isn't available" or similar error messages
            error_indicators = [
                "Sorry, this page isn't available",
                "The link you followed may be broken",
                "User not found"
            ]
            
            page_text = self.driver.page_source.lower()
            for indicator in error_indicators:
                if indicator.lower() in page_text:
                    raise AccountNotFoundError(username)
                    
        except TimeoutException:
            logger.error(f"Profile page failed to load for @{username}")
            raise AccountNotFoundError(username, details="Profile page failed to load")
    
    def _check_account_accessibility(self, username: str) -> None:
        """
        Check if the account is accessible (not private or blocked).
        
        Args:
            username: Username to check
            
        Raises:
            PrivateAccountError: If account is private and inaccessible
        """
        try:
            # Look for private account indicators
            private_indicators = [
                "This Account is Private",
                "Follow to see their photos and videos",
                "This account is private"
            ]
            
            page_text = self.driver.page_source
            for indicator in private_indicators:
                if indicator in page_text:
                    # Check if we can see the followers link (means we have access)
                    try:
                        self.driver_manager.wait_for_element(
                            (By.CSS_SELECTOR, self.FOLLOWERS_LINK_SELECTOR),
                            timeout=3
                        )
                        # If we can see the followers link, we have access
                        return
                    except TimeoutException:
                        # Private account without access
                        raise PrivateAccountError(username)
                        
        except PrivateAccountError:
            raise
        except Exception as e:
            logger.warning(f"Could not determine account accessibility: {e}")
            # Continue anyway - might still be able to access
    
    def _navigate_to_followers_page(self) -> None:
        """
        Navigate to the followers page by clicking the followers link.
        
        Raises:
            DataExtractionError: If navigation fails
        """
        try:
            logger.debug("Looking for followers link")
            followers_link = self.driver_manager.wait_for_element(
                (By.CSS_SELECTOR, self.FOLLOWERS_LINK_SELECTOR),
                timeout=10
            )
            
            # Click the followers link
            if not self.driver_manager.safe_click(followers_link):
                raise DataExtractionError("Failed to click followers link")
            
            # Wait for the followers dialog to appear
            logger.debug("Waiting for followers dialog to load")
            self.driver_manager.wait_for_element(
                (By.CSS_SELECTOR, self.USER_LIST_CONTAINER_SELECTOR),
                timeout=10
            )
            
            # Small delay to ensure dialog is fully loaded
            time.sleep(1)
            
        except TimeoutException as e:
            logger.error("Followers link not found or dialog failed to load")
            raise DataExtractionError(
                "Could not access followers list",
                details="Followers link not found or dialog failed to load"
            )
    
    def _extract_all_followers(self) -> List[InstagramUser]:
        """
        Extract all followers by handling pagination.
        
        Returns:
            List of InstagramUser objects
            
        Raises:
            DataExtractionError: If extraction fails
        """
        all_users = []
        seen_usernames: Set[str] = set()
        scroll_attempts = 0
        consecutive_no_new_users = 0
        max_consecutive_no_new = 5
        
        logger.debug("Starting pagination through followers list")
        
        while scroll_attempts < self.max_scroll_attempts:
            try:
                # Extract users from current view
                current_users = self._extract_users_from_current_view()
                
                # Filter out users we've already seen
                new_users = [
                    user for user in current_users 
                    if user.username not in seen_usernames
                ]
                
                if new_users:
                    all_users.extend(new_users)
                    seen_usernames.update(user.username for user in new_users)
                    consecutive_no_new_users = 0
                    logger.debug(f"Found {len(new_users)} new followers, total: {len(all_users)}")
                else:
                    consecutive_no_new_users += 1
                    logger.debug(f"No new followers found, consecutive attempts: {consecutive_no_new_users}")
                
                # If we haven't found new users for several attempts, we're likely done
                if consecutive_no_new_users >= max_consecutive_no_new:
                    logger.debug("No new followers found for several attempts, stopping pagination")
                    break
                
                # Scroll down to load more users
                if not self._scroll_to_load_more():
                    logger.debug("Could not scroll further, stopping pagination")
                    break
                
                scroll_attempts += 1
                
                # Rate limiting delay
                self.driver_manager.handle_rate_limiting(delay_multiplier=0.5)
                
            except Exception as e:
                logger.error(f"Error during pagination attempt {scroll_attempts}: {e}")
                # Continue trying unless it's a critical error
                if scroll_attempts > 10:  # Give up after many attempts
                    break
                scroll_attempts += 1
                time.sleep(2)
        
        logger.info(f"Pagination complete. Extracted {len(all_users)} unique followers")
        return all_users
    
    def _extract_users_from_current_view(self) -> List[InstagramUser]:
        """
        Extract user data from currently visible user items.
        
        Returns:
            List of InstagramUser objects from current view
        """
        users = []
        
        try:
            # Find all user items in the current view
            user_elements = self.driver.find_elements(By.CSS_SELECTOR, self.USER_ITEM_SELECTOR)
            
            for element in user_elements:
                try:
                    user = self._extract_user_data(element)
                    if user:
                        users.append(user)
                except Exception as e:
                    logger.debug(f"Failed to extract user data from element: {e}")
                    continue
            
        except Exception as e:
            logger.warning(f"Failed to find user elements: {e}")
        
        return users
    
    def _extract_user_data(self, element) -> Optional[InstagramUser]:
        """
        Extract user data from a single user element.
        
        Args:
            element: WebElement containing user information
            
        Returns:
            InstagramUser object or None if extraction fails
        """
        try:
            # Extract username from profile link
            username_element = element.find_element(By.CSS_SELECTOR, self.USERNAME_SELECTOR)
            profile_url = username_element.get_attribute('href')
            username = profile_url.split('/')[-2] if profile_url else None
            
            if not username:
                return None
            
            # Extract display name
            try:
                display_name_element = element.find_element(By.CSS_SELECTOR, self.DISPLAY_NAME_SELECTOR)
                display_name = display_name_element.text.strip()
            except NoSuchElementException:
                display_name = username  # Fallback to username
            
            # Check if verified
            is_verified = False
            try:
                element.find_element(By.CSS_SELECTOR, self.VERIFIED_BADGE_SELECTOR)
                is_verified = True
            except NoSuchElementException:
                pass
            
            # Check if private (look for follow button text)
            is_private = False
            try:
                follow_button = element.find_element(By.CSS_SELECTOR, self.FOLLOW_BUTTON_SELECTOR)
                button_text = follow_button.text.lower()
                if 'follow' in button_text and 'following' not in button_text:
                    # If button says "Follow" (not "Following"), might be private
                    # This is a heuristic and may not be 100% accurate
                    pass
            except NoSuchElementException:
                pass
            
            # Create InstagramUser object
            user = InstagramUser(
                username=username,
                display_name=display_name,
                profile_url=profile_url or f"https://www.instagram.com/{username}/",
                is_verified=is_verified,
                is_private=is_private
            )
            
            return user
            
        except Exception as e:
            logger.debug(f"Failed to extract user data: {e}")
            return None
    
    def _scroll_to_load_more(self) -> bool:
        """
        Scroll down in the followers dialog to load more users.
        
        Returns:
            True if scroll was successful, False if no more content to load
        """
        try:
            # Find the scrollable container
            container = self.driver.find_element(By.CSS_SELECTOR, self.USER_LIST_CONTAINER_SELECTOR)
            
            # Get current scroll position
            current_scroll = self.driver.execute_script(
                "return arguments[0].scrollTop;", container
            )
            
            # Scroll down
            self.driver.execute_script(
                "arguments[0].scrollTop = arguments[0].scrollHeight;", container
            )
            
            # Wait for potential loading
            time.sleep(self.scroll_pause_time)
            
            # Check if scroll position changed
            new_scroll = self.driver.execute_script(
                "return arguments[0].scrollTop;", container
            )
            
            # Return True if we actually scrolled
            return new_scroll > current_scroll
            
        except Exception as e:
            logger.debug(f"Scroll operation failed: {e}")
            return False
    
    def _cleanup_dialog(self) -> None:
        """Close the followers dialog if it's open."""
        try:
            if self.driver:
                close_button = self.driver.find_element(By.CSS_SELECTOR, self.CLOSE_DIALOG_SELECTOR)
                self.driver_manager.safe_click(close_button)
                time.sleep(1)
        except Exception as e:
            logger.debug(f"Could not close dialog: {e}")