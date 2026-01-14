"""
Test fixtures and mock data generators for Instagram Follower Analyzer.

This module provides reusable test data generators and mock Instagram responses
for development and testing purposes.
"""

import random
from typing import List, Dict, Any
from datetime import datetime, timedelta

from instagram_follower_analyzer.models.user import InstagramUser
from instagram_follower_analyzer.models.analysis import AnalysisResult


class MockInstagramDataGenerator:
    """Generate realistic mock Instagram data for testing."""
    
    # Sample data for generating realistic usernames and display names
    FIRST_NAMES = [
        "Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Avery", "Quinn",
        "Sam", "Jamie", "Drew", "Blake", "Cameron", "Dakota", "Emerson", "Finley",
        "Harper", "Hayden", "Jesse", "Kai", "Logan", "Marley", "Parker", "Reese",
        "Rowan", "Sage", "Skyler", "Spencer", "Sydney", "Tatum"
    ]
    
    LAST_NAMES = [
        "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
        "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
        "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Thompson", "White",
        "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker"
    ]
    
    USERNAME_SUFFIXES = [
        "official", "real", "the", "ig", "insta", "gram", "photos", "pics",
        "daily", "life", "world", "vibes", "aesthetic", "art", "creative"
    ]
    
    def __init__(self, seed: int = None):
        """
        Initialize the mock data generator.
        
        Args:
            seed: Random seed for reproducible test data
        """
        if seed is not None:
            random.seed(seed)
        self.used_usernames = set()
        self.used_user_ids = set()
    
    def generate_username(self, base: str = None) -> str:
        """
        Generate a realistic Instagram username.
        
        Args:
            base: Optional base name to use
            
        Returns:
            Valid Instagram username
        """
        if base:
            username = base.lower().replace(" ", "_")
        else:
            # Generate from first/last name combination
            first = random.choice(self.FIRST_NAMES).lower()
            last = random.choice(self.LAST_NAMES).lower()
            
            # Various username patterns
            patterns = [
                f"{first}{last}",
                f"{first}.{last}",
                f"{first}_{last}",
                f"{first}{last}{random.randint(1, 999)}",
                f"{first}.{last}.{random.choice(self.USERNAME_SUFFIXES)}",
                f"{first}_{random.choice(self.USERNAME_SUFFIXES)}",
            ]
            username = random.choice(patterns)
        
        # Ensure uniqueness
        counter = 1
        original_username = username
        while username in self.used_usernames:
            username = f"{original_username}{counter}"
            counter += 1
        
        self.used_usernames.add(username)
        return username
    
    def generate_display_name(self, username: str = None) -> str:
        """
        Generate a realistic display name.
        
        Args:
            username: Optional username to base display name on
            
        Returns:
            Display name
        """
        if username and random.random() < 0.3:
            # Sometimes display name matches username
            return username.replace("_", " ").replace(".", " ").title()
        
        # Generate random display name
        first = random.choice(self.FIRST_NAMES)
        last = random.choice(self.LAST_NAMES)
        
        patterns = [
            f"{first} {last}",
            f"{first}",
            f"{first} {last[0]}.",
            f"{first} | {random.choice(['Artist', 'Creator', 'Photographer', 'Designer'])}",
            f"✨ {first} {last} ✨",
        ]
        
        return random.choice(patterns)
    
    def generate_user_id(self) -> str:
        """
        Generate a unique user ID.
        
        Returns:
            Numeric string user ID
        """
        while True:
            user_id = str(random.randint(1000000, 9999999999))
            if user_id not in self.used_user_ids:
                self.used_user_ids.add(user_id)
                return user_id
    
    def generate_user(self, username: str = None, **kwargs) -> InstagramUser:
        """
        Generate a single mock Instagram user.
        
        Args:
            username: Optional specific username
            **kwargs: Override any user attributes
            
        Returns:
            InstagramUser instance
        """
        if username is None:
            username = self.generate_username()
        
        # Default values with realistic distributions
        defaults = {
            'username': username,
            'display_name': self.generate_display_name(username),
            'user_id': self.generate_user_id(),
            'profile_url': f"https://instagram.com/{username}",
            'is_verified': random.random() < 0.05,  # 5% verified
            'is_private': random.random() < 0.30,  # 30% private
            'follower_count': random.randint(50, 50000),
            'following_count': random.randint(50, 2000),
        }
        
        # Override with provided kwargs
        defaults.update(kwargs)
        
        return InstagramUser(**defaults)
    
    def generate_user_list(self, count: int, **kwargs) -> List[InstagramUser]:
        """
        Generate a list of mock Instagram users.
        
        Args:
            count: Number of users to generate
            **kwargs: Common attributes for all users
            
        Returns:
            List of InstagramUser instances
        """
        return [self.generate_user(**kwargs) for _ in range(count)]
    
    def generate_realistic_scenario(
        self,
        following_count: int = 500,
        followers_count: int = 400,
        overlap_percentage: float = 0.7
    ) -> Dict[str, List[InstagramUser]]:
        """
        Generate a realistic scenario with following/followers lists.
        
        Args:
            following_count: Number of users being followed
            followers_count: Number of followers
            overlap_percentage: Percentage of following that follow back (0.0-1.0)
            
        Returns:
            Dictionary with 'following', 'followers', and 'non_reciprocal' lists
        """
        # Generate following list
        following_list = self.generate_user_list(following_count)
        
        # Calculate overlap
        overlap_count = int(following_count * overlap_percentage)
        
        # Select users who follow back
        reciprocal_users = random.sample(following_list, overlap_count)
        
        # Generate additional followers (not in following list)
        additional_followers_count = max(0, followers_count - overlap_count)
        additional_followers = self.generate_user_list(additional_followers_count)
        
        # Combine to create followers list
        followers_list = reciprocal_users + additional_followers
        random.shuffle(followers_list)
        
        # Identify non-reciprocal followers
        reciprocal_ids = {user.user_id for user in reciprocal_users}
        non_reciprocal = [user for user in following_list if user.user_id not in reciprocal_ids]
        
        return {
            'following': following_list,
            'followers': followers_list,
            'non_reciprocal': non_reciprocal
        }
    
    def generate_analysis_result(
        self,
        target_username: str = "testuser",
        following_count: int = 500,
        followers_count: int = 400,
        overlap_percentage: float = 0.7
    ) -> AnalysisResult:
        """
        Generate a complete mock analysis result.
        
        Args:
            target_username: Username being analyzed
            following_count: Number of users being followed
            followers_count: Number of followers
            overlap_percentage: Percentage of following that follow back
            
        Returns:
            AnalysisResult instance
        """
        scenario = self.generate_realistic_scenario(
            following_count, followers_count, overlap_percentage
        )
        
        following_list = scenario['following']
        followers_list = scenario['followers']
        non_reciprocal = scenario['non_reciprocal']
        
        reciprocal_count = following_count - len(non_reciprocal)
        
        statistics = {
            'following_count': following_count,
            'followers_count': followers_count,
            'reciprocal_count': reciprocal_count,
            'non_reciprocal_count': len(non_reciprocal),
            'reciprocal_percentage': round((reciprocal_count / following_count * 100) if following_count > 0 else 0, 2),
            'non_reciprocal_percentage': round((len(non_reciprocal) / following_count * 100) if following_count > 0 else 0, 2),
            'follower_to_following_ratio': round(followers_count / following_count, 2) if following_count > 0 else 0
        }
        
        return AnalysisResult(
            following_list=following_list,
            followers_list=followers_list,
            non_reciprocal_followers=non_reciprocal,
            statistics=statistics,
            timestamp=datetime.now(),
            target_username=target_username
        )


class MockInstagramWebResponses:
    """Mock Instagram web interface responses for testing scrapers."""
    
    @staticmethod
    def mock_login_page_html() -> str:
        """Generate mock HTML for Instagram login page."""
        return """
        <!DOCTYPE html>
        <html>
        <head><title>Instagram</title></head>
        <body>
            <form method="post">
                <input type="text" name="username" placeholder="Username" />
                <input type="password" name="password" placeholder="Password" />
                <button type="submit">Log In</button>
            </form>
        </body>
        </html>
        """
    
    @staticmethod
    def mock_profile_page_html(username: str, follower_count: int, following_count: int) -> str:
        """Generate mock HTML for Instagram profile page."""
        return f"""
        <!DOCTYPE html>
        <html>
        <head><title>@{username} • Instagram</title></head>
        <body>
            <div class="profile">
                <h1>{username}</h1>
                <div class="stats">
                    <span class="followers">{follower_count} followers</span>
                    <span class="following">{following_count} following</span>
                </div>
            </div>
        </body>
        </html>
        """
    
    @staticmethod
    def mock_followers_list_json(users: List[InstagramUser]) -> Dict[str, Any]:
        """Generate mock JSON response for followers list API."""
        return {
            "data": {
                "user": {
                    "edge_followed_by": {
                        "count": len(users),
                        "page_info": {
                            "has_next_page": False,
                            "end_cursor": None
                        },
                        "edges": [
                            {
                                "node": {
                                    "id": user.user_id,
                                    "username": user.username,
                                    "full_name": user.display_name,
                                    "profile_pic_url": f"https://instagram.com/profile/{user.username}.jpg",
                                    "is_verified": user.is_verified,
                                    "is_private": user.is_private
                                }
                            }
                            for user in users
                        ]
                    }
                }
            },
            "status": "ok"
        }
    
    @staticmethod
    def mock_following_list_json(users: List[InstagramUser]) -> Dict[str, Any]:
        """Generate mock JSON response for following list API."""
        return {
            "data": {
                "user": {
                    "edge_follow": {
                        "count": len(users),
                        "page_info": {
                            "has_next_page": False,
                            "end_cursor": None
                        },
                        "edges": [
                            {
                                "node": {
                                    "id": user.user_id,
                                    "username": user.username,
                                    "full_name": user.display_name,
                                    "profile_pic_url": f"https://instagram.com/profile/{user.username}.jpg",
                                    "is_verified": user.is_verified,
                                    "is_private": user.is_private
                                }
                            }
                            for user in users
                        ]
                    }
                }
            },
            "status": "ok"
        }
    
    @staticmethod
    def mock_rate_limit_response() -> Dict[str, Any]:
        """Generate mock rate limit error response."""
        return {
            "message": "rate limited",
            "status": "fail"
        }
    
    @staticmethod
    def mock_authentication_error_response() -> Dict[str, Any]:
        """Generate mock authentication error response."""
        return {
            "message": "checkpoint_required",
            "checkpoint_url": "https://instagram.com/challenge/",
            "status": "fail"
        }


# Pytest fixtures for easy use in tests
def pytest_generate_tests(metafunc):
    """Generate parameterized tests with mock data."""
    if "mock_user" in metafunc.fixturenames:
        generator = MockInstagramDataGenerator(seed=42)
        users = [generator.generate_user() for _ in range(5)]
        metafunc.parametrize("mock_user", users)
    
    if "mock_scenario" in metafunc.fixturenames:
        generator = MockInstagramDataGenerator(seed=42)
        scenarios = [
            generator.generate_realistic_scenario(100, 80, 0.7),
            generator.generate_realistic_scenario(500, 400, 0.6),
            generator.generate_realistic_scenario(1000, 1200, 0.8),
        ]
        metafunc.parametrize("mock_scenario", scenarios)


if __name__ == "__main__":
    # Example usage
    generator = MockInstagramDataGenerator(seed=42)
    
    print("=== Sample Users ===")
    for i in range(5):
        user = generator.generate_user()
        print(f"{user.username} (@{user.display_name}) - ID: {user.user_id}")
        print(f"  Verified: {user.is_verified}, Private: {user.is_private}")
        print(f"  Followers: {user.follower_count}, Following: {user.following_count}")
        print()
    
    print("\n=== Realistic Scenario ===")
    scenario = generator.generate_realistic_scenario(100, 80, 0.7)
    print(f"Following: {len(scenario['following'])} users")
    print(f"Followers: {len(scenario['followers'])} users")
    print(f"Non-reciprocal: {len(scenario['non_reciprocal'])} users")
    
    print("\n=== Analysis Result ===")
    result = generator.generate_analysis_result("testuser", 200, 150, 0.65)
    print(f"Target: @{result.target_username}")
    print(f"Following: {len(result.following_list)}")
    print(f"Followers: {len(result.followers_list)}")
    print(f"Non-reciprocal: {len(result.non_reciprocal_followers)}")
    print(f"Statistics: {result.statistics}")
