"""
Property-based tests for DataProcessor.

This module contains property-based tests using Hypothesis to validate
the DataProcessor list comparison logic across many generated inputs.
"""

import pytest
from hypothesis import given, strategies as st, assume
from typing import List
from instagram_follower_analyzer.processing.data_processor import DataProcessor
from instagram_follower_analyzer.models.user import InstagramUser
from instagram_follower_analyzer.models.exceptions import ValidationError


# Strategy for generating valid Instagram usernames
username_strategy = st.text(
    alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._',
    min_size=1,
    max_size=30
).filter(lambda x: x and not x.startswith('.') and not x.endswith('.') and '..' not in x)

# Strategy for generating InstagramUser objects
user_strategy = st.builds(
    InstagramUser,
    username=username_strategy,
    display_name=st.text(min_size=1, max_size=100),
    user_id=st.one_of(st.none(), st.integers(min_value=1, max_value=999999999).map(str)),
    is_verified=st.booleans(),
    is_private=st.booleans(),
    follower_count=st.one_of(st.none(), st.integers(min_value=0, max_value=1000000)),
    following_count=st.one_of(st.none(), st.integers(min_value=0, max_value=1000000))
)


class TestDataProcessorProperties:
    """Property-based tests for DataProcessor."""

    @given(
        following_users=st.lists(user_strategy, min_size=0, max_size=10),
        followers_users=st.lists(user_strategy, min_size=0, max_size=10)
    )
    def test_list_comparison_accuracy_property(self, following_users: List[InstagramUser], followers_users: List[InstagramUser]):
        """
        **Feature: instagram-follower-analyzer, Property 8: List Comparison Accuracy**
        
        For any pair of following and followers lists, the non-reciprocal followers 
        should be exactly those users present in following but absent from followers.
        
        **Validates: Requirements 4.2**
        """
        # Ensure unique usernames within each list to avoid conflicts
        following_users = self._make_users_unique(following_users)
        followers_users = self._make_users_unique(followers_users)
        
        processor = DataProcessor()
        
        # Process the analysis
        result = processor.process_analysis(following_users, followers_users, "test_user")
        
        # Property: Non-reciprocal followers should be exactly those in following but not in followers
        non_reciprocal = result.non_reciprocal_followers
        
        # Create lookup structures like DataProcessor does
        followers_by_id = {}
        followers_by_username = {}
        
        for follower in followers_users:
            if follower.user_id:
                followers_by_id[follower.user_id] = follower
            if follower.username:
                followers_by_username[follower.username.lower()] = follower
        
        # Verify each non-reciprocal follower is in following list
        for non_reciprocal_user in non_reciprocal:
            assert non_reciprocal_user in following_users, f"Non-reciprocal user {non_reciprocal_user.username} not found in following list"
        
        # Verify each non-reciprocal follower is NOT matched in followers list using DataProcessor logic
        for non_reciprocal_user in non_reciprocal:
            is_matched = False
            
            # Use the same logic as the updated DataProcessor
            user_has_id = non_reciprocal_user.user_id is not None and non_reciprocal_user.user_id != ""
            
            if user_has_id:
                # User has ID - only check ID match
                if non_reciprocal_user.user_id in followers_by_id:
                    is_matched = True
            else:
                # User has no ID - check username match
                if non_reciprocal_user.username and non_reciprocal_user.username.lower() in followers_by_username:
                    is_matched = True
            
            assert not is_matched, f"Non-reciprocal user {non_reciprocal_user.username} should not be matched in followers list"
        
        # Verify that users in following who ARE matched in followers are NOT in non-reciprocal list
        for following_user in following_users:
            is_matched = False
            
            # Use the same logic as the updated DataProcessor
            user_has_id = following_user.user_id is not None and following_user.user_id != ""
            
            if user_has_id:
                # User has ID - only use ID-based matching
                if following_user.user_id in followers_by_id:
                    is_matched = True
            else:
                # User has no ID - use username matching
                if following_user.username and following_user.username.lower() in followers_by_username:
                    is_matched = True
            
            if is_matched:
                assert following_user not in non_reciprocal, f"Matched user {following_user.username} incorrectly marked as non-reciprocal"
        
        # Property: The count of matched + non-reciprocal should equal following count
        matched_count = 0
        for following_user in following_users:
            is_matched = False
            
            # Use the same logic as the updated DataProcessor
            user_has_id = following_user.user_id is not None and following_user.user_id != ""
            
            if user_has_id:
                # User has ID - only use ID-based matching
                if following_user.user_id in followers_by_id:
                    is_matched = True
            else:
                # User has no ID - use username matching
                if following_user.username and following_user.username.lower() in followers_by_username:
                    is_matched = True
            
            if is_matched:
                matched_count += 1
        
        total_accounted = matched_count + len(non_reciprocal)
        assert total_accounted == len(following_users), f"Matched ({matched_count}) + non-reciprocal ({len(non_reciprocal)}) count doesn't match following count ({len(following_users)})"
        
        # Property: No duplicates in non-reciprocal list
        non_reciprocal_usernames = [user.username for user in non_reciprocal]
        assert len(non_reciprocal_usernames) == len(set(non_reciprocal_usernames)), "Duplicate users found in non-reciprocal list"
        
        # Property: Statistics should be consistent with actual counts
        stats = result.statistics
        assert stats['following_count'] == len(following_users)
        assert stats['followers_count'] == len(followers_users)
        assert stats['non_reciprocal_count'] == len(non_reciprocal)
        assert stats['reciprocal_count'] == matched_count
        assert stats['reciprocal_count'] + stats['non_reciprocal_count'] == stats['following_count']

    @given(
        following_users=st.lists(user_strategy, min_size=1, max_size=10),
        followers_users=st.lists(user_strategy, min_size=0, max_size=10)
    )
    def test_user_detail_preservation_property(self, following_users: List[InstagramUser], followers_users: List[InstagramUser]):
        """
        **Feature: instagram-follower-analyzer, Property 9: User Detail Preservation**
        
        For any non-reciprocal follower identified, all user details from the original 
        following list should be preserved in the result.
        
        **Validates: Requirements 4.3**
        """
        # Ensure unique usernames within each list to avoid conflicts
        following_users = self._make_users_unique(following_users)
        followers_users = self._make_users_unique(followers_users)
        
        processor = DataProcessor()
        
        # Process the analysis
        result = processor.process_analysis(following_users, followers_users, "test_user")
        
        # Property: Each non-reciprocal follower should be identical to the original user in following list
        non_reciprocal = result.non_reciprocal_followers
        
        for non_reciprocal_user in non_reciprocal:
            # Find the original user in the following list
            original_user = None
            for following_user in following_users:
                # Use the same matching logic as DataProcessor
                if following_user.user_id and non_reciprocal_user.user_id:
                    if following_user.user_id == non_reciprocal_user.user_id:
                        original_user = following_user
                        break
                elif following_user.username.lower() == non_reciprocal_user.username.lower():
                    original_user = following_user
                    break
            
            # Verify the original user was found
            assert original_user is not None, f"Non-reciprocal user {non_reciprocal_user.username} not found in original following list"
            
            # Property: All user details should be preserved exactly
            assert non_reciprocal_user.username == original_user.username, f"Username not preserved: {non_reciprocal_user.username} != {original_user.username}"
            assert non_reciprocal_user.display_name == original_user.display_name, f"Display name not preserved: {non_reciprocal_user.display_name} != {original_user.display_name}"
            assert non_reciprocal_user.user_id == original_user.user_id, f"User ID not preserved: {non_reciprocal_user.user_id} != {original_user.user_id}"
            assert non_reciprocal_user.profile_url == original_user.profile_url, f"Profile URL not preserved: {non_reciprocal_user.profile_url} != {original_user.profile_url}"
            assert non_reciprocal_user.is_verified == original_user.is_verified, f"Verification status not preserved: {non_reciprocal_user.is_verified} != {original_user.is_verified}"
            assert non_reciprocal_user.is_private == original_user.is_private, f"Private status not preserved: {non_reciprocal_user.is_private} != {original_user.is_private}"
            assert non_reciprocal_user.follower_count == original_user.follower_count, f"Follower count not preserved: {non_reciprocal_user.follower_count} != {original_user.follower_count}"
            assert non_reciprocal_user.following_count == original_user.following_count, f"Following count not preserved: {non_reciprocal_user.following_count} != {original_user.following_count}"
            
            # Property: The objects should be the same reference (DataProcessor should not create new objects)
            assert non_reciprocal_user is original_user, f"Non-reciprocal user should be the same object reference as original user for {original_user.username}"

    @given(st.integers(min_value=1, max_value=5))
    def test_id_based_matching_property(self, num_users: int):
        """
        **Feature: instagram-follower-analyzer, Property 10: ID-Based Matching**
        
        For any user comparison, matching should be based on user IDs when available, not usernames.
        
        **Validates: Requirements 4.4**
        """
        processor = DataProcessor()
        
        # Test Case 1: Users with matching IDs should be considered reciprocal regardless of username differences
        following_user = InstagramUser(
            username="following_user",
            display_name="Following User",
            user_id="12345",
            profile_url="https://instagram.com/following_user",
            is_verified=False,
            is_private=False,
            follower_count=100,
            following_count=200
        )
        
        # Create a follower with same ID but different username
        matching_follower = InstagramUser(
            username="different_username",  # Different username
            display_name="Different Display Name",
            user_id="12345",  # Same ID - this should match
            profile_url="https://instagram.com/different",
            is_verified=True,
            is_private=True,
            follower_count=777,
            following_count=666
        )
        
        result = processor.process_analysis([following_user], [matching_follower], "test_user")
        non_reciprocal = result.non_reciprocal_followers
        
        # The following user should NOT be in non-reciprocal list because ID matches
        # This tests that ID takes precedence over username
        assert following_user not in non_reciprocal, f"User {following_user.username} should be reciprocal due to ID match (ID: {following_user.user_id}) even with different username"
        
        # Test Case 2: Users with different IDs should be non-reciprocal even if usernames are similar
        following_user2 = InstagramUser(
            username="same_username",
            display_name="Following User 2",
            user_id="11111",
            profile_url="https://instagram.com/following_user2",
            is_verified=False,
            is_private=False,
            follower_count=100,
            following_count=200
        )
        
        # Create a follower with different ID but same username
        non_matching_follower = InstagramUser(
            username="same_username",  # Same username
            display_name="Different Display Name",
            user_id="22222",  # Different ID
            profile_url="https://instagram.com/different",
            is_verified=True,
            is_private=True,
            follower_count=555,
            following_count=444
        )
        
        result2 = processor.process_analysis([following_user2], [non_matching_follower], "test_user")
        non_reciprocal2 = result2.non_reciprocal_followers
        
        # The following user should be in non-reciprocal list because ID doesn't match
        # even though username is the same
        assert following_user2 in non_reciprocal2, f"User {following_user2.username} should be non-reciprocal due to ID mismatch (ID: {following_user2.user_id} vs {non_matching_follower.user_id})"
        
        # Test Case 3: When user_id is None, fallback to username matching should work
        no_id_following = InstagramUser(
            username="no_id_user",
            display_name="No ID User",
            user_id=None,  # No ID
            profile_url="https://instagram.com/no_id",
            is_verified=False,
            is_private=False,
            follower_count=100,
            following_count=200
        )
        
        # Create matching follower with same username but also no ID
        no_id_follower = InstagramUser(
            username="no_id_user",  # Same username
            display_name="No ID Follower",
            user_id=None,  # Also no ID
            profile_url="https://instagram.com/no_id_follower",
            is_verified=True,
            is_private=True,
            follower_count=50,
            following_count=75
        )
        
        result3 = processor.process_analysis([no_id_following], [no_id_follower], "test_user")
        non_reciprocal3 = result3.non_reciprocal_followers
        
        # The no_id_user should NOT be in non-reciprocal list because username matches
        # This tests the fallback to username matching when IDs are not available
        assert no_id_following not in non_reciprocal3, f"User {no_id_following.username} should be reciprocal due to username match when no IDs available"
        
        # Test Case 4: When following user has ID but follower doesn't, should NOT match
        # This is the new strict ID-based matching behavior
        id_following = InstagramUser(
            username="mixed_id_user",
            display_name="ID User",
            user_id="33333",  # Has ID
            profile_url="https://instagram.com/id_user",
            is_verified=False,
            is_private=False,
            follower_count=100,
            following_count=200
        )
        
        # Create follower with same username but no ID
        no_id_follower2 = InstagramUser(
            username="mixed_id_user",  # Same username
            display_name="No ID Follower",
            user_id=None,  # No ID
            profile_url="https://instagram.com/no_id_follower",
            is_verified=True,
            is_private=True,
            follower_count=50,
            following_count=75
        )
        
        result4 = processor.process_analysis([id_following], [no_id_follower2], "test_user")
        non_reciprocal4 = result4.non_reciprocal_followers
        
        # The id_following SHOULD be in non-reciprocal list because it has ID but follower doesn't
        # This tests strict ID-based matching - no fallback to username when following user has ID
        assert id_following in non_reciprocal4, f"User {id_following.username} should be non-reciprocal due to strict ID-based matching (following user has ID but follower doesn't)"
        
        # Test Case 5: When follower has ID but following user doesn't, should use username matching
        no_id_following2 = InstagramUser(
            username="reverse_mixed_user",
            display_name="No ID Following",
            user_id=None,  # No ID
            profile_url="https://instagram.com/no_id_following",
            is_verified=False,
            is_private=False,
            follower_count=100,
            following_count=200
        )
        
        # Create follower with same username but has ID
        id_follower = InstagramUser(
            username="reverse_mixed_user",  # Same username
            display_name="ID Follower",
            user_id="44444",  # Has ID
            profile_url="https://instagram.com/id_follower",
            is_verified=True,
            is_private=True,
            follower_count=50,
            following_count=75
        )
        
        result5 = processor.process_analysis([no_id_following2], [id_follower], "test_user")
        non_reciprocal5 = result5.non_reciprocal_followers
        
        # The no_id_following2 should NOT be in non-reciprocal list because username matches
        # This tests username matching when following user has no ID (regardless of follower having ID)
        assert no_id_following2 not in non_reciprocal5, f"User {no_id_following2.username} should be reciprocal due to username match when following user has no ID"

    @given(st.integers(min_value=1, max_value=5))
    def test_username_change_handling_property(self, num_users: int):
        """
        **Feature: instagram-follower-analyzer, Property 11: Username Change Handling**
        
        For any user with the same ID but different username across lists, they should be 
        correctly identified as the same user.
        
        **Validates: Requirements 4.5**
        """
        processor = DataProcessor()
        
        # Test Case 1: User changes username but keeps same ID - should still be matched
        original_username = "original_user"
        changed_username = "changed_username"
        user_id = "12345"  # Numeric string
        
        # User in following list with original username
        following_user = InstagramUser(
            username=original_username,
            display_name="Original Display Name",
            user_id=user_id,
            profile_url=f"https://instagram.com/{original_username}",
            is_verified=False,
            is_private=False,
            follower_count=100,
            following_count=200
        )
        
        # Same user in followers list but with changed username
        follower_user = InstagramUser(
            username=changed_username,  # Different username
            display_name="Updated Display Name",  # Even display name can change
            user_id=user_id,  # Same ID - this is what should match
            profile_url=f"https://instagram.com/{changed_username}",
            is_verified=True,  # Other properties can change too
            is_private=True,
            follower_count=150,  # Counts can change
            following_count=250
        )
        
        result = processor.process_analysis([following_user], [follower_user], "test_user")
        non_reciprocal = result.non_reciprocal_followers
        
        # Property: User should NOT be in non-reciprocal list because ID matches
        # even though username is different
        assert following_user not in non_reciprocal, (
            f"User with ID {user_id} should be matched despite username change "
            f"from '{original_username}' to '{changed_username}'"
        )
        
        # Property: Statistics should reflect the match
        stats = result.statistics
        assert stats['reciprocal_count'] == 1, "Should have 1 reciprocal follower due to ID match"
        assert stats['non_reciprocal_count'] == 0, "Should have 0 non-reciprocal followers due to ID match"
        
        # Test Case 2: Multiple users with username changes - all should be matched by ID
        following_users = []
        follower_users = []
        
        for i in range(num_users):
            user_id = str(1000 + i)  # Numeric string IDs
            original_username = f"user_{i}"
            changed_username = f"newname_{i}"
            
            # Following user with original username
            following_user = InstagramUser(
                username=original_username,
                display_name=f"User {i}",
                user_id=user_id,
                profile_url=f"https://instagram.com/{original_username}",
                is_verified=False,
                is_private=False,
                follower_count=100 + i,
                following_count=200 + i
            )
            following_users.append(following_user)
            
            # Follower user with changed username but same ID
            follower_user = InstagramUser(
                username=changed_username,  # Different username
                display_name=f"Updated User {i}",
                user_id=user_id,  # Same ID
                profile_url=f"https://instagram.com/{changed_username}",
                is_verified=True,
                is_private=True,
                follower_count=150 + i,
                following_count=250 + i
            )
            follower_users.append(follower_user)
        
        result_multi = processor.process_analysis(following_users, follower_users, "test_user")
        non_reciprocal_multi = result_multi.non_reciprocal_followers
        
        # Property: No users should be non-reciprocal because all have matching IDs
        assert len(non_reciprocal_multi) == 0, (
            f"Expected 0 non-reciprocal followers but got {len(non_reciprocal_multi)}. "
            f"All users should be matched by ID despite username changes."
        )
        
        # Property: All users should be reciprocal
        stats_multi = result_multi.statistics
        assert stats_multi['reciprocal_count'] == num_users, (
            f"Expected {num_users} reciprocal followers but got {stats_multi['reciprocal_count']}"
        )
        assert stats_multi['non_reciprocal_count'] == 0, (
            f"Expected 0 non-reciprocal followers but got {stats_multi['non_reciprocal_count']}"
        )
        
        # Test Case 3: Mixed scenario - some users change usernames, others don't
        mixed_following = []
        mixed_followers = []
        
        # User 1: Username changed, should match by ID
        mixed_following.append(InstagramUser(
            username="old_name_1",
            display_name="User 1",
            user_id="2001",  # Numeric string
            profile_url="https://instagram.com/old_name_1",
            is_verified=False,
            is_private=False
        ))
        mixed_followers.append(InstagramUser(
            username="new_name_1",  # Changed username
            display_name="User 1 Updated",
            user_id="2001",  # Same ID
            profile_url="https://instagram.com/new_name_1",
            is_verified=False,
            is_private=False
        ))
        
        # User 2: Username unchanged, should match by ID
        mixed_following.append(InstagramUser(
            username="unchanged_user",
            display_name="Unchanged User",
            user_id="2002",  # Numeric string
            profile_url="https://instagram.com/unchanged_user",
            is_verified=True,
            is_private=True
        ))
        mixed_followers.append(InstagramUser(
            username="unchanged_user",  # Same username
            display_name="Unchanged User",
            user_id="2002",  # Same ID
            profile_url="https://instagram.com/unchanged_user",
            is_verified=True,
            is_private=True
        ))
        
        # User 3: Not in followers list at all - should be non-reciprocal
        mixed_following.append(InstagramUser(
            username="not_following_back",
            display_name="Not Following Back",
            user_id="2003",  # Numeric string
            profile_url="https://instagram.com/not_following_back",
            is_verified=False,
            is_private=False
        ))
        # Note: User 3 is NOT added to mixed_followers
        
        result_mixed = processor.process_analysis(mixed_following, mixed_followers, "test_user")
        non_reciprocal_mixed = result_mixed.non_reciprocal_followers
        
        # Property: Only user 3 should be non-reciprocal
        assert len(non_reciprocal_mixed) == 1, (
            f"Expected 1 non-reciprocal follower but got {len(non_reciprocal_mixed)}"
        )
        assert non_reciprocal_mixed[0].username == "not_following_back", (
            f"Expected 'not_following_back' to be non-reciprocal, but got {non_reciprocal_mixed[0].username}"
        )
        
        # Property: Users 1 and 2 should be reciprocal despite user 1's username change
        stats_mixed = result_mixed.statistics
        assert stats_mixed['reciprocal_count'] == 2, (
            f"Expected 2 reciprocal followers but got {stats_mixed['reciprocal_count']}"
        )
        assert stats_mixed['non_reciprocal_count'] == 1, (
            f"Expected 1 non-reciprocal follower but got {stats_mixed['non_reciprocal_count']}"
        )
        
        # Test Case 4: Edge case - username changes to match another user's old username
        # This tests that ID matching prevents confusion from username reuse
        edge_following = []
        edge_followers = []
        
        # User A: Originally "user_a", changes to "user_b" 
        edge_following.append(InstagramUser(
            username="user_a",
            display_name="User A",
            user_id="3001",  # Numeric string
            profile_url="https://instagram.com/user_a"
        ))
        edge_followers.append(InstagramUser(
            username="user_b",  # Changed to user_b
            display_name="User A",
            user_id="3001",  # Same ID as user A
            profile_url="https://instagram.com/user_b"
        ))
        
        # User B: Originally "user_b", changes to "user_a"
        edge_following.append(InstagramUser(
            username="user_b",
            display_name="User B", 
            user_id="3002",  # Numeric string
            profile_url="https://instagram.com/user_b"
        ))
        edge_followers.append(InstagramUser(
            username="user_a",  # Changed to user_a
            display_name="User B",
            user_id="3002",  # Same ID as user B
            profile_url="https://instagram.com/user_a"
        ))
        
        result_edge = processor.process_analysis(edge_following, edge_followers, "test_user")
        non_reciprocal_edge = result_edge.non_reciprocal_followers
        
        # Property: Both users should be reciprocal because IDs match
        # This tests that the system doesn't get confused by username swapping
        assert len(non_reciprocal_edge) == 0, (
            f"Expected 0 non-reciprocal followers in username swap scenario, but got {len(non_reciprocal_edge)}. "
            f"ID-based matching should handle username swaps correctly."
        )
        
        stats_edge = result_edge.statistics
        assert stats_edge['reciprocal_count'] == 2, (
            f"Expected 2 reciprocal followers in username swap scenario but got {stats_edge['reciprocal_count']}"
        )

    def _make_users_unique(self, users: List[InstagramUser]) -> List[InstagramUser]:
        """
        Ensure users in the list have unique identifiers to avoid conflicts.
        
        Args:
            users: List of InstagramUser objects
            
        Returns:
            List of unique InstagramUser objects
        """
        seen_ids = set()
        seen_usernames = set()
        unique_users = []
        
        for i, user in enumerate(users):
            # Create a unique username if needed
            unique_username = user.username
            counter = 0
            while unique_username in seen_usernames:
                counter += 1
                unique_username = f"{user.username}{counter}"
            
            # Create a unique user_id if needed
            unique_user_id = user.user_id
            if user.user_id is not None:
                counter = 0
                while unique_user_id in seen_ids:
                    counter += 1
                    # Generate a new numeric user_id
                    base_id = int(user.user_id) if user.user_id.isdigit() else 1000000
                    unique_user_id = str(base_id + counter)
            
            # Create new user with unique identifiers
            unique_user = InstagramUser(
                username=unique_username,
                display_name=user.display_name,
                user_id=unique_user_id,
                profile_url=user.profile_url,
                is_verified=user.is_verified,
                is_private=user.is_private,
                follower_count=user.follower_count,
                following_count=user.following_count
            )
            
            unique_users.append(unique_user)
            seen_usernames.add(unique_username)
            if unique_user_id:
                seen_ids.add(unique_user_id)
        
        return unique_users


class TestDataProcessorValidation:
    """Unit tests for DataProcessor validation and edge cases."""
    
    def test_empty_lists(self):
        """Test processing with empty lists."""
        processor = DataProcessor()
        result = processor.process_analysis([], [], "test_user")
        
        assert result.non_reciprocal_followers == []
        assert result.statistics['following_count'] == 0
        assert result.statistics['followers_count'] == 0
        assert result.statistics['non_reciprocal_count'] == 0
        assert result.statistics['reciprocal_count'] == 0
    
    def test_invalid_input_types(self):
        """Test that invalid input types raise ValidationError."""
        processor = DataProcessor()
        
        with pytest.raises(ValidationError, match="Expected list of users for following list"):
            processor.process_analysis("not_a_list", [], "test_user")
        
        with pytest.raises(ValidationError, match="Expected list of users for followers list"):
            processor.process_analysis([], "not_a_list", "test_user")
    
    def test_invalid_user_objects(self):
        """Test that invalid user objects are filtered out gracefully."""
        processor = DataProcessor()
        
        # Test with mixed valid and invalid objects
        valid_user = InstagramUser(username="valid_user", display_name="Valid User")
        invalid_objects = ["not_a_user", 123, None, {"username": "dict_user"}]
        
        # Should filter out invalid objects and continue with valid ones
        result = processor.process_analysis([valid_user] + invalid_objects, [], "test_user")
        
        # Should only have the valid user
        assert len(result.following_list) == 1
        assert result.following_list[0].username == "valid_user"
        assert result.statistics['following_count'] == 1
    
    def test_users_without_username(self):
        """Test that users without username raise ValidationError during creation."""
        # This should fail during InstagramUser creation, not during validation
        with pytest.raises(ValueError, match="Username is required"):
            InstagramUser(username="", display_name="Test User")
    
    def test_validate_collected_data_with_malformed_users(self):
        """Test validate_collected_data method with various malformed user data."""
        processor = DataProcessor()
        
        # Create users with various issues
        valid_user = InstagramUser(username="valid_user", display_name="Valid User")
        
        # Test with mixed valid and invalid data
        mixed_data = [
            valid_user,
            "not_a_user",  # Invalid type
            123,  # Invalid type
            None,  # Invalid type
        ]
        
        # Should return only valid users
        result = processor.validate_collected_data(mixed_data, "test data")
        assert len(result) == 1
        assert result[0].username == "valid_user"
    
    def test_validate_collected_data_empty_list(self):
        """Test validate_collected_data with empty list."""
        processor = DataProcessor()
        
        result = processor.validate_collected_data([], "empty data")
        assert result == []
    
    def test_validate_collected_data_all_invalid(self):
        """Test validate_collected_data when all users are invalid."""
        processor = DataProcessor()
        
        invalid_data = ["not_a_user", 123, None, {"invalid": "data"}]
        
        with pytest.raises(ValidationError, match="No valid users found in test data after validation"):
            processor.validate_collected_data(invalid_data, "test data")
    
    def test_validate_user_data_comprehensive(self):
        """Test comprehensive user data validation."""
        processor = DataProcessor()
        
        # Test valid user
        valid_user = InstagramUser(
            username="valid_user",
            display_name="Valid User",
            user_id="12345",
            profile_url="https://www.instagram.com/valid_user/",
            is_verified=True,
            is_private=False,
            follower_count=100,
            following_count=200
        )
        
        # Should not raise any exception
        processor._validate_user_data(valid_user, "test user")
    
    def test_validate_user_data_invalid_username_format(self):
        """Test validation of invalid username formats."""
        processor = DataProcessor()
        
        # Test various invalid username formats
        invalid_usernames = [
            ".invalid",  # Starts with period
            "invalid.",  # Ends with period
            "inv..alid",  # Consecutive periods
            "inv@lid",  # Invalid character
            "inv lid",  # Space
            "a" * 31,  # Too long
            "",  # Empty (but this would fail at InstagramUser creation)
        ]
        
        for invalid_username in invalid_usernames:
            try:
                user = InstagramUser(username=invalid_username, display_name="Test User")
                with pytest.raises(ValidationError, match="has invalid username format"):
                    processor._validate_user_data(user, "test user")
            except ValueError:
                # Some invalid usernames will fail at InstagramUser creation
                pass
    
    def test_validate_user_data_invalid_user_id(self):
        """Test validation of invalid user_id formats."""
        processor = DataProcessor()
        
        # Create user with invalid user_id (bypassing InstagramUser validation)
        user = InstagramUser(username="test_user", display_name="Test User")
        
        # Test non-string user_id
        user.user_id = 12345  # Integer instead of string
        with pytest.raises(ValidationError, match="user_id must be a string"):
            processor._validate_user_data(user, "test user")
        
        # Test empty string user_id
        user.user_id = ""
        with pytest.raises(ValidationError, match="user_id cannot be empty string"):
            processor._validate_user_data(user, "test user")
        
        # Test non-numeric user_id
        user.user_id = "abc123"
        with pytest.raises(ValidationError, match="user_id must be numeric"):
            processor._validate_user_data(user, "test user")
    
    def test_validate_user_data_invalid_profile_url(self):
        """Test validation of invalid profile URL formats."""
        processor = DataProcessor()
        
        user = InstagramUser(username="test_user", display_name="Test User")
        
        invalid_urls = [
            "not_a_url",
            "http://facebook.com/user",
            "https://instagram.com/",  # Missing username
            "ftp://instagram.com/user",  # Wrong protocol
            "https://instagram.com/user with spaces",  # Invalid characters
        ]
        
        for invalid_url in invalid_urls:
            user.profile_url = invalid_url
            with pytest.raises(ValidationError, match="has invalid profile_url format"):
                processor._validate_user_data(user, "test user")
    
    def test_validate_user_data_invalid_counts(self):
        """Test validation of invalid follower/following counts."""
        processor = DataProcessor()
        
        user = InstagramUser(username="test_user", display_name="Test User")
        
        # Test negative follower count
        user.follower_count = -1
        with pytest.raises(ValidationError, match="follower_count must be non-negative integer"):
            processor._validate_user_data(user, "test user")
        
        # Test non-integer follower count
        user.follower_count = "100"
        with pytest.raises(ValidationError, match="follower_count must be non-negative integer"):
            processor._validate_user_data(user, "test user")
        
        # Reset and test following count
        user.follower_count = None
        user.following_count = -1
        with pytest.raises(ValidationError, match="following_count must be non-negative integer"):
            processor._validate_user_data(user, "test user")
    
    def test_validate_user_data_invalid_boolean_fields(self):
        """Test validation of invalid boolean fields."""
        processor = DataProcessor()
        
        user = InstagramUser(username="test_user", display_name="Test User")
        
        # Test invalid is_verified
        user.is_verified = "true"  # String instead of boolean
        with pytest.raises(ValidationError, match="is_verified must be boolean"):
            processor._validate_user_data(user, "test user")
        
        # Reset and test is_private
        user.is_verified = False
        user.is_private = 1  # Integer instead of boolean
        with pytest.raises(ValidationError, match="is_private must be boolean"):
            processor._validate_user_data(user, "test user")
    
    def test_is_valid_username(self):
        """Test username validation helper method."""
        processor = DataProcessor()
        
        # Valid usernames
        valid_usernames = [
            "user",
            "user123",
            "user.name",
            "user_name",
            "user.123_name",
            "a",  # Single character
            "a" * 30,  # Maximum length
        ]
        
        for username in valid_usernames:
            assert processor._is_valid_username(username), f"Username '{username}' should be valid"
        
        # Invalid usernames
        invalid_usernames = [
            "",  # Empty
            None,  # None
            123,  # Not string
            ".user",  # Starts with period
            "user.",  # Ends with period
            "us..er",  # Consecutive periods
            "user@name",  # Invalid character
            "user name",  # Space
            "user-name",  # Hyphen
            "a" * 31,  # Too long
            "   ",  # Only whitespace
        ]
        
        for username in invalid_usernames:
            assert not processor._is_valid_username(username), f"Username '{username}' should be invalid"
    
    def test_is_valid_profile_url(self):
        """Test profile URL validation helper method."""
        processor = DataProcessor()
        
        # Valid URLs
        valid_urls = [
            "https://www.instagram.com/username/",
            "https://instagram.com/username/",
            "http://www.instagram.com/username/",
            "http://instagram.com/username/",
            "https://www.instagram.com/user.name/",
            "https://www.instagram.com/user_name/",
            "https://www.instagram.com/user123/",
            "https://www.instagram.com/username",  # Without trailing slash
        ]
        
        for url in valid_urls:
            assert processor._is_valid_profile_url(url), f"URL '{url}' should be valid"
        
        # Invalid URLs
        invalid_urls = [
            "",  # Empty
            None,  # None
            123,  # Not string
            "not_a_url",
            "https://facebook.com/user/",
            "https://instagram.com/",  # Missing username
            "ftp://instagram.com/user/",  # Wrong protocol
            "https://instagram.com/user with spaces/",  # Invalid characters
            "   ",  # Only whitespace
        ]
        
        for url in invalid_urls:
            assert not processor._is_valid_profile_url(url), f"URL '{url}' should be invalid"
    
    @given(
        following_data=st.lists(
            st.one_of(
                user_strategy,  # Valid users
                st.text(),      # Invalid string data
                st.integers(),  # Invalid integer data
                st.none(),      # None values
                st.dictionaries(st.text(), st.text()),  # Invalid dict data
                st.lists(st.text())  # Invalid list data
            ),
            min_size=0,
            max_size=20
        ),
        followers_data=st.lists(
            st.one_of(
                user_strategy,  # Valid users
                st.text(),      # Invalid string data
                st.integers(),  # Invalid integer data
                st.none(),      # None values
                st.dictionaries(st.text(), st.text()),  # Invalid dict data
                st.lists(st.text())  # Invalid list data
            ),
            min_size=0,
            max_size=20
        )
    )
    def test_response_validation_property(self, following_data: List, followers_data: List):
        """
        **Feature: instagram-follower-analyzer, Property 15: Response Validation**
        
        For any data received from Instagram, validation should occur before processing 
        to ensure data integrity.
        
        **Validates: Requirements 6.4**
        """
        processor = DataProcessor()
        
        # Property: The system should validate all input data before processing
        # and only process valid InstagramUser objects
        try:
            result = processor.process_analysis(following_data, followers_data, "test_user")
            
            # Property: All users in the result should be valid InstagramUser objects
            for user in result.following_list:
                assert isinstance(user, InstagramUser), f"Following list contains non-InstagramUser: {type(user)}"
                # Verify the user passes validation
                processor._validate_user_data(user, "following user")
            
            for user in result.followers_list:
                assert isinstance(user, InstagramUser), f"Followers list contains non-InstagramUser: {type(user)}"
                # Verify the user passes validation
                processor._validate_user_data(user, "follower user")
            
            for user in result.non_reciprocal_followers:
                assert isinstance(user, InstagramUser), f"Non-reciprocal list contains non-InstagramUser: {type(user)}"
                # Verify the user passes validation
                processor._validate_user_data(user, "non-reciprocal user")
            
            # Property: Statistics should be consistent with validated data counts
            assert result.statistics['following_count'] == len(result.following_list)
            assert result.statistics['followers_count'] == len(result.followers_list)
            assert result.statistics['non_reciprocal_count'] == len(result.non_reciprocal_followers)
            
            # Property: Only valid users should be counted in statistics
            valid_following_count = sum(1 for item in following_data if isinstance(item, InstagramUser))
            valid_followers_count = sum(1 for item in followers_data if isinstance(item, InstagramUser))
            
            # The result counts should be <= the valid input counts (some valid users might still fail validation)
            assert result.statistics['following_count'] <= valid_following_count
            assert result.statistics['followers_count'] <= valid_followers_count
            
            # Property: All users in result should have valid usernames and display names
            for user in result.following_list + result.followers_list:
                assert user.username and isinstance(user.username, str), f"Invalid username: {user.username}"
                assert user.display_name and isinstance(user.display_name, str), f"Invalid display_name: {user.display_name}"
                
                # Verify username format is valid
                assert processor._is_valid_username(user.username), f"Invalid username format: {user.username}"
                
                # If user_id is present, it should be a numeric string
                if user.user_id is not None:
                    assert isinstance(user.user_id, str), f"user_id should be string: {type(user.user_id)}"
                    assert user.user_id.isdigit(), f"user_id should be numeric: {user.user_id}"
                
                # If profile_url is present, it should be valid
                if user.profile_url:
                    assert processor._is_valid_profile_url(user.profile_url), f"Invalid profile URL: {user.profile_url}"
                
                # Boolean fields should be boolean
                assert isinstance(user.is_verified, bool), f"is_verified should be boolean: {type(user.is_verified)}"
                assert isinstance(user.is_private, bool), f"is_private should be boolean: {type(user.is_private)}"
                
                # Count fields should be non-negative integers if present
                if user.follower_count is not None:
                    assert isinstance(user.follower_count, int) and user.follower_count >= 0, f"Invalid follower_count: {user.follower_count}"
                if user.following_count is not None:
                    assert isinstance(user.following_count, int) and user.following_count >= 0, f"Invalid following_count: {user.following_count}"
            
        except ValidationError as e:
            # Property: ValidationError should only be raised when ALL input data is invalid
            # or when input is not a list
            if not isinstance(following_data, list):
                assert "Expected list of users for following list" in str(e)
            elif not isinstance(followers_data, list):
                assert "Expected list of users for followers list" in str(e)
            else:
                # If both are lists, ValidationError should only occur if no valid users remain
                valid_following = [item for item in following_data if isinstance(item, InstagramUser)]
                valid_followers = [item for item in followers_data if isinstance(item, InstagramUser)]
                
                # If there are valid users but still got ValidationError, it means they failed detailed validation
                # This is acceptable as it means the validation is working properly
                if valid_following or valid_followers:
                    assert "No valid users found" in str(e) or "after validation" in str(e)

    def test_graceful_handling_of_mixed_data_quality(self):
        """Test that the system handles mixed data quality gracefully."""
        processor = DataProcessor()
        
        # Create a mix of valid and problematic users
        users = []
        
        # Valid users
        users.append(InstagramUser(username="good_user1", display_name="Good User 1", user_id="1001"))
        users.append(InstagramUser(username="good_user2", display_name="Good User 2", user_id="1002"))
        
        # Add some invalid objects that should be filtered out
        users.extend(["invalid", None, 123])
        
        # Process the mixed data
        result = processor.process_analysis(users, [], "test_user")
        
        # Should only contain the valid users
        assert len(result.following_list) == 2
        assert result.statistics['following_count'] == 2
        assert all(user.username.startswith("good_user") for user in result.following_list)