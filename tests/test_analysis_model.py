"""
Tests for AnalysisResult model.

This module contains tests for the AnalysisResult dataclass to validate
its functionality and data handling capabilities.
"""

import pytest
from datetime import datetime
from instagram_follower_analyzer.models.user import InstagramUser
from instagram_follower_analyzer.models.analysis import AnalysisResult


class TestAnalysisResult:
    """Tests for AnalysisResult model."""
    
    def test_analysis_result_creation(self):
        """Test creating an AnalysisResult with valid data."""
        # Create test users
        following_users = [
            InstagramUser(username="user1", display_name="User One", user_id="1"),
            InstagramUser(username="user2", display_name="User Two", user_id="2"),
            InstagramUser(username="user3", display_name="User Three", user_id="3")
        ]
        
        followers_users = [
            InstagramUser(username="user1", display_name="User One", user_id="1"),
            InstagramUser(username="user4", display_name="User Four", user_id="4")
        ]
        
        non_reciprocal_users = [
            InstagramUser(username="user2", display_name="User Two", user_id="2"),
            InstagramUser(username="user3", display_name="User Three", user_id="3")
        ]
        
        timestamp = datetime.now()
        
        result = AnalysisResult(
            following_list=following_users,
            followers_list=followers_users,
            non_reciprocal_followers=non_reciprocal_users,
            statistics={},
            timestamp=timestamp,
            target_username="testuser"
        )
        
        assert result.target_username == "testuser"
        assert len(result.following_list) == 3
        assert len(result.followers_list) == 2
        assert len(result.non_reciprocal_followers) == 2
        assert result.timestamp == timestamp
    
    def test_generate_summary_statistics(self):
        """Test generating summary statistics."""
        following_users = [
            InstagramUser(username="user1", display_name="User One", user_id="1"),
            InstagramUser(username="user2", display_name="User Two", user_id="2"),
            InstagramUser(username="user3", display_name="User Three", user_id="3")
        ]
        
        followers_users = [
            InstagramUser(username="user1", display_name="User One", user_id="1"),
            InstagramUser(username="user4", display_name="User Four", user_id="4")
        ]
        
        non_reciprocal_users = [
            InstagramUser(username="user2", display_name="User Two", user_id="2"),
            InstagramUser(username="user3", display_name="User Three", user_id="3")
        ]
        
        result = AnalysisResult(
            following_list=following_users,
            followers_list=followers_users,
            non_reciprocal_followers=non_reciprocal_users,
            statistics={},
            timestamp=datetime.now(),
            target_username="testuser"
        )
        
        stats = result.generate_summary_statistics()
        
        assert stats['total_following'] == 3
        assert stats['total_followers'] == 2
        assert stats['non_reciprocal_followers'] == 2
        assert stats['reciprocal_followers'] == 1
        assert stats['non_reciprocal_percentage'] == 66.67
        assert stats['reciprocal_percentage'] == 33.33
        assert stats['follow_ratio'] == 1.5
    
    def test_validation_errors(self):
        """Test validation errors for invalid data."""
        timestamp = datetime.now()
        
        # Test empty target username
        with pytest.raises(ValueError, match="Target username is required"):
            AnalysisResult(
                following_list=[],
                followers_list=[],
                non_reciprocal_followers=[],
                statistics={},
                timestamp=timestamp,
                target_username=""
            )
        
        # Test invalid following list type
        with pytest.raises(ValueError, match="Following list must be a list"):
            AnalysisResult(
                following_list="not a list",
                followers_list=[],
                non_reciprocal_followers=[],
                statistics={},
                timestamp=timestamp,
                target_username="testuser"
            )
    
    def test_to_dict_conversion(self):
        """Test converting AnalysisResult to dictionary."""
        user = InstagramUser(username="testuser", display_name="Test User", user_id="123")
        
        result = AnalysisResult(
            following_list=[user],
            followers_list=[],
            non_reciprocal_followers=[user],
            statistics={'test': 'value'},
            timestamp=datetime(2024, 1, 1, 12, 0, 0),
            target_username="testuser"
        )
        
        result_dict = result.to_dict()
        
        assert result_dict['target_username'] == "testuser"
        assert result_dict['timestamp'] == "2024-01-01T12:00:00"
        assert len(result_dict['following_list']) == 1
        assert result_dict['following_list'][0]['username'] == "testuser"
        assert result_dict['statistics']['test'] == 'value'
    
    def test_string_representation(self):
        """Test string representation of AnalysisResult."""
        result = AnalysisResult(
            following_list=[InstagramUser(username="user1", display_name="User One")],
            followers_list=[],
            non_reciprocal_followers=[InstagramUser(username="user1", display_name="User One")],
            statistics={},
            timestamp=datetime(2024, 1, 1, 12, 0, 0),
            target_username="testuser"
        )
        
        str_repr = str(result)
        
        assert "testuser" in str_repr
        assert "2024-01-01 12:00:00" in str_repr
        assert "Following: 1" in str_repr
        assert "Followers: 0" in str_repr