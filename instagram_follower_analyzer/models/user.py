"""
Instagram User data model.

This module defines the InstagramUser dataclass for representing Instagram user data
collected during follower analysis.
"""

from dataclasses import dataclass
from typing import Optional
import re


@dataclass
class InstagramUser:
    """
    Represents an Instagram user with their profile information.
    
    This dataclass stores the essential information about an Instagram user
    that is collected during the follower analysis process.
    """
    username: str
    display_name: str
    user_id: Optional[str] = None
    profile_url: str = ""
    is_verified: bool = False
    is_private: bool = False
    follower_count: Optional[int] = None
    following_count: Optional[int] = None

    def __post_init__(self):
        """Validate user data after initialization."""
        self.validate()

    def validate(self) -> None:
        """
        Validate the user data for completeness and correctness.
        
        Raises:
            ValueError: If required fields are missing or invalid
        """
        if not self.username:
            raise ValueError("Username is required")
        
        if not self.display_name:
            raise ValueError("Display name is required")
        
        # Validate username format (Instagram usernames can contain letters, numbers, periods, and underscores)
        if not re.match(r'^[a-zA-Z0-9._]+$', self.username):
            raise ValueError(f"Invalid username format: {self.username}")
        
        # Validate user_id format if provided (should be numeric string)
        if self.user_id is not None and not self.user_id.isdigit():
            raise ValueError(f"Invalid user_id format: {self.user_id}")
        
        # Validate follower/following counts if provided
        if self.follower_count is not None and self.follower_count < 0:
            raise ValueError("Follower count cannot be negative")
        
        if self.following_count is not None and self.following_count < 0:
            raise ValueError("Following count cannot be negative")
        
        # Generate profile URL if not provided
        if not self.profile_url and self.username:
            self.profile_url = f"https://www.instagram.com/{self.username}/"

    def is_complete(self) -> bool:
        """
        Check if the user data contains all essential information.
        
        Returns:
            bool: True if username, display_name, and user_id are all present
        """
        return bool(self.username and self.display_name and self.user_id)

    def __eq__(self, other) -> bool:
        """
        Compare users based on user_id if available, otherwise username.
        
        Args:
            other: Another InstagramUser instance
            
        Returns:
            bool: True if users are considered the same
        """
        if not isinstance(other, InstagramUser):
            return False
        
        # Prefer user_id comparison if both users have it
        if self.user_id and other.user_id:
            return self.user_id == other.user_id
        
        # Fall back to username comparison
        return self.username.lower() == other.username.lower()

    def __hash__(self) -> int:
        """
        Generate hash based on user_id if available, otherwise username.
        
        Returns:
            int: Hash value for the user
        """
        if self.user_id:
            return hash(self.user_id)
        return hash(self.username.lower())

    def __str__(self) -> str:
        """
        String representation of the user.
        
        Returns:
            str: Formatted user information
        """
        verified_indicator = " ✓" if self.is_verified else ""
        private_indicator = " 🔒" if self.is_private else ""
        return f"{self.display_name} (@{self.username}){verified_indicator}{private_indicator}"