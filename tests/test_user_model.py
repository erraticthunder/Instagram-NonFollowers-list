"""
Property-based tests for InstagramUser model.

This module contains property-based tests using Hypothesis to validate
the InstagramUser dataclass behavior across many generated inputs.
"""

import pytest
from hypothesis import given, strategies as st, assume
from instagram_follower_analyzer.models.user import InstagramUser


class TestInstagramUserProperties:
    """Property-based tests for InstagramUser model."""

    @given(
        username=st.text(
            alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._',
            min_size=1,
            max_size=30
        ).filter(lambda x: x and not x.startswith('.') and not x.endswith('.') and '..' not in x),
        display_name=st.text(min_size=1, max_size=100),
        user_id=st.one_of(st.none(), st.integers(min_value=1).map(str)),
        is_verified=st.booleans(),
        is_private=st.booleans(),
        follower_count=st.one_of(st.none(), st.integers(min_value=0, max_value=1000000000)),
        following_count=st.one_of(st.none(), st.integers(min_value=0, max_value=1000000000))
    )
    def test_user_data_completeness_property(
        self, username, display_name, user_id, is_verified, is_private, 
        follower_count, following_count
    ):
        """
        **Feature: instagram-follower-analyzer, Property 6: User Data Completeness**
        
        For any user extracted from following or followers lists, the user object 
        should contain username, display name, and user ID when available.
        
        **Validates: Requirements 2.4, 3.4**
        """
        # Create user with generated data
        user = InstagramUser(
            username=username,
            display_name=display_name,
            user_id=user_id,
            is_verified=is_verified,
            is_private=is_private,
            follower_count=follower_count,
            following_count=following_count
        )
        
        # Property: User should always have username and display_name
        assert user.username is not None
        assert user.display_name is not None
        assert len(user.username) > 0
        assert len(user.display_name) > 0
        
        # Property: User ID should be preserved when provided
        assert user.user_id == user_id
        
        # Property: Profile URL should be generated if not provided
        if not user.profile_url:
            expected_url = f"https://www.instagram.com/{username}/"
            assert user.profile_url == expected_url
        
        # Property: Completeness check should work correctly
        expected_complete = bool(username and display_name and user_id)
        assert user.is_complete() == expected_complete
        
        # Property: Validation should pass for valid data
        user.validate()  # Should not raise exception
        
        # Property: String representation should include username and display name
        str_repr = str(user)
        assert username in str_repr
        assert display_name in str_repr


class TestInstagramUserValidation:
    """Unit tests for InstagramUser validation."""
    
    def test_empty_username_raises_error(self):
        """Test that empty username raises ValueError."""
        with pytest.raises(ValueError, match="Username is required"):
            InstagramUser(username="", display_name="Test User")
    
    def test_empty_display_name_raises_error(self):
        """Test that empty display name raises ValueError."""
        with pytest.raises(ValueError, match="Display name is required"):
            InstagramUser(username="testuser", display_name="")
    
    def test_invalid_username_format_raises_error(self):
        """Test that invalid username format raises ValueError."""
        with pytest.raises(ValueError, match="Invalid username format"):
            InstagramUser(username="test@user", display_name="Test User")
    
    def test_invalid_user_id_format_raises_error(self):
        """Test that invalid user_id format raises ValueError."""
        with pytest.raises(ValueError, match="Invalid user_id format"):
            InstagramUser(username="testuser", display_name="Test User", user_id="abc123")
    
    def test_negative_follower_count_raises_error(self):
        """Test that negative follower count raises ValueError."""
        with pytest.raises(ValueError, match="Follower count cannot be negative"):
            InstagramUser(username="testuser", display_name="Test User", follower_count=-1)
    
    def test_negative_following_count_raises_error(self):
        """Test that negative following count raises ValueError."""
        with pytest.raises(ValueError, match="Following count cannot be negative"):
            InstagramUser(username="testuser", display_name="Test User", following_count=-1)


class TestInstagramUserEquality:
    """Unit tests for InstagramUser equality and hashing."""
    
    def test_equality_with_user_id(self):
        """Test that users with same user_id are equal."""
        user1 = InstagramUser(username="user1", display_name="User One", user_id="123")
        user2 = InstagramUser(username="user2", display_name="User Two", user_id="123")
        
        assert user1 == user2
        assert hash(user1) == hash(user2)
    
    def test_equality_without_user_id(self):
        """Test that users with same username are equal when no user_id."""
        user1 = InstagramUser(username="testuser", display_name="User One")
        user2 = InstagramUser(username="testuser", display_name="User Two")
        
        assert user1 == user2
        assert hash(user1) == hash(user2)
    
    def test_inequality_different_users(self):
        """Test that different users are not equal."""
        user1 = InstagramUser(username="user1", display_name="User One", user_id="123")
        user2 = InstagramUser(username="user2", display_name="User Two", user_id="456")
        
        assert user1 != user2
        assert hash(user1) != hash(user2)