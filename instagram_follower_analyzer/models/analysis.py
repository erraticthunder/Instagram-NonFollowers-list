"""
Analysis result data model.

This module defines the AnalysisResult dataclass for storing the results
of Instagram follower analysis.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Any

from .user import InstagramUser


@dataclass
class AnalysisResult:
    """
    Represents the complete result of an Instagram follower analysis.
    
    This dataclass stores all the data collected and processed during
    a follower analysis session, including lists of followers, following,
    non-reciprocal followers, and summary statistics.
    """
    following_list: List[InstagramUser]
    followers_list: List[InstagramUser]
    non_reciprocal_followers: List[InstagramUser]
    statistics: Dict[str, Any]
    timestamp: datetime
    target_username: str

    def __post_init__(self):
        """Validate analysis result data after initialization."""
        self.validate()

    def validate(self) -> None:
        """
        Validate the analysis result data for completeness and correctness.
        
        Raises:
            ValueError: If required fields are missing or invalid
        """
        if not self.target_username:
            raise ValueError("Target username is required")
        
        if not isinstance(self.following_list, list):
            raise ValueError("Following list must be a list")
        
        if not isinstance(self.followers_list, list):
            raise ValueError("Followers list must be a list")
        
        if not isinstance(self.non_reciprocal_followers, list):
            raise ValueError("Non-reciprocal followers list must be a list")
        
        if not isinstance(self.statistics, dict):
            raise ValueError("Statistics must be a dictionary")
        
        if not isinstance(self.timestamp, datetime):
            raise ValueError("Timestamp must be a datetime object")
        
        # Validate that all list items are InstagramUser instances
        for user in self.following_list:
            if not isinstance(user, InstagramUser):
                raise ValueError("All items in following_list must be InstagramUser instances")
        
        for user in self.followers_list:
            if not isinstance(user, InstagramUser):
                raise ValueError("All items in followers_list must be InstagramUser instances")
        
        for user in self.non_reciprocal_followers:
            if not isinstance(user, InstagramUser):
                raise ValueError("All items in non_reciprocal_followers must be InstagramUser instances")

    def generate_summary_statistics(self) -> Dict[str, Any]:
        """
        Generate comprehensive summary statistics for the analysis.
        
        Returns:
            Dict[str, Any]: Dictionary containing various statistics
        """
        total_following = len(self.following_list)
        total_followers = len(self.followers_list)
        total_non_reciprocal = len(self.non_reciprocal_followers)
        
        # Calculate reciprocal followers (mutual follows)
        reciprocal_count = total_following - total_non_reciprocal
        
        # Calculate percentages
        non_reciprocal_percentage = (total_non_reciprocal / total_following * 100) if total_following > 0 else 0
        reciprocal_percentage = (reciprocal_count / total_following * 100) if total_following > 0 else 0
        
        # Calculate follow ratio (following/followers)
        follow_ratio = total_following / total_followers if total_followers > 0 else float('inf')
        
        statistics = {
            'target_username': self.target_username,
            'analysis_timestamp': self.timestamp.isoformat(),
            'total_following': total_following,
            'total_followers': total_followers,
            'reciprocal_followers': reciprocal_count,
            'non_reciprocal_followers': total_non_reciprocal,
            'non_reciprocal_percentage': round(non_reciprocal_percentage, 2),
            'reciprocal_percentage': round(reciprocal_percentage, 2),
            'follow_ratio': round(follow_ratio, 2) if follow_ratio != float('inf') else 'inf',
            'followers_not_following_back': total_followers - reciprocal_count,
        }
        
        # Update the internal statistics
        self.statistics.update(statistics)
        
        return statistics

    def get_verified_non_reciprocal_followers(self) -> List[InstagramUser]:
        """
        Get non-reciprocal followers who are verified accounts.
        
        Returns:
            List[InstagramUser]: List of verified non-reciprocal followers
        """
        return [user for user in self.non_reciprocal_followers if user.is_verified]

    def get_private_non_reciprocal_followers(self) -> List[InstagramUser]:
        """
        Get non-reciprocal followers who have private accounts.
        
        Returns:
            List[InstagramUser]: List of private non-reciprocal followers
        """
        return [user for user in self.non_reciprocal_followers if user.is_private]

    def get_high_follower_non_reciprocal_followers(self, threshold: int = 10000) -> List[InstagramUser]:
        """
        Get non-reciprocal followers who have high follower counts.
        
        Args:
            threshold (int): Minimum follower count threshold
            
        Returns:
            List[InstagramUser]: List of high-follower non-reciprocal followers
        """
        return [
            user for user in self.non_reciprocal_followers 
            if user.follower_count is not None and user.follower_count >= threshold
        ]

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the analysis result to a dictionary for serialization.
        
        Returns:
            Dict[str, Any]: Dictionary representation of the analysis result
        """
        return {
            'target_username': self.target_username,
            'timestamp': self.timestamp.isoformat(),
            'following_list': [
                {
                    'username': user.username,
                    'display_name': user.display_name,
                    'user_id': user.user_id,
                    'profile_url': user.profile_url,
                    'is_verified': user.is_verified,
                    'is_private': user.is_private,
                    'follower_count': user.follower_count,
                    'following_count': user.following_count
                }
                for user in self.following_list
            ],
            'followers_list': [
                {
                    'username': user.username,
                    'display_name': user.display_name,
                    'user_id': user.user_id,
                    'profile_url': user.profile_url,
                    'is_verified': user.is_verified,
                    'is_private': user.is_private,
                    'follower_count': user.follower_count,
                    'following_count': user.following_count
                }
                for user in self.followers_list
            ],
            'non_reciprocal_followers': [
                {
                    'username': user.username,
                    'display_name': user.display_name,
                    'user_id': user.user_id,
                    'profile_url': user.profile_url,
                    'is_verified': user.is_verified,
                    'is_private': user.is_private,
                    'follower_count': user.follower_count,
                    'following_count': user.following_count
                }
                for user in self.non_reciprocal_followers
            ],
            'statistics': self.statistics
        }

    def __str__(self) -> str:
        """
        String representation of the analysis result.
        
        Returns:
            str: Formatted analysis summary
        """
        stats = self.generate_summary_statistics()
        return (
            f"Instagram Analysis for @{self.target_username}\n"
            f"Analysis Date: {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"Following: {stats['total_following']}\n"
            f"Followers: {stats['total_followers']}\n"
            f"Non-reciprocal Followers: {stats['non_reciprocal_followers']} "
            f"({stats['non_reciprocal_percentage']}%)\n"
            f"Follow Ratio: {stats['follow_ratio']}"
        )