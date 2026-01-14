"""
Instagram Follower Analyzer data models.

This package contains all data models and exceptions used throughout
the Instagram Follower Analyzer application.
"""

from .user import InstagramUser
from .analysis import AnalysisResult
from .exceptions import (
    InstagramAnalyzerError,
    AuthenticationError,
    RateLimitError,
    DataExtractionError,
    ValidationError,
    ConfigurationError,
    WebDriverError,
    NetworkError,
    CaptchaError,
    AccountNotFoundError,
    PrivateAccountError,
    InsufficientPermissionsError,
    DataProcessingError,
    ReportGenerationError
)

__all__ = [
    'InstagramUser',
    'AnalysisResult',
    'InstagramAnalyzerError',
    'AuthenticationError',
    'RateLimitError',
    'DataExtractionError',
    'ValidationError',
    'ConfigurationError',
    'WebDriverError',
    'NetworkError',
    'CaptchaError',
    'AccountNotFoundError',
    'PrivateAccountError',
    'InsufficientPermissionsError',
    'DataProcessingError',
    'ReportGenerationError'
]