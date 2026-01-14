"""Tests for DataCollector class."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from hypothesis import given, strategies as st, settings
import logging

from instagram_follower_analyzer.data_collector import DataCollector
from instagram_follower_analyzer.config.settings import Configuration
from instagram_follower_analyzer.models.exceptions import (
    InstagramAnalyzerError,
    AuthenticationError,
    DataExtractionError,
    AccountNotFoundError,
    PrivateAccountError,
    RateLimitError,
    CaptchaError,
    NetworkError,
    ValidationError
)


class TestDataCollector:
    """Test cases for DataCollector class."""
    
    @pytest.fixture
    def config(self):
        """Create a test configuration."""
        return Configuration()
    
    @pytest.fixture
    def data_collector(self, config):
        """Create a DataCollector instance for testing."""
        return DataCollector(config)
    
    def test_initialization(self, data_collector, config):
        """Test DataCollector initialization."""
        assert data_collector.config == config
        assert data_collector.driver_manager is None
        assert data_collector.auth_manager is None
        assert data_collector.progress_callback is None
        assert data_collector._current_step == 0
        assert data_collector._total_steps == 6
    
    def test_set_progress_callback(self, data_collector):
        """Test setting progress callback."""
        callback = Mock()
        data_collector.set_progress_callback(callback)
        assert data_collector.progress_callback == callback
    
    def test_progress_reporting(self, data_collector):
        """Test progress reporting functionality."""
        callback = Mock()
        data_collector.set_progress_callback(callback)
        
        # Test progress reporting
        data_collector._report_progress("Test message")
        
        assert data_collector._current_step == 1
        callback.assert_called_once_with("Test message", 16)  # 1/6 * 100 = 16%
    
    def test_progress_callback_exception_handling(self, data_collector, caplog):
        """Test that progress callback exceptions are handled gracefully."""
        def failing_callback(message, progress):
            raise Exception("Callback failed")
        
        data_collector.set_progress_callback(failing_callback)
        
        with caplog.at_level(logging.WARNING):
            data_collector._report_progress("Test message")
        
        assert "Progress callback failed" in caplog.text
        assert data_collector._current_step == 1  # Progress should still update
    
    @patch('instagram_follower_analyzer.data_collector.WebDriverManager')
    @patch('instagram_follower_analyzer.data_collector.AuthenticationManager')
    @patch('instagram_follower_analyzer.data_collector.FollowingListScraper')
    @patch('instagram_follower_analyzer.data_collector.FollowersListScraper')
    @patch('instagram_follower_analyzer.data_collector.DataProcessor')
    @patch('instagram_follower_analyzer.data_collector.ReportGenerator')
    def test_initialize_components_success(self, mock_report_gen, mock_data_proc, 
                                         mock_followers_scraper, mock_following_scraper,
                                         mock_auth_manager, mock_driver_manager, data_collector):
        """Test successful component initialization."""
        data_collector.initialize_components()
        
        # Verify all components were created
        mock_driver_manager.assert_called_once()
        mock_auth_manager.assert_called_once()
        mock_following_scraper.assert_called_once()
        mock_followers_scraper.assert_called_once()
        mock_data_proc.assert_called_once()
        mock_report_gen.assert_called_once()
        
        # Verify components are assigned
        assert data_collector.driver_manager is not None
        assert data_collector.auth_manager is not None
        assert data_collector.following_scraper is not None
        assert data_collector.followers_scraper is not None
        assert data_collector.data_processor is not None
        assert data_collector.report_generator is not None
    
    @patch('instagram_follower_analyzer.data_collector.WebDriverManager')
    def test_initialize_components_failure(self, mock_driver_manager, data_collector):
        """Test component initialization failure handling."""
        mock_driver_manager.side_effect = Exception("WebDriver initialization failed")
        
        with pytest.raises(InstagramAnalyzerError) as exc_info:
            data_collector.initialize_components()
        
        assert "Failed to initialize components" in str(exc_info.value)
        assert "WebDriver initialization failed" in exc_info.value.details
    
    def test_authenticate_without_initialization(self, data_collector):
        """Test authentication without component initialization."""
        with pytest.raises(InstagramAnalyzerError) as exc_info:
            data_collector.authenticate("test_user", "test_pass")
        
        assert "Components not initialized" in str(exc_info.value)
    
    @patch('instagram_follower_analyzer.data_collector.WebDriverManager')
    @patch('instagram_follower_analyzer.data_collector.AuthenticationManager')
    def test_authenticate_success(self, mock_auth_manager_class, mock_driver_manager_class, data_collector):
        """Test successful authentication."""
        # Setup mocks
        mock_auth_manager = Mock()
        mock_auth_manager.login.return_value = True
        mock_auth_manager_class.return_value = mock_auth_manager
        
        data_collector.initialize_components()
        
        result = data_collector.authenticate("test_user", "test_pass")
        
        assert result is True
        mock_auth_manager.login.assert_called_once_with("test_user", "test_pass")
    
    @patch('instagram_follower_analyzer.data_collector.WebDriverManager')
    @patch('instagram_follower_analyzer.data_collector.AuthenticationManager')
    def test_authenticate_failure(self, mock_auth_manager_class, mock_driver_manager_class, data_collector):
        """Test authentication failure."""
        # Setup mocks
        mock_auth_manager = Mock()
        mock_auth_manager.login.return_value = False
        mock_auth_manager_class.return_value = mock_auth_manager
        
        data_collector.initialize_components()
        
        with pytest.raises(AuthenticationError) as exc_info:
            data_collector.authenticate("test_user", "test_pass")
        
        assert "Authentication failed" in str(exc_info.value)
    
    def test_cleanup_comprehensive(self, data_collector):
        """Test comprehensive cleanup functionality."""
        # Setup mock components
        mock_auth_manager = Mock()
        mock_driver_manager = Mock()
        data_collector.auth_manager = mock_auth_manager
        data_collector.driver_manager = mock_driver_manager
        
        # Add some test data
        data_collector._following_list = [Mock(), Mock()]
        data_collector._followers_list = [Mock(), Mock()]
        data_collector._analysis_result = Mock()
        
        # Perform cleanup
        data_collector.cleanup()
        
        # Verify cleanup actions
        mock_auth_manager.clear_sensitive_data.assert_called_once()
        mock_driver_manager.close_driver.assert_called_once()
        
        # Verify data clearing
        assert len(data_collector._following_list) == 0
        assert len(data_collector._followers_list) == 0
        assert data_collector._analysis_result is None
        
        # Verify component references cleared
        assert data_collector.auth_manager is None
        assert data_collector.driver_manager is None
        assert data_collector.following_scraper is None
        assert data_collector.followers_scraper is None
        assert data_collector.data_processor is None
        assert data_collector.report_generator is None
    
    def test_cleanup_with_exceptions(self, data_collector, caplog):
        """Test cleanup handles exceptions gracefully."""
        # Setup mock components that raise exceptions
        mock_auth_manager = Mock()
        mock_auth_manager.clear_sensitive_data.side_effect = Exception("Auth cleanup failed")
        mock_driver_manager = Mock()
        mock_driver_manager.close_driver.side_effect = Exception("Driver cleanup failed")
        
        data_collector.auth_manager = mock_auth_manager
        data_collector.driver_manager = mock_driver_manager
        
        with caplog.at_level(logging.WARNING):
            data_collector.cleanup()  # Should not raise exception
        
        assert "Error during cleanup" in caplog.text
        # Verify components are still cleared despite exceptions
        assert data_collector.auth_manager is None
        assert data_collector.driver_manager is None


class TestDataCollectorPropertyTests:
    """Property-based tests for DataCollector."""
    
    @pytest.fixture
    def config(self):
        """Create a test configuration."""
        return Configuration()
    
    @pytest.fixture
    def data_collector(self, config):
        """Create a DataCollector instance for testing."""
        return DataCollector(config)
    
    @given(
        error_type=st.sampled_from([
            AuthenticationError,
            DataExtractionError,
            AccountNotFoundError,
            PrivateAccountError,
            RateLimitError,
            CaptchaError,
            NetworkError,
            ValidationError,
            Exception
        ]),
        error_message=st.text(min_size=1, max_size=100),
        operation=st.sampled_from([
            "authentication",
            "following list collection", 
            "followers list collection",
            "data processing",
            "report generation",
            "cleanup"
        ])
    )
    @settings(max_examples=100, deadline=5000)
    def test_property_graceful_error_termination(self, error_type, error_message, operation):
        """
        Property 16: Graceful Error Termination
        
        For any critical error condition, the system should terminate gracefully 
        with informative error messages.
        
        **Validates: Requirements 6.5**
        """
        # Create a fresh DataCollector instance for each test
        config = Configuration()
        data_collector = DataCollector(config)
        
        # Create a mock error
        if error_type == Exception:
            test_error = Exception(error_message)
        else:
            test_error = error_type(error_message)
        
        # Test error context handling
        try:
            with data_collector._error_context(operation):
                raise test_error
        except Exception as caught_error:
            # Verify error is handled gracefully
            assert caught_error is not None
            
            # For Instagram-specific errors, they should be re-raised as-is
            if error_type in [AuthenticationError, DataExtractionError, AccountNotFoundError, 
                             PrivateAccountError, RateLimitError, CaptchaError, NetworkError, ValidationError]:
                assert isinstance(caught_error, error_type)
                # Error message should contain operation context
                assert operation in str(caught_error)
            else:
                # Generic exceptions should be wrapped in InstagramAnalyzerError
                assert isinstance(caught_error, InstagramAnalyzerError)
                assert operation in str(caught_error)
                assert "Analysis failed during" in str(caught_error)
    
    @given(
        component_failure=st.sampled_from([
            "driver_manager",
            "auth_manager", 
            "following_scraper",
            "followers_scraper",
            "data_processor",
            "report_generator"
        ]),
        error_message=st.text(min_size=1, max_size=50)
    )
    @settings(max_examples=50, deadline=3000)
    def test_property_component_initialization_error_handling(self, component_failure, error_message):
        """
        Property: Component initialization errors should be handled gracefully.
        
        For any component that fails to initialize, the system should provide
        informative error messages and not leave the system in an inconsistent state.
        """
        # Create a fresh DataCollector instance for each test
        config = Configuration()
        data_collector = DataCollector(config)
        
        with patch(f'instagram_follower_analyzer.data_collector.{component_failure.title().replace("_", "")}') as mock_component:
            mock_component.side_effect = Exception(error_message)
            
            with pytest.raises(InstagramAnalyzerError) as exc_info:
                data_collector.initialize_components()
            
            # Verify error message is informative
            assert "Failed to initialize components" in str(exc_info.value)
            assert error_message in exc_info.value.details
            
            # Verify system is not in inconsistent state (all components should be None)
            assert data_collector.driver_manager is None
            assert data_collector.auth_manager is None
            assert data_collector.following_scraper is None
            assert data_collector.followers_scraper is None
            assert data_collector.data_processor is None
            assert data_collector.report_generator is None
    
    @given(
        cleanup_failures=st.lists(
            st.sampled_from(["auth_manager", "driver_manager"]),
            min_size=0,
            max_size=2,
            unique=True
        ),
        error_messages=st.lists(st.text(min_size=1, max_size=30), min_size=0, max_size=2)
    )
    @settings(max_examples=30, deadline=3000)
    def test_property_cleanup_error_resilience(self, cleanup_failures, error_messages):
        """
        Property: Cleanup should be resilient to component failures.
        
        For any combination of component cleanup failures, the cleanup process
        should continue and clear all data without raising exceptions.
        """
        # Create a fresh DataCollector instance for each test
        config = Configuration()
        data_collector = DataCollector(config)
        
        # Setup mock components
        mock_auth_manager = Mock()
        mock_driver_manager = Mock()
        
        # Configure failures
        for i, component in enumerate(cleanup_failures):
            error_msg = error_messages[i] if i < len(error_messages) else "Cleanup failed"
            if component == "auth_manager":
                mock_auth_manager.clear_sensitive_data.side_effect = Exception(error_msg)
            elif component == "driver_manager":
                mock_driver_manager.close_driver.side_effect = Exception(error_msg)
        
        data_collector.auth_manager = mock_auth_manager
        data_collector.driver_manager = mock_driver_manager
        
        # Add test data
        data_collector._following_list = [Mock() for _ in range(5)]
        data_collector._followers_list = [Mock() for _ in range(3)]
        data_collector._analysis_result = Mock()
        
        # Cleanup should not raise exceptions regardless of component failures
        data_collector.cleanup()
        
        # Verify all data is cleared regardless of component failures
        assert len(data_collector._following_list) == 0
        assert len(data_collector._followers_list) == 0
        assert data_collector._analysis_result is None
        assert data_collector.auth_manager is None
        assert data_collector.driver_manager is None
    
    @given(
        data_sizes=st.tuples(
            st.integers(min_value=0, max_value=1000),  # following_list size
            st.integers(min_value=0, max_value=1000),  # followers_list size
        ),
        has_analysis_result=st.booleans(),
        has_sensitive_data=st.booleans()
    )
    @settings(max_examples=100, deadline=5000)
    def test_property_data_cleanup(self, data_sizes, has_analysis_result, has_sensitive_data):
        """
        Property 18: Data Cleanup
        
        For any amount of collected data and analysis results, the cleanup process
        should completely remove all user data from memory and clear sensitive information.
        
        **Validates: Requirements 7.4, 7.5**
        """
        # Create a fresh DataCollector instance for each test
        config = Configuration()
        data_collector = DataCollector(config)
        
        following_size, followers_size = data_sizes
        
        # Setup mock components
        mock_auth_manager = Mock()
        mock_driver_manager = Mock()
        data_collector.auth_manager = mock_auth_manager
        data_collector.driver_manager = mock_driver_manager
        
        # Add test data of varying sizes
        data_collector._following_list = [Mock(username=f"user_{i}") for i in range(following_size)]
        data_collector._followers_list = [Mock(username=f"follower_{i}") for i in range(followers_size)]
        
        if has_analysis_result:
            data_collector._analysis_result = Mock(
                following_list=data_collector._following_list.copy(),
                followers_list=data_collector._followers_list.copy(),
                non_reciprocal_followers=[Mock() for _ in range(min(following_size, 10))]
            )
        
        # Store references to verify cleanup
        initial_following_count = len(data_collector._following_list)
        initial_followers_count = len(data_collector._followers_list)
        initial_analysis_result = data_collector._analysis_result
        
        # Perform cleanup
        data_collector.cleanup()
        
        # Verify all user data is cleared from memory
        assert len(data_collector._following_list) == 0, "Following list should be empty after cleanup"
        assert len(data_collector._followers_list) == 0, "Followers list should be empty after cleanup"
        assert data_collector._analysis_result is None, "Analysis result should be None after cleanup"
        
        # Verify sensitive data clearing was called
        if has_sensitive_data:
            mock_auth_manager.clear_sensitive_data.assert_called_once()
        
        # Verify WebDriver cleanup was called
        mock_driver_manager.close_driver.assert_called_once()
        
        # Verify component references are cleared
        assert data_collector.auth_manager is None, "Auth manager reference should be cleared"
        assert data_collector.driver_manager is None, "Driver manager reference should be cleared"
        assert data_collector.following_scraper is None, "Following scraper reference should be cleared"
        assert data_collector.followers_scraper is None, "Followers scraper reference should be cleared"
        assert data_collector.data_processor is None, "Data processor reference should be cleared"
        assert data_collector.report_generator is None, "Report generator reference should be cleared"
        
        # Verify progress tracking is reset
        assert data_collector._current_step == 0, "Progress step should be reset"
        
        # Property: Cleanup should be idempotent - calling it multiple times should be safe
        data_collector.cleanup()  # Second cleanup should not raise exceptions
        
        # Verify state remains clean after second cleanup
        assert len(data_collector._following_list) == 0
        assert len(data_collector._followers_list) == 0
        assert data_collector._analysis_result is None