"""
Tests for custom exceptions.

This module contains tests for the custom exception hierarchy to validate
proper error handling and message formatting.
"""

import pytest
from instagram_follower_analyzer.models.exceptions import (
    InstagramAnalyzerError,
    AuthenticationError,
    RateLimitError,
    DataExtractionError,
    ValidationError,
    AccountNotFoundError,
    PrivateAccountError
)


class TestCustomExceptions:
    """Tests for custom exception hierarchy."""
    
    def test_base_exception(self):
        """Test base InstagramAnalyzerError."""
        error = InstagramAnalyzerError("Test error")
        assert str(error) == "Test error"
        assert error.message == "Test error"
        assert error.details is None
        
        # Test with details
        error_with_details = InstagramAnalyzerError("Test error", "Additional details")
        assert str(error_with_details) == "Test error. Details: Additional details"
        assert error_with_details.details == "Additional details"
    
    def test_authentication_error(self):
        """Test AuthenticationError."""
        error = AuthenticationError()
        assert "authentication failed" in str(error).lower()
        
        custom_error = AuthenticationError("Custom auth error", "Invalid credentials")
        assert str(custom_error) == "Custom auth error. Details: Invalid credentials"
    
    def test_rate_limit_error(self):
        """Test RateLimitError with retry_after."""
        error = RateLimitError(retry_after=300)
        assert error.retry_after == 300
        assert "rate limit" in str(error).lower()
    
    def test_data_extraction_error(self):
        """Test DataExtractionError with page_url."""
        error = DataExtractionError(page_url="https://instagram.com/test")
        assert error.page_url == "https://instagram.com/test"
        assert "extract data" in str(error).lower()
    
    def test_validation_error(self):
        """Test ValidationError with field_name."""
        error = ValidationError(field_name="username")
        assert error.field_name == "username"
        assert "validation failed" in str(error).lower()
    
    def test_account_not_found_error(self):
        """Test AccountNotFoundError with username."""
        error = AccountNotFoundError("testuser")
        assert error.username == "testuser"
        assert "testuser" in str(error)
        assert "not found" in str(error).lower()
    
    def test_private_account_error(self):
        """Test PrivateAccountError with username."""
        error = PrivateAccountError("privateuser")
        assert error.username == "privateuser"
        assert "privateuser" in str(error)
        assert "private" in str(error).lower()
    
    def test_exception_inheritance(self):
        """Test that all custom exceptions inherit from base class."""
        assert issubclass(AuthenticationError, InstagramAnalyzerError)
        assert issubclass(RateLimitError, InstagramAnalyzerError)
        assert issubclass(DataExtractionError, InstagramAnalyzerError)
        assert issubclass(ValidationError, InstagramAnalyzerError)
        assert issubclass(AccountNotFoundError, InstagramAnalyzerError)
        assert issubclass(PrivateAccountError, InstagramAnalyzerError)
    
    def test_exception_raising(self):
        """Test that exceptions can be raised and caught properly."""
        with pytest.raises(InstagramAnalyzerError):
            raise AuthenticationError("Test auth error")
        
        with pytest.raises(AuthenticationError):
            raise AuthenticationError("Test auth error")
        
        # Test catching specific exception type
        try:
            raise AccountNotFoundError("testuser")
        except AccountNotFoundError as e:
            assert e.username == "testuser"
        except Exception:
            pytest.fail("Should have caught AccountNotFoundError specifically")