"""
Integration tests for Instagram Follower Analyzer.

This module contains end-to-end integration tests that verify the complete
workflow from authentication through report generation using mock data.

**Validates: Requirements 5.1, 5.4**
"""

import pytest
import tempfile
import json
import csv
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from typing import List

from instagram_follower_analyzer.data_collector import DataCollector
from instagram_follower_analyzer.config.settings import Configuration
from instagram_follower_analyzer.models.user import InstagramUser
from instagram_follower_analyzer.models.analysis import AnalysisResult
from instagram_follower_analyzer.models.exceptions import (
    InstagramAnalyzerError,
    AuthenticationError,
    DataExtractionError
)


class TestIntegrationWorkflow:
    """Integration tests for complete workflow."""
    
    @pytest.fixture
    def temp_output_dir(self):
        """Create a temporary directory for test outputs."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir
    
    @pytest.fixture
    def test_config(self, temp_output_dir):
        """Create a test configuration."""
        config = Configuration()
        config.output.directory = temp_output_dir
        config.browser.headless = True
        config.scraping.delay_between_requests = 0.1  # Faster for tests
        return config
    
    @pytest.fixture
    def mock_following_users(self) -> List[InstagramUser]:
        """Create mock following users."""
        return [
            InstagramUser(
                username="user1",
                display_name="User One",
                user_id="1001",
                profile_url="https://instagram.com/user1",
                is_verified=False,
                is_private=False,
                follower_count=100,
                following_count=50
            ),
            InstagramUser(
                username="user2",
                display_name="User Two",
                user_id="1002",
                profile_url="https://instagram.com/user2",
                is_verified=True,
                is_private=False,
                follower_count=5000,
                following_count=200
            ),
            InstagramUser(
                username="user3",
                display_name="User Three",
                user_id="1003",
                profile_url="https://instagram.com/user3",
                is_verified=False,
                is_private=True,
                follower_count=50,
                following_count=100
            ),
            InstagramUser(
                username="user4",
                display_name="User Four",
                user_id="1004",
                profile_url="https://instagram.com/user4",
                is_verified=False,
                is_private=False,
                follower_count=200,
                following_count=150
            ),
        ]
    
    @pytest.fixture
    def mock_followers_users(self) -> List[InstagramUser]:
        """Create mock followers users (user1 and user3 follow back)."""
        return [
            InstagramUser(
                username="user1",
                display_name="User One",
                user_id="1001",
                profile_url="https://instagram.com/user1",
                is_verified=False,
                is_private=False,
                follower_count=100,
                following_count=50
            ),
            InstagramUser(
                username="user3",
                display_name="User Three",
                user_id="1003",
                profile_url="https://instagram.com/user3",
                is_verified=False,
                is_private=True,
                follower_count=50,
                following_count=100
            ),
            InstagramUser(
                username="user5",
                display_name="User Five",
                user_id="1005",
                profile_url="https://instagram.com/user5",
                is_verified=False,
                is_private=False,
                follower_count=300,
                following_count=250
            ),
        ]
    
    @patch('instagram_follower_analyzer.data_collector.WebDriverManager')
    @patch('instagram_follower_analyzer.data_collector.AuthenticationManager')
    @patch('instagram_follower_analyzer.data_collector.FollowingListScraper')
    @patch('instagram_follower_analyzer.data_collector.FollowersListScraper')
    @patch('instagram_follower_analyzer.data_collector.DataProcessor')
    @patch('instagram_follower_analyzer.data_collector.ReportGenerator')
    def test_complete_workflow_success(
        self,
        mock_report_gen_class,
        mock_data_proc_class,
        mock_followers_scraper_class,
        mock_following_scraper_class,
        mock_auth_manager_class,
        mock_driver_manager_class,
        test_config,
        mock_following_users,
        mock_followers_users,
        temp_output_dir
    ):
        """
        Test complete end-to-end workflow with mock Instagram data.
        
        This test verifies:
        - Component initialization
        - Authentication
        - Following list collection
        - Followers list collection
        - Data processing
        - Report generation
        - Cleanup
        
        **Validates: Requirements 5.1**
        """
        # Setup mocks
        mock_driver_manager = Mock()
        mock_driver_manager_class.return_value = mock_driver_manager
        
        mock_auth_manager = Mock()
        mock_auth_manager.login.return_value = True
        mock_auth_manager.is_authenticated.return_value = True
        mock_auth_manager_class.return_value = mock_auth_manager
        
        mock_following_scraper = Mock()
        mock_following_scraper.scrape_following_list.return_value = mock_following_users
        mock_following_scraper_class.return_value = mock_following_scraper
        
        mock_followers_scraper = Mock()
        mock_followers_scraper.scrape_followers_list.return_value = mock_followers_users
        mock_followers_scraper_class.return_value = mock_followers_scraper
        
        # Expected non-reciprocal followers: user2 and user4 (not in followers list)
        expected_non_reciprocal = [mock_following_users[1], mock_following_users[3]]
        
        mock_analysis_result = AnalysisResult(
            following_list=mock_following_users,
            followers_list=mock_followers_users,
            non_reciprocal_followers=expected_non_reciprocal,
            statistics={
                'following_count': len(mock_following_users),
                'followers_count': len(mock_followers_users),
                'non_reciprocal_count': len(expected_non_reciprocal),
                'reciprocal_count': len(mock_following_users) - len(expected_non_reciprocal)
            },
            timestamp=datetime.now(),
            target_username="testuser"
        )
        
        mock_data_processor = Mock()
        mock_data_processor.process_analysis.return_value = mock_analysis_result
        mock_data_proc_class.return_value = mock_data_processor
        
        mock_report_generator = Mock()
        mock_report_gen_class.return_value = mock_report_generator
        
        # Create DataCollector and run complete analysis
        collector = DataCollector(test_config)
        
        # Track progress callbacks
        progress_messages = []
        def progress_callback(message: str, progress: int):
            progress_messages.append((message, progress))
        
        collector.set_progress_callback(progress_callback)
        
        # Run complete analysis
        result = collector.run_complete_analysis(
            target_username="testuser",
            auth_username="auth_user",
            auth_password="auth_pass"
        )
        
        # Verify component initialization
        mock_driver_manager_class.assert_called_once()
        mock_auth_manager_class.assert_called_once()
        mock_following_scraper_class.assert_called_once()
        mock_followers_scraper_class.assert_called_once()
        mock_data_proc_class.assert_called_once()
        mock_report_gen_class.assert_called_once()
        
        # Verify authentication
        mock_auth_manager.login.assert_called_once_with("auth_user", "auth_pass")
        
        # Verify data collection
        mock_following_scraper.scrape_following_list.assert_called_once_with("testuser")
        mock_followers_scraper.scrape_followers_list.assert_called_once_with("testuser")
        
        # Verify data processing
        mock_data_processor.process_analysis.assert_called_once()
        call_args = mock_data_processor.process_analysis.call_args
        assert len(call_args[0][0]) == len(mock_following_users)  # following list
        assert len(call_args[0][1]) == len(mock_followers_users)  # followers list
        assert call_args[0][2] == "testuser"  # target username
        
        # Verify report generation
        assert mock_report_generator.generate_console_report.called or \
               mock_report_generator.generate_json_report.called or \
               mock_report_generator.generate_csv_report.called
        
        # Verify cleanup
        mock_auth_manager.clear_sensitive_data.assert_called_once()
        mock_driver_manager.close_driver.assert_called_once()
        
        # Verify result
        assert result is not None
        assert result.target_username == "testuser"
        assert len(result.following_list) == len(mock_following_users)
        assert len(result.followers_list) == len(mock_followers_users)
        assert len(result.non_reciprocal_followers) == len(expected_non_reciprocal)
        
        # Verify progress reporting
        assert len(progress_messages) > 0
        assert any("Authenticating" in msg for msg, _ in progress_messages)
        assert any("following" in msg.lower() for msg, _ in progress_messages)
        assert any("followers" in msg.lower() for msg, _ in progress_messages)
        assert any("Processing" in msg for msg, _ in progress_messages)
    
    @patch('instagram_follower_analyzer.data_collector.WebDriverManager')
    @patch('instagram_follower_analyzer.data_collector.AuthenticationManager')
    @patch('instagram_follower_analyzer.data_collector.FollowingListScraper')
    @patch('instagram_follower_analyzer.data_collector.FollowersListScraper')
    @patch('instagram_follower_analyzer.data_collector.DataProcessor')
    @patch('instagram_follower_analyzer.data_collector.ReportGenerator')
    def test_report_generation_and_data_consistency(
        self,
        mock_report_gen_class,
        mock_data_proc_class,
        mock_followers_scraper_class,
        mock_following_scraper_class,
        mock_auth_manager_class,
        mock_driver_manager_class,
        test_config,
        mock_following_users,
        mock_followers_users,
        temp_output_dir
    ):
        """
        Test report generation and verify data consistency across formats.
        
        This test verifies:
        - JSON report contains correct data
        - CSV report contains correct data
        - Data consistency between formats
        - All user details are preserved
        
        **Validates: Requirements 5.4**
        """
        # Setup mocks
        mock_driver_manager = Mock()
        mock_driver_manager_class.return_value = mock_driver_manager
        
        mock_auth_manager = Mock()
        mock_auth_manager.login.return_value = True
        mock_auth_manager.is_authenticated.return_value = True
        mock_auth_manager_class.return_value = mock_auth_manager
        
        mock_following_scraper = Mock()
        mock_following_scraper.scrape_following_list.return_value = mock_following_users
        mock_following_scraper_class.return_value = mock_following_scraper
        
        mock_followers_scraper = Mock()
        mock_followers_scraper.scrape_followers_list.return_value = mock_followers_users
        mock_followers_scraper_class.return_value = mock_followers_scraper
        
        # Expected non-reciprocal followers: user2 and user4
        expected_non_reciprocal = [mock_following_users[1], mock_following_users[3]]
        
        mock_analysis_result = AnalysisResult(
            following_list=mock_following_users,
            followers_list=mock_followers_users,
            non_reciprocal_followers=expected_non_reciprocal,
            statistics={
                'following_count': len(mock_following_users),
                'followers_count': len(mock_followers_users),
                'non_reciprocal_count': len(expected_non_reciprocal),
                'reciprocal_count': len(mock_following_users) - len(expected_non_reciprocal)
            },
            timestamp=datetime.now(),
            target_username="testuser"
        )
        
        mock_data_processor = Mock()
        mock_data_processor.process_analysis.return_value = mock_analysis_result
        mock_data_proc_class.return_value = mock_data_processor
        
        # Use real ReportGenerator for this test
        from instagram_follower_analyzer.reporting.report_generator import ReportGenerator
        real_report_generator = ReportGenerator(output_directory=temp_output_dir)
        mock_report_gen_class.return_value = real_report_generator
        
        # Create DataCollector
        collector = DataCollector(test_config)
        collector.initialize_components()
        collector.authenticate("auth_user", "auth_pass")
        collector.collect_following_list("testuser")
        collector.collect_followers_list("testuser")
        result = collector.process_data("testuser")
        
        # Generate reports in all formats
        test_config.output.format = "all"
        generated_files = collector.generate_reports()
        
        # Verify JSON report
        assert "json" in generated_files
        json_path = generated_files["json"]
        assert Path(json_path).exists()
        
        with open(json_path, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        
        # Verify JSON structure and data
        assert json_data['metadata']['target_username'] == "testuser"
        assert len(json_data['non_reciprocal_followers']) == len(expected_non_reciprocal)
        assert len(json_data['following_list']) == len(mock_following_users)
        assert len(json_data['followers_list']) == len(mock_followers_users)
        
        # Verify non-reciprocal followers in JSON
        json_non_reciprocal_usernames = {user['username'] for user in json_data['non_reciprocal_followers']}
        expected_usernames = {user.username for user in expected_non_reciprocal}
        assert json_non_reciprocal_usernames == expected_usernames
        
        # Verify CSV report
        assert "csv" in generated_files
        csv_path = generated_files["csv"]
        assert Path(csv_path).exists()
        
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            csv_rows = list(reader)
        
        # Verify CSV data
        assert len(csv_rows) == len(expected_non_reciprocal)
        csv_usernames = {row['Username'] for row in csv_rows}
        assert csv_usernames == expected_usernames
        
        # Verify data consistency between JSON and CSV
        for i, expected_user in enumerate(expected_non_reciprocal):
            # Find matching entries in JSON and CSV
            json_user = next(u for u in json_data['non_reciprocal_followers'] if u['username'] == expected_user.username)
            csv_user = next(r for r in csv_rows if r['Username'] == expected_user.username)
            
            # Verify all fields match
            assert json_user['username'] == csv_user['Username']
            assert json_user['display_name'] == csv_user['Display Name']
            assert json_user['user_id'] == csv_user['User ID']
            assert str(json_user['is_verified']) == csv_user['Is Verified']
            assert str(json_user['is_private']) == csv_user['Is Private']
        
        # Verify statistics in JSON
        json_stats = json_data['statistics']
        assert json_stats['total_following'] == len(mock_following_users)
        assert json_stats['total_followers'] == len(mock_followers_users)
        assert json_stats['non_reciprocal_followers'] == len(expected_non_reciprocal)
        
        # Cleanup
        collector.cleanup()
    
    @patch('instagram_follower_analyzer.data_collector.WebDriverManager')
    @patch('instagram_follower_analyzer.data_collector.AuthenticationManager')
    def test_authentication_failure_handling(
        self,
        mock_auth_manager_class,
        mock_driver_manager_class,
        test_config
    ):
        """
        Test that authentication failures are handled gracefully.
        
        **Validates: Requirements 5.1**
        """
        # Setup mocks
        mock_driver_manager = Mock()
        mock_driver_manager_class.return_value = mock_driver_manager
        
        mock_auth_manager = Mock()
        mock_auth_manager.login.return_value = False  # Authentication fails
        mock_auth_manager_class.return_value = mock_auth_manager
        
        # Create DataCollector
        collector = DataCollector(test_config)
        
        # Attempt complete analysis - should fail at authentication
        with pytest.raises(AuthenticationError) as exc_info:
            collector.run_complete_analysis(
                target_username="testuser",
                auth_username="bad_user",
                auth_password="bad_pass"
            )
        
        assert "Authentication failed" in str(exc_info.value)
        
        # Verify cleanup was called
        mock_auth_manager.clear_sensitive_data.assert_called()
        mock_driver_manager.close_driver.assert_called()
    
    @patch('instagram_follower_analyzer.data_collector.WebDriverManager')
    @patch('instagram_follower_analyzer.data_collector.AuthenticationManager')
    @patch('instagram_follower_analyzer.data_collector.FollowingListScraper')
    def test_data_extraction_failure_handling(
        self,
        mock_following_scraper_class,
        mock_auth_manager_class,
        mock_driver_manager_class,
        test_config
    ):
        """
        Test that data extraction failures are handled gracefully.
        
        **Validates: Requirements 5.1**
        """
        # Setup mocks
        mock_driver_manager = Mock()
        mock_driver_manager_class.return_value = mock_driver_manager
        
        mock_auth_manager = Mock()
        mock_auth_manager.login.return_value = True
        mock_auth_manager.is_authenticated.return_value = True
        mock_auth_manager_class.return_value = mock_auth_manager
        
        mock_following_scraper = Mock()
        mock_following_scraper.scrape_following_list.side_effect = DataExtractionError(
            "Failed to extract following list"
        )
        mock_following_scraper_class.return_value = mock_following_scraper
        
        # Create DataCollector
        collector = DataCollector(test_config)
        
        # Attempt complete analysis - should fail at data collection
        with pytest.raises(DataExtractionError) as exc_info:
            collector.run_complete_analysis(
                target_username="testuser",
                auth_username="auth_user",
                auth_password="auth_pass"
            )
        
        assert "Failed to extract following list" in str(exc_info.value)
        
        # Verify cleanup was called
        mock_auth_manager.clear_sensitive_data.assert_called()
        mock_driver_manager.close_driver.assert_called()
    
    @patch('instagram_follower_analyzer.data_collector.WebDriverManager')
    @patch('instagram_follower_analyzer.data_collector.AuthenticationManager')
    @patch('instagram_follower_analyzer.data_collector.FollowingListScraper')
    @patch('instagram_follower_analyzer.data_collector.FollowersListScraper')
    @patch('instagram_follower_analyzer.data_collector.DataProcessor')
    @patch('instagram_follower_analyzer.data_collector.ReportGenerator')
    def test_empty_lists_handling(
        self,
        mock_report_gen_class,
        mock_data_proc_class,
        mock_followers_scraper_class,
        mock_following_scraper_class,
        mock_auth_manager_class,
        mock_driver_manager_class,
        test_config
    ):
        """
        Test handling of empty following/followers lists.
        
        **Validates: Requirements 5.1**
        """
        # Setup mocks
        mock_driver_manager = Mock()
        mock_driver_manager_class.return_value = mock_driver_manager
        
        mock_auth_manager = Mock()
        mock_auth_manager.login.return_value = True
        mock_auth_manager.is_authenticated.return_value = True
        mock_auth_manager_class.return_value = mock_auth_manager
        
        mock_following_scraper = Mock()
        mock_following_scraper.scrape_following_list.return_value = []  # Empty list
        mock_following_scraper_class.return_value = mock_following_scraper
        
        mock_followers_scraper = Mock()
        mock_followers_scraper.scrape_followers_list.return_value = []  # Empty list
        mock_followers_scraper_class.return_value = mock_followers_scraper
        
        mock_analysis_result = AnalysisResult(
            following_list=[],
            followers_list=[],
            non_reciprocal_followers=[],
            statistics={
                'following_count': 0,
                'followers_count': 0,
                'non_reciprocal_count': 0,
                'reciprocal_count': 0
            },
            timestamp=datetime.now(),
            target_username="testuser"
        )
        
        mock_data_processor = Mock()
        mock_data_processor.process_analysis.return_value = mock_analysis_result
        mock_data_proc_class.return_value = mock_data_processor
        
        mock_report_generator = Mock()
        mock_report_gen_class.return_value = mock_report_generator
        
        # Create DataCollector and run complete analysis
        collector = DataCollector(test_config)
        result = collector.run_complete_analysis(
            target_username="testuser",
            auth_username="auth_user",
            auth_password="auth_pass"
        )
        
        # Verify result
        assert result is not None
        assert len(result.following_list) == 0
        assert len(result.followers_list) == 0
        assert len(result.non_reciprocal_followers) == 0
        
        # Verify report generation was still called
        assert mock_report_generator.generate_console_report.called or \
               mock_report_generator.generate_json_report.called or \
               mock_report_generator.generate_csv_report.called


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
