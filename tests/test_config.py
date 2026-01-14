"""Tests for configuration management."""

import pytest
import tempfile
import yaml
from pathlib import Path
from hypothesis import given, strategies as st

from instagram_follower_analyzer.config.settings import (
    Configuration,
    BrowserConfig,
    ScrapingConfig,
    OutputConfig,
    FilteringConfig,
    LoggingConfig,
    load_configuration
)
from instagram_follower_analyzer.models.user import InstagramUser


class TestConfiguration:
    """Test configuration loading and management."""
    
    def test_default_configuration(self):
        """Test that default configuration is created correctly."""
        config = Configuration()
        
        assert config.browser.headless is True
        assert config.browser.timeout == 30
        assert config.scraping.delay_between_requests == 2.0
        assert config.scraping.max_retries == 3
        assert config.output.format == "console"
        assert config.output.include_statistics is True
        assert config.logging.level == "INFO"
    
    def test_configuration_from_dict(self):
        """Test loading configuration from dictionary."""
        config_data = {
            'instagram_analyzer': {
                'browser': {
                    'headless': False,
                    'timeout': 60
                },
                'scraping': {
                    'delay_between_requests': 3.0,
                    'max_retries': 5
                },
                'output': {
                    'format': 'json',
                    'directory': './custom_reports'
                }
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name
        
        try:
            config = Configuration.from_file(temp_path)
            
            assert config.browser.headless is False
            assert config.browser.timeout == 60
            assert config.scraping.delay_between_requests == 3.0
            assert config.scraping.max_retries == 5
            assert config.output.format == 'json'
            assert config.output.directory == './custom_reports'
        finally:
            Path(temp_path).unlink()
    
    def test_configuration_to_dict(self):
        """Test converting configuration to dictionary."""
        config = Configuration()
        config.browser.headless = False
        config.output.format = 'csv'
        
        config_dict = config.to_dict()
        
        assert config_dict['instagram_analyzer']['browser']['headless'] is False
        assert config_dict['instagram_analyzer']['output']['format'] == 'csv'
    
    def test_load_configuration_with_nonexistent_file(self):
        """Test loading configuration when file doesn't exist."""
        config = load_configuration('nonexistent_file.yaml')
        
        # Should return default configuration
        assert isinstance(config, Configuration)
        assert config.browser.headless is True
        assert config.output.format == "console"


class TestConfigurationProperties:
    """Property-based tests for configuration management."""
    
    @given(
        headless=st.booleans(),
        timeout=st.integers(min_value=1, max_value=300),
        delay=st.floats(min_value=0.1, max_value=10.0),
        max_retries=st.integers(min_value=1, max_value=10),
        output_format=st.sampled_from(['console', 'json', 'csv', 'all']),
        log_level=st.sampled_from(['DEBUG', 'INFO', 'WARNING', 'ERROR'])
    )
    def test_configuration_respect_property(self, headless, timeout, delay, max_retries, output_format, log_level):
        """
        Property 19: Configuration Respect
        For any configuration parameter provided, the system should operate according to the specified values.
        **Validates: Requirements 8.1, 8.2**
        **Feature: instagram-follower-analyzer, Property 19: Configuration Respect**
        """
        # Create configuration data with specific values
        config_data = {
            'instagram_analyzer': {
                'browser': {
                    'headless': headless,
                    'timeout': timeout
                },
                'scraping': {
                    'delay_between_requests': delay,
                    'max_retries': max_retries
                },
                'output': {
                    'format': output_format
                },
                'logging': {
                    'level': log_level
                }
            }
        }
        
        # Create temporary config file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name
        
        try:
            # Load configuration from file
            config = Configuration.from_file(temp_path)
            
            # Verify that all specified values are respected
            assert config.browser.headless == headless, f"Expected headless={headless}, got {config.browser.headless}"
            assert config.browser.timeout == timeout, f"Expected timeout={timeout}, got {config.browser.timeout}"
            assert config.scraping.delay_between_requests == delay, f"Expected delay={delay}, got {config.scraping.delay_between_requests}"
            assert config.scraping.max_retries == max_retries, f"Expected max_retries={max_retries}, got {config.scraping.max_retries}"
            assert config.output.format == output_format, f"Expected format={output_format}, got {config.output.format}"
            assert config.logging.level == log_level, f"Expected level={log_level}, got {config.logging.level}"
            
        finally:
            Path(temp_path).unlink()
    
    @given(
        config_sections=st.lists(
            st.sampled_from(['browser', 'scraping', 'output', 'filtering', 'logging']),
            min_size=0,
            max_size=3,
            unique=True
        )
    )
    def test_default_configuration_property(self, config_sections):
        """
        Property 22: Default Configuration
        For any optional parameter not specified by the user, the system should use appropriate default values.
        **Validates: Requirements 8.5**
        **Feature: instagram-follower-analyzer, Property 22: Default Configuration**
        """
        # Create partial configuration data (some sections missing)
        config_data = {'instagram_analyzer': {}}
        
        # Only include some sections, leaving others to use defaults
        for section in config_sections:
            if section == 'browser':
                config_data['instagram_analyzer']['browser'] = {'headless': False}  # Only set one value
            elif section == 'scraping':
                config_data['instagram_analyzer']['scraping'] = {'delay_between_requests': 5.0}  # Only set one value
            elif section == 'output':
                config_data['instagram_analyzer']['output'] = {'format': 'json'}  # Only set one value
            elif section == 'filtering':
                config_data['instagram_analyzer']['filtering'] = {'exclude_verified': True}  # Only set one value
            elif section == 'logging':
                config_data['instagram_analyzer']['logging'] = {'level': 'DEBUG'}  # Only set one value
        
        # Create temporary config file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name
        
        try:
            # Load configuration from partial file
            config = Configuration.from_file(temp_path)
            
            # Verify that default values are used for unspecified parameters
            # Browser defaults
            if 'browser' not in config_sections:
                assert config.browser.headless is True  # Default value
                assert config.browser.timeout == 30  # Default value
                assert config.browser.user_agent is None  # Default value
            else:
                # Even when section is present, unspecified values should use defaults
                assert config.browser.timeout == 30  # Default value (not specified in partial config)
                assert config.browser.user_agent is None  # Default value (not specified in partial config)
            
            # Scraping defaults
            if 'scraping' not in config_sections:
                assert config.scraping.delay_between_requests == 2.0  # Default value
                assert config.scraping.max_retries == 3  # Default value
                assert config.scraping.pagination_delay == 1.0  # Default value
            else:
                # Even when section is present, unspecified values should use defaults
                assert config.scraping.max_retries == 3  # Default value (not specified in partial config)
                assert config.scraping.pagination_delay == 1.0  # Default value (not specified in partial config)
            
            # Output defaults
            if 'output' not in config_sections:
                assert config.output.format == "console"  # Default value
                assert config.output.directory == "./reports"  # Default value
                assert config.output.include_statistics is True  # Default value
            else:
                # Even when section is present, unspecified values should use defaults
                assert config.output.directory == "./reports"  # Default value (not specified in partial config)
                assert config.output.include_statistics is True  # Default value (not specified in partial config)
            
            # Filtering defaults
            if 'filtering' not in config_sections:
                assert config.filtering.exclude_verified is False  # Default value
                assert config.filtering.exclude_private is False  # Default value
                assert config.filtering.exclude_users == []  # Default value
            else:
                # Even when section is present, unspecified values should use defaults
                assert config.filtering.exclude_private is False  # Default value (not specified in partial config)
                assert config.filtering.exclude_users == []  # Default value (not specified in partial config)
            
            # Logging defaults
            if 'logging' not in config_sections:
                assert config.logging.level == "INFO"  # Default value
                assert config.logging.file == "instagram_analyzer.log"  # Default value
            else:
                # Even when section is present, unspecified values should use defaults
                assert config.logging.file == "instagram_analyzer.log"  # Default value (not specified in partial config)
            
        finally:
            Path(temp_path).unlink()


class TestFilteringProperties:
    """Property-based tests for filtering functionality."""
    
    @given(
        users=st.lists(
            st.builds(
                InstagramUser,
                username=st.text(min_size=1, max_size=20, alphabet=st.characters(min_codepoint=97, max_codepoint=122)),  # lowercase letters
                display_name=st.text(min_size=1, max_size=50),
                user_id=st.one_of(st.none(), st.integers(min_value=1, max_value=999999).map(str)),
                is_verified=st.booleans(),
                is_private=st.booleans(),
                follower_count=st.one_of(st.none(), st.integers(min_value=0, max_value=10000))
            ),
            min_size=1,
            max_size=20
        ),
        exclude_usernames=st.lists(
            st.text(min_size=1, max_size=20, alphabet=st.characters(min_codepoint=97, max_codepoint=122)),
            min_size=1,
            max_size=5
        )
    )
    def test_account_exclusion_property(self, users, exclude_usernames):
        """
        Property 20: Account Exclusion
        For any user specified in the exclusion list, they should not appear in the final analysis results.
        **Validates: Requirements 8.3**
        **Feature: instagram-follower-analyzer, Property 20: Account Exclusion**
        """
        from instagram_follower_analyzer.config.settings import FilteringConfig
        from instagram_follower_analyzer.processing.data_processor import DataProcessor
        
        # Create filtering configuration with exclusion list
        filtering_config = FilteringConfig(exclude_users=exclude_usernames)
        
        # Create DataProcessor with filtering configuration
        processor = DataProcessor(filtering_config=filtering_config)
        
        # Apply filters to the user list
        filtered_users = processor.apply_filters(users)
        
        # Property: No excluded users should appear in the filtered results
        filtered_usernames = {user.username.lower() for user in filtered_users}
        excluded_usernames_lower = {username.lower() for username in exclude_usernames}
        
        # Verify that no excluded usernames appear in the filtered results
        intersection = filtered_usernames.intersection(excluded_usernames_lower)
        assert len(intersection) == 0, f"Excluded users found in results: {intersection}"
        
        # Property: All non-excluded users should still be present (unless filtered by other criteria)
        original_usernames = {user.username.lower() for user in users}
        expected_usernames = original_usernames - excluded_usernames_lower
        
        # All expected users should be in the filtered results
        for expected_username in expected_usernames:
            assert expected_username in filtered_usernames, f"Non-excluded user {expected_username} was incorrectly filtered out"
    
    @given(
        users=st.lists(
            st.builds(
                InstagramUser,
                username=st.text(min_size=1, max_size=20, alphabet=st.characters(min_codepoint=97, max_codepoint=122)),  # lowercase letters
                display_name=st.text(min_size=1, max_size=50),
                user_id=st.one_of(st.none(), st.integers(min_value=1, max_value=999999).map(str)),
                is_verified=st.booleans(),
                is_private=st.booleans(),
                follower_count=st.integers(min_value=0, max_value=10000)  # Always provide follower count for this test
            ),
            min_size=1,
            max_size=20
        ),
        min_followers=st.integers(min_value=0, max_value=5000),
        max_followers=st.integers(min_value=5001, max_value=10000)
    )
    def test_custom_filtering_property(self, users, min_followers, max_followers):
        """
        Property 21: Custom Filtering
        For any custom filter applied, the results should only include users that pass all filter criteria.
        **Validates: Requirements 8.4**
        **Feature: instagram-follower-analyzer, Property 21: Custom Filtering**
        """
        from instagram_follower_analyzer.config.settings import FilteringConfig
        from instagram_follower_analyzer.processing.data_processor import DataProcessor
        
        # Create filtering configuration with follower count range
        filtering_config = FilteringConfig(
            min_follower_count=min_followers,
            max_follower_count=max_followers
        )
        
        # Create DataProcessor with filtering configuration
        processor = DataProcessor(filtering_config=filtering_config)
        
        # Apply filters to the user list
        filtered_users = processor.apply_filters(users)
        
        # Property: All filtered users should have follower counts within the specified range
        for user in filtered_users:
            assert user.follower_count >= min_followers, f"User {user.username} has follower count {user.follower_count} below minimum {min_followers}"
            assert user.follower_count <= max_followers, f"User {user.username} has follower count {user.follower_count} above maximum {max_followers}"
        
        # Property: All users within the range should be included (unless excluded by other criteria)
        expected_users = [user for user in users if min_followers <= user.follower_count <= max_followers]
        filtered_usernames = {user.username.lower() for user in filtered_users}
        
        for expected_user in expected_users:
            assert expected_user.username.lower() in filtered_usernames, f"User {expected_user.username} with follower count {expected_user.follower_count} was incorrectly filtered out"