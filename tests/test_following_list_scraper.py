"""
Property-based tests for FollowingListScraper.

This module contains property-based tests using Hypothesis to validate
the FollowingListScraper behavior across many generated inputs.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from hypothesis import given, strategies as st, assume, settings
from selenium.webdriver.remote.webelement import WebElement
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from instagram_follower_analyzer.scrapers.following_list_scraper import FollowingListScraper
from instagram_follower_analyzer.models.user import InstagramUser
from instagram_follower_analyzer.models.exceptions import (
    DataExtractionError,
    AccountNotFoundError,
    PrivateAccountError
)
from instagram_follower_analyzer.utils.webdriver_manager import WebDriverManager


class TestFollowingListScraperProperties:
    """Property-based tests for FollowingListScraper."""

    @given(
        usernames=st.lists(
            st.text(
                alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._',
                min_size=1,
                max_size=30
            ).filter(lambda x: x and not x.startswith('.') and not x.endswith('.') and '..' not in x),
            min_size=1,
            max_size=20,  # Reduced for better test performance
            unique=True
        ),
        display_names=st.lists(
            st.text(min_size=1, max_size=100),
            min_size=1,
            max_size=20
        ),
        target_username=st.text(
            alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._',
            min_size=1,
            max_size=30
        ).filter(lambda x: x and not x.startswith('.') and not x.endswith('.') and '..' not in x)
    )
    @settings(max_examples=5, deadline=None)  # Reduced examples for complex test
    def test_complete_data_collection_property(self, usernames, display_names, target_username):
        """
        **Feature: instagram-follower-analyzer, Property 3: Complete Data Collection**
        
        For any Instagram profile, the system should collect all users from both 
        following and followers lists regardless of list size.
        
        **Validates: Requirements 2.1, 3.1**
        """
        # Ensure we have matching lengths
        assume(len(usernames) <= len(display_names))
        display_names = display_names[:len(usernames)]
        
        # Create mock WebDriverManager
        mock_driver_manager = Mock(spec=WebDriverManager)
        mock_driver = Mock()
        mock_driver_manager.get_driver.return_value = mock_driver
        mock_driver_manager.wait_for_element = Mock()
        mock_driver_manager.safe_click = Mock(return_value=True)
        mock_driver_manager.handle_rate_limiting = Mock()
        
        # Mock page source for account verification
        mock_driver.page_source = f"<html><body>Profile for {target_username}</body></html>"
        mock_driver.current_url = f"https://www.instagram.com/{target_username}/"
        
        # Create mock user elements
        mock_elements = []
        expected_users = []
        
        for i, (username, display_name) in enumerate(zip(usernames, display_names)):
            # Create mock element
            mock_element = Mock(spec=WebElement)
            
            # Create unique mock elements for each selector to avoid side_effect conflicts
            mock_username_element = Mock(spec=WebElement)
            mock_username_element.get_attribute.return_value = f"https://www.instagram.com/{username}/"
            
            mock_display_element = Mock(spec=WebElement)
            mock_display_element.text = display_name
            
            mock_button = Mock()
            mock_button.text = "Following"
            
            # Configure element to return different elements based on selector
            def create_mock_find_element(username=username, display_name=display_name):
                def mock_find_element(by, selector):
                    if 'role="link"' in selector:
                        elem = Mock(spec=WebElement)
                        elem.get_attribute.return_value = f"https://www.instagram.com/{username}/"
                        return elem
                    elif 'nth-child(2)' in selector:
                        elem = Mock(spec=WebElement)
                        elem.text = display_name
                        return elem
                    elif 'Verified' in selector:
                        raise NoSuchElementException("Not verified")
                    elif 'button' in selector:
                        button = Mock()
                        button.text = "Following"
                        return button
                    else:
                        raise NoSuchElementException("Element not found")
                return mock_find_element
            
            mock_element.find_element.side_effect = create_mock_find_element()
            mock_elements.append(mock_element)
            
            # Create expected user
            expected_user = InstagramUser(
                username=username,
                display_name=display_name,
                profile_url=f"https://www.instagram.com/{username}/",
                is_verified=False,
                is_private=False
            )
            expected_users.append(expected_user)
        
        # Mock driver.find_elements to return all elements at once (no pagination for this test)
        call_count = 0
        def mock_find_elements(by, selector):
            nonlocal call_count
            if 'dialog' in selector and 'flex-direction' in selector:
                if call_count == 0:
                    call_count += 1
                    return mock_elements  # Return all elements on first call
                else:
                    return []  # No more elements on subsequent calls
            return []
        
        mock_driver.find_elements.side_effect = mock_find_elements
        mock_driver.find_element.return_value = Mock()  # For container and other elements
        
        # Mock scrolling behavior - indicate no more scrolling needed
        def mock_execute_script(script, *args):
            if 'scrollTop' in script and 'return' in script:
                return 100  # Current position
            elif 'scrollTop' in script and 'scrollHeight' in script:
                return None  # Set scroll position
            return None
        
        mock_driver.execute_script.side_effect = mock_execute_script
        
        # Create scraper and test
        scraper = FollowingListScraper(mock_driver_manager)
        
        # Mock the private methods to avoid complex DOM interactions
        with patch.object(scraper, '_verify_account_exists'), \
             patch.object(scraper, '_check_account_accessibility'), \
             patch.object(scraper, '_navigate_to_following_page'), \
             patch.object(scraper, '_cleanup_dialog'):
            
            # Execute the scraping
            result = scraper.scrape_following_list(target_username)
            
            # Property: All generated users should be collected
            assert len(result) == len(expected_users), f"Expected {len(expected_users)} users, got {len(result)}"
            
            # Property: Each collected user should have complete data
            for user in result:
                assert user.username is not None
                assert user.display_name is not None
                assert len(user.username) > 0
                assert len(user.display_name) > 0
                assert user.profile_url is not None
                assert user.profile_url.startswith("https://www.instagram.com/")
            
            # Property: No duplicate users should be collected
            usernames_collected = [user.username for user in result]
            assert len(usernames_collected) == len(set(usernames_collected))
            
            # Property: All expected usernames should be present
            expected_usernames = set(user.username for user in expected_users)
            collected_usernames = set(user.username for user in result)
            assert collected_usernames == expected_usernames


    @given(
        total_users=st.integers(min_value=10, max_value=100),
        page_size=st.integers(min_value=3, max_value=20),
        target_username=st.text(
            alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._',
            min_size=1,
            max_size=30
        ).filter(lambda x: x and not x.startswith('.') and not x.endswith('.') and '..' not in x)
    )
    @settings(max_examples=5, deadline=None)  # Reduced examples for complex test
    def test_pagination_handling_property(self, total_users, page_size, target_username):
        """
        **Feature: instagram-follower-analyzer, Property 4: Pagination Handling**
        
        For any user list that requires pagination, all users should be collected 
        across all pages without duplication.
        
        **Validates: Requirements 2.2, 3.2**
        """
        # Generate unique usernames and display names
        usernames = [f"user_{i}" for i in range(total_users)]
        display_names = [f"User {i}" for i in range(total_users)]
        
        # Create mock WebDriverManager
        mock_driver_manager = Mock(spec=WebDriverManager)
        mock_driver = Mock()
        mock_driver_manager.get_driver.return_value = mock_driver
        mock_driver_manager.wait_for_element = Mock()
        mock_driver_manager.safe_click = Mock(return_value=True)
        mock_driver_manager.handle_rate_limiting = Mock()
        
        # Mock page source for account verification
        mock_driver.page_source = f"<html><body>Profile for {target_username}</body></html>"
        mock_driver.current_url = f"https://www.instagram.com/{target_username}/"
        
        # Create mock user elements
        mock_elements = []
        expected_users = []
        
        for i, (username, display_name) in enumerate(zip(usernames, display_names)):
            # Create mock element
            mock_element = Mock(spec=WebElement)
            
            # Mock username link
            mock_username_element = Mock(spec=WebElement)
            mock_username_element.get_attribute.return_value = f"https://www.instagram.com/{username}/"
            
            # Mock display name element
            mock_display_element = Mock(spec=WebElement)
            mock_display_element.text = display_name
            
            # Configure element to return different elements based on selector
            def mock_find_element(by, selector, username=username, display_name=display_name):
                if 'role="link"' in selector:
                    mock_elem = Mock(spec=WebElement)
                    mock_elem.get_attribute.return_value = f"https://www.instagram.com/{username}/"
                    return mock_elem
                elif 'nth-child(2)' in selector:
                    mock_elem = Mock(spec=WebElement)
                    mock_elem.text = display_name
                    return mock_elem
                elif 'Verified' in selector:
                    raise NoSuchElementException("Not verified")
                elif 'button' in selector:
                    mock_button = Mock()
                    mock_button.text = "Following"
                    return mock_button
                else:
                    raise NoSuchElementException("Element not found")
            
            mock_element.find_element.side_effect = mock_find_element
            mock_elements.append(mock_element)
            
            # Create expected user
            expected_user = InstagramUser(
                username=username,
                display_name=display_name,
                profile_url=f"https://www.instagram.com/{username}/",
                is_verified=False,
                is_private=False
            )
            expected_users.append(expected_user)
        
        # Split elements into pages
        pages = [mock_elements[i:i + page_size] for i in range(0, len(mock_elements), page_size)]
        
        # Mock driver.find_elements to return pages sequentially
        page_call_count = 0
        def mock_find_elements(by, selector):
            nonlocal page_call_count
            if 'dialog' in selector and 'flex-direction' in selector:
                if page_call_count < len(pages):
                    result = pages[page_call_count]
                    page_call_count += 1
                    return result
                else:
                    return []  # No more elements
            return []
        
        mock_driver.find_elements.side_effect = mock_find_elements
        mock_driver.find_element.return_value = Mock()  # For container and other elements
        
        # Mock scrolling behavior - simulate successful scrolling for each page
        scroll_positions = list(range(0, len(pages) * 100, 100)) + [len(pages) * 100]  # Last position repeated to indicate end
        scroll_call_count = 0
        def mock_execute_script(script, *args):
            nonlocal scroll_call_count
            if 'scrollTop' in script and 'return' in script:
                # Getting scroll position
                pos = scroll_positions[min(scroll_call_count, len(scroll_positions) - 1)]
                return pos
            elif 'scrollTop' in script and 'scrollHeight' in script:
                # Setting scroll position
                scroll_call_count += 1
                return None
            return None
        
        mock_driver.execute_script.side_effect = mock_execute_script
        
        # Create scraper and test
        scraper = FollowingListScraper(mock_driver_manager)
        
        # Mock the private methods to avoid complex DOM interactions
        with patch.object(scraper, '_verify_account_exists'), \
             patch.object(scraper, '_check_account_accessibility'), \
             patch.object(scraper, '_navigate_to_following_page'), \
             patch.object(scraper, '_cleanup_dialog'):
            
            # Execute the scraping
            result = scraper.scrape_following_list(target_username)
            
            # Property: All users across all pages should be collected
            assert len(result) == total_users
            
            # Property: No duplicate users should be collected
            usernames_collected = [user.username for user in result]
            assert len(usernames_collected) == len(set(usernames_collected))
            
            # Property: Users from all pages should be present
            expected_usernames = set(user.username for user in expected_users)
            collected_usernames = set(user.username for user in result)
            assert collected_usernames == expected_usernames
            
            # Property: Pagination should have been attempted (multiple find_elements calls)
            assert page_call_count >= len(pages)

    @given(
        valid_users=st.integers(min_value=5, max_value=20),
        error_users=st.integers(min_value=1, max_value=5),
        target_username=st.text(
            alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._',
            min_size=1,
            max_size=30
        ).filter(lambda x: x and not x.startswith('.') and not x.endswith('.') and '..' not in x)
    )
    @settings(max_examples=5, deadline=None)
    def test_error_logging_and_continuation_property(self, valid_users, error_users, target_username):
        """
        **Feature: instagram-follower-analyzer, Property 7: Error Logging and Continuation**
        
        For any non-critical error during data collection, the error should be logged 
        and processing should continue.
        
        **Validates: Requirements 2.5, 3.5**
        """
        total_users = valid_users + error_users
        
        # Generate usernames - some will cause extraction errors
        usernames = [f"valid_user_{i}" for i in range(valid_users)] + [f"error_user_{i}" for i in range(error_users)]
        display_names = [f"Valid User {i}" for i in range(valid_users)] + [f"Error User {i}" for i in range(error_users)]
        
        # Create mock WebDriverManager
        mock_driver_manager = Mock(spec=WebDriverManager)
        mock_driver = Mock()
        mock_driver_manager.get_driver.return_value = mock_driver
        mock_driver_manager.wait_for_element = Mock()
        mock_driver_manager.safe_click = Mock(return_value=True)
        mock_driver_manager.handle_rate_limiting = Mock()
        
        # Mock page source for account verification
        mock_driver.page_source = f"<html><body>Profile for {target_username}</body></html>"
        mock_driver.current_url = f"https://www.instagram.com/{target_username}/"
        
        # Create mock user elements - some will cause extraction errors
        mock_elements = []
        expected_valid_users = []
        
        for i, (username, display_name) in enumerate(zip(usernames, display_names)):
            mock_element = Mock(spec=WebElement)
            
            if username.startswith("valid_user"):
                # Valid user element
                def mock_find_element(by, selector, username=username, display_name=display_name):
                    if 'role="link"' in selector:
                        mock_elem = Mock(spec=WebElement)
                        mock_elem.get_attribute.return_value = f"https://www.instagram.com/{username}/"
                        return mock_elem
                    elif 'nth-child(2)' in selector:
                        mock_elem = Mock(spec=WebElement)
                        mock_elem.text = display_name
                        return mock_elem
                    elif 'Verified' in selector:
                        raise NoSuchElementException("Not verified")
                    elif 'button' in selector:
                        mock_button = Mock()
                        mock_button.text = "Following"
                        return mock_button
                    else:
                        raise NoSuchElementException("Element not found")
                
                mock_element.find_element.side_effect = mock_find_element
                
                # Add to expected valid users
                expected_user = InstagramUser(
                    username=username,
                    display_name=display_name,
                    profile_url=f"https://www.instagram.com/{username}/",
                    is_verified=False,
                    is_private=False
                )
                expected_valid_users.append(expected_user)
                
            else:
                # Error user element - will cause extraction to fail
                def mock_find_element_error(by, selector):
                    # Always raise an exception to simulate extraction error
                    raise Exception(f"Simulated extraction error for {username}")
                
                mock_element.find_element.side_effect = mock_find_element_error
            
            mock_elements.append(mock_element)
        
        # Mock driver.find_elements to return all elements at once
        def mock_find_elements(by, selector):
            if 'dialog' in selector and 'flex-direction' in selector:
                return mock_elements
            return []
        
        mock_driver.find_elements.side_effect = mock_find_elements
        mock_driver.find_element.return_value = Mock()
        
        # Mock scrolling to indicate no more content after first load
        scroll_call_count = 0
        def mock_execute_script(script, *args):
            nonlocal scroll_call_count
            if 'scrollTop' in script and 'return' in script:
                return 100 if scroll_call_count == 0 else 100  # Same position = no more scrolling
            elif 'scrollTop' in script and 'scrollHeight' in script:
                scroll_call_count += 1
                return None
            return None
        
        mock_driver.execute_script.side_effect = mock_execute_script
        
        # Create scraper and test with logging capture
        scraper = FollowingListScraper(mock_driver_manager)
        
        # Mock the private methods to avoid complex DOM interactions
        with patch.object(scraper, '_verify_account_exists'), \
             patch.object(scraper, '_check_account_accessibility'), \
             patch.object(scraper, '_navigate_to_following_page'), \
             patch.object(scraper, '_cleanup_dialog'):
            
            # Capture logging to verify error logging
            with patch('instagram_follower_analyzer.scrapers.following_list_scraper.logger') as mock_logger:
                # Execute the scraping
                result = scraper.scrape_following_list(target_username)
                
                # Property: Valid users should be collected despite errors
                assert len(result) == valid_users
                
                # Property: All collected users should be valid (no error users)
                collected_usernames = [user.username for user in result]
                expected_usernames = [user.username for user in expected_valid_users]
                assert set(collected_usernames) == set(expected_usernames)
                
                # Property: Errors should be logged (debug level for extraction errors)
                debug_calls = [call for call in mock_logger.debug.call_args_list 
                              if 'Failed to extract user data' in str(call)]
                assert len(debug_calls) >= error_users  # At least one debug log per error user
                
                # Property: Processing should continue despite errors (we got valid users)
                assert len(result) > 0  # We should have collected the valid users


class TestFollowingListScraperErrorHandling:
    """Unit tests for FollowingListScraper error handling."""
    
    def test_account_not_found_error(self):
        """Test that AccountNotFoundError is raised for non-existent accounts."""
        mock_driver_manager = Mock(spec=WebDriverManager)
        mock_driver = Mock()
        mock_driver_manager.get_driver.return_value = mock_driver
        
        # Mock page source indicating account not found
        mock_driver.page_source = "Sorry, this page isn't available"
        mock_driver_manager.wait_for_element.return_value = Mock()
        
        scraper = FollowingListScraper(mock_driver_manager)
        
        with pytest.raises(AccountNotFoundError):
            scraper.scrape_following_list("nonexistentuser")
    
    def test_private_account_error(self):
        """Test that PrivateAccountError is raised for inaccessible private accounts."""
        mock_driver_manager = Mock(spec=WebDriverManager)
        mock_driver = Mock()
        mock_driver_manager.get_driver.return_value = mock_driver
        
        # Mock page source indicating private account
        mock_driver.page_source = "This Account is Private"
        mock_driver_manager.wait_for_element.side_effect = [
            Mock(),  # Account exists
            TimeoutException("Following link not found")  # But following link not accessible
        ]
        
        scraper = FollowingListScraper(mock_driver_manager)
        
        with pytest.raises(PrivateAccountError):
            scraper.scrape_following_list("privateuser")
    
    def test_data_extraction_error_on_navigation_failure(self):
        """Test that DataExtractionError is raised when navigation fails."""
        mock_driver_manager = Mock(spec=WebDriverManager)
        mock_driver = Mock()
        mock_driver_manager.get_driver.return_value = mock_driver
        mock_driver_manager.wait_for_element.side_effect = TimeoutException("Following link not found")
        
        # Mock page source for valid account
        mock_driver.page_source = "Valid profile page"
        
        scraper = FollowingListScraper(mock_driver_manager)
        
        with patch.object(scraper, '_verify_account_exists'), \
             patch.object(scraper, '_check_account_accessibility'):
            
            with pytest.raises(DataExtractionError):
                scraper.scrape_following_list("testuser")


class TestFollowingListScraperUserExtraction:
    """Unit tests for user data extraction."""
    
    def test_extract_user_data_complete(self):
        """Test extraction of complete user data."""
        mock_driver_manager = Mock(spec=WebDriverManager)
        scraper = FollowingListScraper(mock_driver_manager)
        
        # Create mock element with complete data
        mock_element = Mock(spec=WebElement)
        
        # Mock username element
        mock_username_element = Mock()
        mock_username_element.get_attribute.return_value = "https://www.instagram.com/testuser/"
        
        # Mock display name element
        mock_display_element = Mock()
        mock_display_element.text = "Test User"
        
        # Mock verified badge (present)
        mock_verified_element = Mock()
        
        # Mock follow button
        mock_button = Mock()
        mock_button.text = "Following"
        
        def mock_find_element(by, selector):
            if 'role="link"' in selector:
                return mock_username_element
            elif 'nth-child(2)' in selector:
                return mock_display_element
            elif 'Verified' in selector:
                return mock_verified_element  # User is verified
            elif 'button' in selector:
                return mock_button
            else:
                raise NoSuchElementException("Element not found")
        
        mock_element.find_element.side_effect = mock_find_element
        
        # Extract user data
        user = scraper._extract_user_data(mock_element)
        
        # Verify extracted data
        assert user is not None
        assert user.username == "testuser"
        assert user.display_name == "Test User"
        assert user.profile_url == "https://www.instagram.com/testuser/"
        assert user.is_verified == True
        assert user.is_private == False
    
    def test_extract_user_data_minimal(self):
        """Test extraction with minimal data available."""
        mock_driver_manager = Mock(spec=WebDriverManager)
        scraper = FollowingListScraper(mock_driver_manager)
        
        # Create mock element with minimal data
        mock_element = Mock(spec=WebElement)
        
        # Mock username element
        mock_username_element = Mock()
        mock_username_element.get_attribute.return_value = "https://www.instagram.com/minimaluser/"
        
        def mock_find_element(by, selector):
            if 'role="link"' in selector:
                return mock_username_element
            else:
                raise NoSuchElementException("Element not found")
        
        mock_element.find_element.side_effect = mock_find_element
        
        # Extract user data
        user = scraper._extract_user_data(mock_element)
        
        # Verify extracted data with fallbacks
        assert user is not None
        assert user.username == "minimaluser"
        assert user.display_name == "minimaluser"  # Should fallback to username
        assert user.profile_url == "https://www.instagram.com/minimaluser/"
        assert user.is_verified == False
        assert user.is_private == False