"""
Tests for the ReportGenerator class.

This module contains unit tests and property-based tests for the report generation
functionality of the Instagram follower analyzer.
"""

import json
import csv
import tempfile
import pytest
from pathlib import Path
from datetime import datetime
from hypothesis import given, strategies as st
from io import StringIO
import sys

from instagram_follower_analyzer.models.user import InstagramUser
from instagram_follower_analyzer.models.analysis import AnalysisResult
from instagram_follower_analyzer.reporting.report_generator import ReportGenerator


# Test data generators for Hypothesis
@st.composite
def instagram_user_strategy(draw):
    """Generate valid InstagramUser instances for testing."""
    # Generate valid Instagram username (only ASCII letters, numbers, periods, underscores)
    username_parts = draw(st.lists(
        st.one_of(
            st.text(alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', min_size=1, max_size=5),
            st.sampled_from(['_', '.'])
        ),
        min_size=1,
        max_size=6
    ))
    username = ''.join(username_parts)[:30]  # Limit to 30 chars
    
    # Ensure username doesn't start or end with period and has at least one letter/number
    if username.startswith('.'):
        username = 'a' + username
    if username.endswith('.'):
        username = username + 'a'
    if not any(c.isalnum() for c in username):
        username = 'user' + username
    
    display_name = draw(st.text(alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ', min_size=1, max_size=50))
    user_id = draw(st.one_of(st.none(), st.text(alphabet='0123456789', min_size=1, max_size=20)))
    is_verified = draw(st.booleans())
    is_private = draw(st.booleans())
    follower_count = draw(st.one_of(st.none(), st.integers(min_value=0, max_value=1000000)))
    following_count = draw(st.one_of(st.none(), st.integers(min_value=0, max_value=10000)))
    
    return InstagramUser(
        username=username,
        display_name=display_name,
        user_id=user_id,
        is_verified=is_verified,
        is_private=is_private,
        follower_count=follower_count,
        following_count=following_count
    )


@st.composite
def analysis_result_strategy(draw):
    """Generate valid AnalysisResult instances for testing."""
    # Generate valid Instagram username (only ASCII letters, numbers, periods, underscores)
    username_parts = draw(st.lists(
        st.one_of(
            st.text(alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', min_size=1, max_size=5),
            st.sampled_from(['_', '.'])
        ),
        min_size=1,
        max_size=6
    ))
    target_username = ''.join(username_parts)[:30]  # Limit to 30 chars
    
    # Ensure username doesn't start or end with period and has at least one letter/number
    if target_username.startswith('.'):
        target_username = 'a' + target_username
    if target_username.endswith('.'):
        target_username = target_username + 'a'
    if not any(c.isalnum() for c in target_username):
        target_username = 'user' + target_username
    
    following_list = draw(st.lists(instagram_user_strategy(), min_size=0, max_size=20))
    followers_list = draw(st.lists(instagram_user_strategy(), min_size=0, max_size=20))
    
    # Generate non-reciprocal followers as a subset of following_list
    non_reciprocal_followers = draw(st.lists(
        st.sampled_from(following_list) if following_list else st.just([]),
        max_size=len(following_list)
    ))
    
    timestamp = draw(st.datetimes(
        min_value=datetime(2020, 1, 1),
        max_value=datetime(2025, 12, 31)
    ))
    
    statistics = draw(st.dictionaries(
        st.text(alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_', min_size=1, max_size=20),
        st.one_of(st.integers(), st.floats(allow_nan=False, allow_infinity=False), st.text(alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ')),
        min_size=0,
        max_size=10
    ))
    
    return AnalysisResult(
        following_list=following_list,
        followers_list=followers_list,
        non_reciprocal_followers=non_reciprocal_followers,
        statistics=statistics,
        timestamp=timestamp,
        target_username=target_username
    )


class TestReportGenerator:
    """Test cases for the ReportGenerator class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.report_generator = ReportGenerator(output_directory=self.temp_dir)

    def test_init(self):
        """Test ReportGenerator initialization."""
        generator = ReportGenerator()
        assert generator.output_directory == Path("./reports")
        
        custom_dir = "/tmp/custom_reports"
        generator = ReportGenerator(output_directory=custom_dir)
        assert generator.output_directory == Path(custom_dir)

    def test_console_report_empty_results(self):
        """Test console report generation with empty results."""
        result = AnalysisResult(
            following_list=[],
            followers_list=[],
            non_reciprocal_followers=[],
            statistics={},
            timestamp=datetime.now(),
            target_username="testuser"
        )
        
        # Capture stdout
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            self.report_generator.generate_console_report(result)
            output = captured_output.getvalue()
            
            assert "testuser" in output
            assert "Great news!" in output
            assert "0" in output  # Should show 0 non-reciprocal followers
        finally:
            sys.stdout = sys.__stdout__

    def test_console_report_no_non_reciprocal_followers(self):
        """Test console report when all followers are reciprocal."""
        user1 = InstagramUser(username="user1", display_name="User One", user_id="123")
        user2 = InstagramUser(username="user2", display_name="User Two", user_id="456")
        
        result = AnalysisResult(
            following_list=[user1, user2],
            followers_list=[user1, user2],
            non_reciprocal_followers=[],  # All are reciprocal
            statistics={},
            timestamp=datetime.now(),
            target_username="testuser"
        )
        
        # Capture stdout
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            self.report_generator.generate_console_report(result)
            output = captured_output.getvalue()
            
            assert "testuser" in output
            assert "Great news!" in output
            assert "0 (0.0%)" in output  # Should show 0 non-reciprocal followers
        finally:
            sys.stdout = sys.__stdout__

    def test_json_report_generation(self):
        """Test JSON report file generation."""
        user1 = InstagramUser(username="user1", display_name="User One", user_id="123")
        result = AnalysisResult(
            following_list=[user1],
            followers_list=[],
            non_reciprocal_followers=[user1],
            statistics={},
            timestamp=datetime.now(),
            target_username="testuser"
        )
        
        filepath = self.report_generator.generate_json_report(result)
        
        assert Path(filepath).exists()
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert data['metadata']['target_username'] == "testuser"
        assert len(data['non_reciprocal_followers']) == 1
        assert data['non_reciprocal_followers'][0]['username'] == "user1"

    def test_csv_report_generation(self):
        """Test CSV report file generation."""
        user1 = InstagramUser(username="user1", display_name="User One", user_id="123")
        result = AnalysisResult(
            following_list=[user1],
            followers_list=[],
            non_reciprocal_followers=[user1],
            statistics={},
            timestamp=datetime.now(),
            target_username="testuser"
        )
        
        filepath = self.report_generator.generate_csv_report(result)
        
        assert Path(filepath).exists()
        
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            rows = list(reader)
        
        assert len(rows) == 2  # Header + 1 data row
        assert rows[0][0] == "Username"  # Header check
        assert rows[1][0] == "user1"  # Data check

    def test_generate_all_reports(self):
        """Test generating all report formats."""
        user1 = InstagramUser(username="user1", display_name="User One", user_id="123")
        result = AnalysisResult(
            following_list=[user1],
            followers_list=[],
            non_reciprocal_followers=[user1],
            statistics={},
            timestamp=datetime.now(),
            target_username="testuser"
        )
        
        # Capture stdout for console report
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            file_paths = self.report_generator.generate_all_reports(result)
            
            assert 'json' in file_paths
            assert 'csv' in file_paths
            assert Path(file_paths['json']).exists()
            assert Path(file_paths['csv']).exists()
            
            # Check console output was generated
            output = captured_output.getvalue()
            assert "testuser" in output
        finally:
            sys.stdout = sys.__stdout__


class TestReportGeneratorProperties:
    """Property-based tests for the ReportGenerator class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.report_generator = ReportGenerator(output_directory=self.temp_dir)

    @given(analysis_result_strategy())
    def test_property_report_generation_completeness(self, result):
        """
        Property 12: Report Generation Completeness
        For any analysis result, the generated report should include all non-reciprocal 
        followers with their complete user details.
        
        **Feature: instagram-follower-analyzer, Property 12: Report Generation Completeness**
        **Validates: Requirements 5.2**
        """
        # Generate JSON report to verify completeness
        json_filepath = self.report_generator.generate_json_report(result)
        
        # Verify file was created
        assert Path(json_filepath).exists()
        
        # Load and verify JSON content
        with open(json_filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Verify all non-reciprocal followers are included
        assert len(data['non_reciprocal_followers']) == len(result.non_reciprocal_followers)
        
        # Verify each non-reciprocal follower has complete details
        for i, user_data in enumerate(data['non_reciprocal_followers']):
            original_user = result.non_reciprocal_followers[i]
            
            # Check all essential fields are present
            assert user_data['username'] == original_user.username
            assert user_data['display_name'] == original_user.display_name
            assert user_data['user_id'] == original_user.user_id
            assert user_data['profile_url'] == original_user.profile_url
            assert user_data['is_verified'] == original_user.is_verified
            assert user_data['is_private'] == original_user.is_private
            assert user_data['follower_count'] == original_user.follower_count
            assert user_data['following_count'] == original_user.following_count
        
        # Generate CSV report and verify completeness
        csv_filepath = self.report_generator.generate_csv_report(result)
        assert Path(csv_filepath).exists()
        
        with open(csv_filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            csv_rows = list(reader)
        
        # Verify CSV contains all non-reciprocal followers
        assert len(csv_rows) == len(result.non_reciprocal_followers)
        
    @given(analysis_result_strategy())
    def test_property_statistical_accuracy(self, result):
        """
        Property 13: Statistical Accuracy
        For any analysis result, the summary statistics should correctly reflect 
        the counts of following, followers, and non-reciprocal followers.
        
        **Feature: instagram-follower-analyzer, Property 13: Statistical Accuracy**
        **Validates: Requirements 5.3**
        """
        # Generate statistics using the report generator
        stats = self.report_generator.generate_summary_statistics(result)
        
        # Verify basic counts are accurate
        assert stats['total_following'] == len(result.following_list)
        assert stats['total_followers'] == len(result.followers_list)
        assert stats['non_reciprocal_followers'] == len(result.non_reciprocal_followers)
        
        # Verify reciprocal followers calculation
        expected_reciprocal = len(result.following_list) - len(result.non_reciprocal_followers)
        assert stats['reciprocal_followers'] == expected_reciprocal
        
        # Verify percentage calculations
        if len(result.following_list) > 0:
            expected_non_reciprocal_percentage = (len(result.non_reciprocal_followers) / len(result.following_list)) * 100
            expected_reciprocal_percentage = (expected_reciprocal / len(result.following_list)) * 100
            
            assert abs(stats['non_reciprocal_percentage'] - expected_non_reciprocal_percentage) < 0.01
            assert abs(stats['reciprocal_percentage'] - expected_reciprocal_percentage) < 0.01
        else:
            assert stats['non_reciprocal_percentage'] == 0
            assert stats['reciprocal_percentage'] == 0
        
        # Verify follow ratio calculation
        if len(result.followers_list) > 0:
            expected_follow_ratio = len(result.following_list) / len(result.followers_list)
            if expected_follow_ratio == float('inf'):
                assert stats['follow_ratio'] == 'inf'
            else:
                assert abs(stats['follow_ratio'] - expected_follow_ratio) < 0.01
        else:
            assert stats['follow_ratio'] == 'inf'
        
        # Verify followers not following back calculation
        expected_followers_not_following_back = len(result.followers_list) - expected_reciprocal
        assert stats['followers_not_following_back'] == expected_followers_not_following_back
        
        # Verify metadata fields
        assert stats['target_username'] == result.target_username
        assert stats['analysis_timestamp'] == result.timestamp.isoformat()

    @given(analysis_result_strategy())
    def test_property_multi_format_output_consistency(self, result):
        """
        Property 14: Multi-Format Output Consistency
        For any analysis result, all output formats (console, JSON, CSV) should 
        contain the same data presented differently.
        
        **Feature: instagram-follower-analyzer, Property 14: Multi-Format Output Consistency**
        **Validates: Requirements 5.4**
        """
        # Generate JSON report
        json_filepath = self.report_generator.generate_json_report(result)
        
        # Generate CSV report
        csv_filepath = self.report_generator.generate_csv_report(result)
        
        # Load JSON data
        with open(json_filepath, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        
        # Load CSV data
        with open(csv_filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            csv_rows = list(reader)
        
        # Verify JSON contains all non-reciprocal followers
        json_non_reciprocal = json_data['non_reciprocal_followers']
        assert len(json_non_reciprocal) == len(result.non_reciprocal_followers)
        
        # Verify CSV contains all non-reciprocal followers
        assert len(csv_rows) == len(result.non_reciprocal_followers)
        
        # Verify data consistency between JSON and CSV for non-reciprocal followers
        for i, original_user in enumerate(result.non_reciprocal_followers):
            # Check JSON data
            json_user = json_non_reciprocal[i]
            assert json_user['username'] == original_user.username
            assert json_user['display_name'] == original_user.display_name
            assert json_user['user_id'] == original_user.user_id
            assert json_user['is_verified'] == original_user.is_verified
            assert json_user['is_private'] == original_user.is_private
            assert json_user['follower_count'] == original_user.follower_count
            assert json_user['following_count'] == original_user.following_count
            
            # Check CSV data
            csv_user = csv_rows[i]
            assert csv_user['Username'] == original_user.username
            assert csv_user['Display Name'] == original_user.display_name
            assert csv_user['User ID'] == (original_user.user_id or '')
            assert csv_user['Is Verified'] == str(original_user.is_verified)
            assert csv_user['Is Private'] == str(original_user.is_private)
            assert csv_user['Follower Count'] == (str(original_user.follower_count) if original_user.follower_count is not None else '')
            assert csv_user['Following Count'] == (str(original_user.following_count) if original_user.following_count is not None else '')
        
        # Verify JSON statistics match the analysis result
        json_stats = json_data['statistics']
        assert json_stats['target_username'] == result.target_username
        assert json_stats['total_following'] == len(result.following_list)
        assert json_stats['total_followers'] == len(result.followers_list)
        assert json_stats['non_reciprocal_followers'] == len(result.non_reciprocal_followers)
        
        # Verify JSON metadata
        json_metadata = json_data['metadata']
        assert json_metadata['target_username'] == result.target_username
        assert json_metadata['analysis_timestamp'] == result.timestamp.isoformat()
        
        # Verify JSON contains complete following and followers lists
        assert len(json_data['following_list']) == len(result.following_list)
        assert len(json_data['followers_list']) == len(result.followers_list)
        
        # Verify insights sections in JSON
        json_insights = json_data['insights']
        verified_non_reciprocal = result.get_verified_non_reciprocal_followers()
        private_non_reciprocal = result.get_private_non_reciprocal_followers()
        high_follower_non_reciprocal = result.get_high_follower_non_reciprocal_followers()
        
        assert len(json_insights['verified_non_reciprocal']) == len(verified_non_reciprocal)
        assert len(json_insights['private_non_reciprocal']) == len(private_non_reciprocal)
        assert len(json_insights['high_follower_non_reciprocal']) == len(high_follower_non_reciprocal)