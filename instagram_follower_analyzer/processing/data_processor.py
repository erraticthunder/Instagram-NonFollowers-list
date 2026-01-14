"""Data processing module for Instagram follower analysis."""

import re
from typing import List, Dict, Any
from datetime import datetime
import logging

from instagram_follower_analyzer.models.user import InstagramUser
from instagram_follower_analyzer.models.analysis import AnalysisResult
from instagram_follower_analyzer.models.exceptions import ValidationError


class DataProcessor:
    """Processes Instagram follower data to identify non-reciprocal followers."""
    
    def __init__(self, filtering_config=None):
        self.logger = logging.getLogger(__name__)
        self.filtering_config = filtering_config or {}
    
    def process_analysis(self, following_list: List[InstagramUser], followers_list: List[InstagramUser], target_username: str = "unknown") -> AnalysisResult:
        self.logger.info(f"Processing analysis for {len(following_list)} following, {len(followers_list)} followers")
        
        if not isinstance(following_list, list):
            raise ValidationError("Expected list of users for following list")
        if not isinstance(followers_list, list):
            raise ValidationError("Expected list of users for followers list")
        
        validated_following = self.validate_collected_data(following_list, "following list")
        validated_followers = self.validate_collected_data(followers_list, "followers list")
        
        non_reciprocal = self._find_non_reciprocal_followers(validated_following, validated_followers)
        stats = self._calculate_statistics(validated_following, validated_followers, non_reciprocal)
        
        self.logger.info(f"Analysis complete: {len(non_reciprocal)} non-reciprocal followers found")
        
        return AnalysisResult(
            following_list=validated_following,
            followers_list=validated_followers,
            non_reciprocal_followers=non_reciprocal,
            statistics=stats,
            timestamp=datetime.now(),
            target_username=target_username
        )
    
    def validate_collected_data(self, users: List, data_type: str) -> List[InstagramUser]:
        if not isinstance(users, list):
            raise ValidationError(f"Expected list for {data_type}")
        
        if not users:
            return []
        
        valid_users = []
        
        for user in users:
            if isinstance(user, InstagramUser):
                try:
                    self._validate_user_data(user, data_type)
                    valid_users.append(user)
                except ValidationError as e:
                    self.logger.warning(f"Invalid user data in {data_type}: {e}")
                    continue
            else:
                self.logger.warning(f"Non-InstagramUser object in {data_type}: {type(user)}")
                continue
        
        if not valid_users and users:
            raise ValidationError(f"No valid users found in {data_type} after validation")
        
        return valid_users
    
    def _validate_user_data(self, user: InstagramUser, context: str) -> None:
        if not user.username:
            raise ValidationError(f"User in {context} has empty username")
        
        if not self._is_valid_username(user.username):
            raise ValidationError(f"User {user.username} in {context} has invalid username format")
        
        if user.user_id is not None:
            if not isinstance(user.user_id, str):
                raise ValidationError(f"User {user.username} user_id must be a string")
            if user.user_id == "":
                raise ValidationError(f"User {user.username} user_id cannot be empty string")
            if not user.user_id.isdigit():
                raise ValidationError(f"User {user.username} user_id must be numeric")
        
        if user.profile_url and not self._is_valid_profile_url(user.profile_url):
            raise ValidationError(f"User {user.username} in {context} has invalid profile_url format")
        
        if user.follower_count is not None:
            if not isinstance(user.follower_count, int) or user.follower_count < 0:
                raise ValidationError(f"User {user.username} follower_count must be non-negative integer")
        
        if user.following_count is not None:
            if not isinstance(user.following_count, int) or user.following_count < 0:
                raise ValidationError(f"User {user.username} following_count must be non-negative integer")
        
        if not isinstance(user.is_verified, bool):
            raise ValidationError(f"User {user.username} is_verified must be boolean")
        
        if not isinstance(user.is_private, bool):
            raise ValidationError(f"User {user.username} is_private must be boolean")
    
    def _is_valid_username(self, username: str) -> bool:
        if not isinstance(username, str) or not username or len(username) > 30:
            return False
        
        if username.startswith('.') or username.endswith('.'):
            return False
        
        if '..' in username:
            return False
        
        if not re.match(r'^[a-zA-Z0-9._]+$', username):
            return False
        
        return True
    
    def _is_valid_profile_url(self, url: str) -> bool:
        if not url:
            return False
        
        patterns = [r'^https?://(www\.)?instagram\.com/[a-zA-Z0-9._]+/?$']
        return any(re.match(pattern, url) for pattern in patterns)
    
    def _find_non_reciprocal_followers(self, following_list: List[InstagramUser], followers_list: List[InstagramUser]) -> List[InstagramUser]:
        followers_by_id = {}
        followers_by_username = {}
        
        for follower in followers_list:
            if follower.user_id:
                followers_by_id[follower.user_id] = follower
            if follower.username:
                followers_by_username[follower.username.lower()] = follower
        
        non_reciprocal = []
        
        for following_user in following_list:
            is_reciprocal = False
            
            if following_user.user_id and following_user.user_id in followers_by_id:
                is_reciprocal = True
            elif following_user.username and following_user.username.lower() in followers_by_username:
                is_reciprocal = True
            
            if not is_reciprocal:
                non_reciprocal.append(following_user)
        
        return non_reciprocal
    
    def _calculate_statistics(self, following_list: List[InstagramUser], followers_list: List[InstagramUser], non_reciprocal: List[InstagramUser]) -> Dict[str, Any]:
        following_count = len(following_list)
        followers_count = len(followers_list)
        non_reciprocal_count = len(non_reciprocal)
        reciprocal_count = following_count - non_reciprocal_count
        
        return {
            'following_count': following_count,
            'followers_count': followers_count,
            'reciprocal_count': reciprocal_count,
            'non_reciprocal_count': non_reciprocal_count,
            'reciprocal_percentage': round((reciprocal_count / following_count * 100) if following_count > 0 else 0, 2),
            'non_reciprocal_percentage': round((non_reciprocal_count / following_count * 100) if following_count > 0 else 0, 2),
            'follower_to_following_ratio': round(followers_count / following_count, 2) if following_count > 0 else 0
        }
