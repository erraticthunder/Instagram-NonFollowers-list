"""
Custom exception hierarchy for Instagram Follower Analyzer.

This module defines all custom exceptions used throughout the application
to provide clear error handling and meaningful error messages.
"""


class InstagramAnalyzerError(Exception):
    """
    Base exception for Instagram Analyzer.
    
    All custom exceptions in the Instagram Follower Analyzer should inherit
    from this base class to provide a common exception hierarchy.
    """
    
    def __init__(self, message: str, details: str = None):
        """
        Initialize the base exception.
        
        Args:
            message (str): The main error message
            details (str, optional): Additional error details
        """
        self.message = message
        self.details = details
        super().__init__(self.message)
    
    def __str__(self) -> str:
        """Return formatted error message with details if available."""
        if self.details:
            return f"{self.message}. Details: {self.details}"
        return self.message


class AuthenticationError(InstagramAnalyzerError):
    """
    Raised when authentication with Instagram fails.
    
    This exception is raised when login credentials are invalid,
    two-factor authentication fails, or session management issues occur.
    """
    
    def __init__(self, message: str = "Instagram authentication failed", details: str = None):
        super().__init__(message, details)


class RateLimitError(InstagramAnalyzerError):
    """
    Raised when Instagram rate limits are encountered.
    
    This exception is raised when Instagram's rate limiting mechanisms
    are triggered and requests need to be throttled or retried.
    """
    
    def __init__(self, message: str = "Instagram rate limit exceeded", details: str = None, retry_after: int = None):
        super().__init__(message, details)
        self.retry_after = retry_after


class DataExtractionError(InstagramAnalyzerError):
    """
    Raised when data extraction from Instagram fails.
    
    This exception is raised when web scraping fails due to page structure
    changes, network issues, or unexpected Instagram responses.
    """
    
    def __init__(self, message: str = "Failed to extract data from Instagram", details: str = None, page_url: str = None):
        super().__init__(message, details)
        self.page_url = page_url


class ValidationError(InstagramAnalyzerError):
    """
    Raised when data validation fails.
    
    This exception is raised when collected data doesn't meet expected
    format requirements or contains invalid values.
    """
    
    def __init__(self, message: str = "Data validation failed", details: str = None, field_name: str = None):
        super().__init__(message, details)
        self.field_name = field_name


class ConfigurationError(InstagramAnalyzerError):
    """
    Raised when configuration loading or validation fails.
    
    This exception is raised when configuration files are malformed,
    missing required values, or contain invalid settings.
    """
    
    def __init__(self, message: str = "Configuration error", details: str = None, config_file: str = None):
        super().__init__(message, details)
        self.config_file = config_file


class WebDriverError(InstagramAnalyzerError):
    """
    Raised when WebDriver operations fail.
    
    This exception is raised when Selenium WebDriver encounters issues
    such as browser crashes, element not found, or timeout errors.
    """
    
    def __init__(self, message: str = "WebDriver operation failed", details: str = None, driver_action: str = None):
        super().__init__(message, details)
        self.driver_action = driver_action


class NetworkError(InstagramAnalyzerError):
    """
    Raised when network connectivity issues occur.
    
    This exception is raised when network requests fail due to
    connectivity issues, DNS resolution problems, or server errors.
    """
    
    def __init__(self, message: str = "Network error occurred", details: str = None, status_code: int = None):
        super().__init__(message, details)
        self.status_code = status_code


class CaptchaError(InstagramAnalyzerError):
    """
    Raised when Instagram presents a captcha challenge.
    
    This exception is raised when Instagram's anti-bot measures
    require human intervention to solve a captcha.
    """
    
    def __init__(self, message: str = "Captcha challenge detected", details: str = None):
        super().__init__(message, details)


class AccountNotFoundError(InstagramAnalyzerError):
    """
    Raised when the target Instagram account is not found.
    
    This exception is raised when the specified username doesn't exist
    or the account is not accessible.
    """
    
    def __init__(self, username: str, message: str = None, details: str = None):
        if message is None:
            message = f"Instagram account '@{username}' not found"
        super().__init__(message, details)
        self.username = username


class PrivateAccountError(InstagramAnalyzerError):
    """
    Raised when trying to analyze a private account without permission.
    
    This exception is raised when the target account is private and
    the authenticated user doesn't have permission to view the data.
    """
    
    def __init__(self, username: str, message: str = None, details: str = None):
        if message is None:
            message = f"Instagram account '@{username}' is private and cannot be analyzed"
        super().__init__(message, details)
        self.username = username


class InsufficientPermissionsError(InstagramAnalyzerError):
    """
    Raised when the authenticated user lacks necessary permissions.
    
    This exception is raised when the current user doesn't have
    the required permissions to perform the requested operation.
    """
    
    def __init__(self, message: str = "Insufficient permissions for this operation", details: str = None):
        super().__init__(message, details)


class DataProcessingError(InstagramAnalyzerError):
    """
    Raised when data processing operations fail.
    
    This exception is raised when list comparison, data transformation,
    or other processing operations encounter errors.
    """
    
    def __init__(self, message: str = "Data processing failed", details: str = None, operation: str = None):
        super().__init__(message, details)
        self.operation = operation


class ReportGenerationError(InstagramAnalyzerError):
    """
    Raised when report generation fails.
    
    This exception is raised when creating output reports encounters
    errors such as file I/O issues or formatting problems.
    """
    
    def __init__(self, message: str = "Report generation failed", details: str = None, output_format: str = None):
        super().__init__(message, details)
        self.output_format = output_format