"""
Data collection orchestrator for Instagram Follower Analyzer.

This module provides the DataCollector class that orchestrates the complete
data collection workflow including authentication, scraping, processing,
and error handling with progress reporting.
"""

import logging
import time
from typing import List, Optional, Callable, Any
from contextlib import contextmanager

from .auth.authentication_manager import AuthenticationManager
from .scrapers.following_list_scraper import FollowingListScraper
from .scrapers.followers_list_scraper import FollowersListScraper
from .processing.data_processor import DataProcessor
from .reporting.report_generator import ReportGenerator
from .utils.webdriver_manager import WebDriverManager
from .models.user import InstagramUser
from .models.analysis import AnalysisResult
from .models.exceptions import (
    InstagramAnalyzerError,
    AuthenticationError,
    DataExtractionError,
    AccountNotFoundError,
    PrivateAccountError,
    RateLimitError,
    CaptchaError,
    NetworkError,
    ValidationError
)
from .config.settings import Configuration


logger = logging.getLogger(__name__)


class DataCollector:
    """
    Orchestrates the complete Instagram follower analysis workflow.
    
    This class coordinates authentication, data collection, processing,
    and reporting while providing comprehensive error handling and
    progress reporting for long-running operations.
    """
    
    def __init__(self, config: Configuration):
        """
        Initialize the DataCollector with configuration.
        
        Args:
            config: Configuration object containing all settings
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        self.driver_manager: Optional[WebDriverManager] = None
        self.auth_manager: Optional[AuthenticationManager] = None
        self.following_scraper: Optional[FollowingListScraper] = None
        self.followers_scraper: Optional[FollowersListScraper] = None
        self.data_processor: Optional[DataProcessor] = None
        self.report_generator: Optional[ReportGenerator] = None
        
        # Progress tracking
        self.progress_callback: Optional[Callable[[str, int], None]] = None
        self._current_step = 0
        self._total_steps = 6  # auth, following, followers, processing, reporting, cleanup
        
        # Data storage
        self._following_list: List[InstagramUser] = []
        self._followers_list: List[InstagramUser] = []
        self._analysis_result: Optional[AnalysisResult] = None
    
    def set_progress_callback(self, callback: Callable[[str, int], None]) -> None:
        """
        Set a callback function for progress reporting.
        
        Args:
            callback: Function that takes (message: str, progress_percent: int)
        """
        self.progress_callback = callback
    
    def _report_progress(self, message: str) -> None:
        """Report progress to callback if available."""
        self._current_step += 1
        progress_percent = int((self._current_step / self._total_steps) * 100)
        
        self.logger.info(f"Step {self._current_step}/{self._total_steps}: {message}")
        
        if self.progress_callback:
            try:
                self.progress_callback(message, progress_percent)
            except Exception as e:
                self.logger.warning(f"Progress callback failed: {e}")
    
    @contextmanager
    def _error_context(self, operation: str):
        """Context manager for consistent error handling and logging."""
        try:
            yield
        except AuthenticationError as e:
            error_msg = f"Authentication failed during {operation}: {e.message}"
            self.logger.error(error_msg)
            raise AuthenticationError(error_msg, details=e.details)
        except (AccountNotFoundError, PrivateAccountError) as e:
            error_msg = f"Account access issue during {operation}: {e.message}"
            self.logger.error(error_msg)
            raise
        except RateLimitError as e:
            error_msg = f"Rate limiting encountered during {operation}: {e.message}"
            self.logger.error(error_msg)
            raise
        except CaptchaError as e:
            error_msg = f"Captcha challenge during {operation}: {e.message}"
            self.logger.error(error_msg)
            raise
        except DataExtractionError as e:
            error_msg = f"Data extraction failed during {operation}: {e.message}"
            self.logger.error(error_msg)
            raise
        except ValidationError as e:
            error_msg = f"Data validation failed during {operation}: {e.message}"
            self.logger.error(error_msg)
            raise
        except NetworkError as e:
            error_msg = f"Network error during {operation}: {e.message}"
            self.logger.error(error_msg)
            raise
        except Exception as e:
            error_msg = f"Unexpected error during {operation}: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            raise InstagramAnalyzerError(
                f"Analysis failed during {operation}",
                details=str(e)
            )
    
    def initialize_components(self) -> None:
        """
        Initialize all required components.
        
        Raises:
            InstagramAnalyzerError: If component initialization fails
        """
        try:
            self.logger.info("Initializing Instagram analyzer components")
            
            # Initialize WebDriver manager
            self.driver_manager = WebDriverManager(
                headless=self.config.browser.headless,
                user_agent=self.config.browser.user_agent,
                timeout=self.config.browser.timeout
            )
            
            # Initialize authentication manager
            self.auth_manager = AuthenticationManager(self.driver_manager)
            
            # Initialize scrapers
            self.following_scraper = FollowingListScraper(self.driver_manager)
            self.followers_scraper = FollowersListScraper(self.driver_manager)
            
            # Initialize data processor
            self.data_processor = DataProcessor(self.config.filtering)
            
            # Initialize report generator
            self.report_generator = ReportGenerator(self.config.output.directory)
            
            self.logger.info("All components initialized successfully")
            
        except Exception as e:
            error_msg = f"Failed to initialize components: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            raise InstagramAnalyzerError(error_msg, details=str(e))
    
    def authenticate(self, username: str, password: str) -> bool:
        """
        Authenticate with Instagram.
        
        Args:
            username: Instagram username or email
            password: Instagram password
            
        Returns:
            True if authentication successful
            
        Raises:
            AuthenticationError: If authentication fails
            InstagramAnalyzerError: If components not initialized
        """
        if not self.auth_manager:
            raise InstagramAnalyzerError("Components not initialized. Call initialize_components() first.")
        
        with self._error_context("authentication"):
            self._report_progress("Authenticating with Instagram")
            
            success = self.auth_manager.login(username, password)
            
            if success:
                self.logger.info("Authentication successful")
                return True
            else:
                raise AuthenticationError("Authentication failed - invalid credentials or other issue")
    
    def collect_following_list(self, target_username: str) -> List[InstagramUser]:
        """
        Collect the complete following list for the target user.
        
        Args:
            target_username: Instagram username to analyze
            
        Returns:
            List of InstagramUser objects representing followed users
            
        Raises:
            DataExtractionError: If data collection fails
            InstagramAnalyzerError: If components not initialized
        """
        if not self.following_scraper:
            raise InstagramAnalyzerError("Components not initialized. Call initialize_components() first.")
        
        with self._error_context("following list collection"):
            self._report_progress(f"Collecting following list for @{target_username}")
            
            self._following_list = self.following_scraper.scrape_following_list(target_username)
            
            self.logger.info(f"Successfully collected {len(self._following_list)} following users")
            return self._following_list.copy()
    
    def collect_followers_list(self, target_username: str) -> List[InstagramUser]:
        """
        Collect the complete followers list for the target user.
        
        Args:
            target_username: Instagram username to analyze
            
        Returns:
            List of InstagramUser objects representing followers
            
        Raises:
            DataExtractionError: If data collection fails
            InstagramAnalyzerError: If components not initialized
        """
        if not self.followers_scraper:
            raise InstagramAnalyzerError("Components not initialized. Call initialize_components() first.")
        
        with self._error_context("followers list collection"):
            self._report_progress(f"Collecting followers list for @{target_username}")
            
            self._followers_list = self.followers_scraper.scrape_followers_list(target_username)
            
            self.logger.info(f"Successfully collected {len(self._followers_list)} followers")
            return self._followers_list.copy()
    
    def process_data(self, target_username: str) -> AnalysisResult:
        """
        Process collected data to identify non-reciprocal followers.
        
        Args:
            target_username: Instagram username being analyzed
            
        Returns:
            AnalysisResult containing the complete analysis
            
        Raises:
            ValidationError: If data processing fails
            InstagramAnalyzerError: If components not initialized or no data collected
        """
        if not self.data_processor:
            raise InstagramAnalyzerError("Components not initialized. Call initialize_components() first.")
        
        if self._following_list is None or self._followers_list is None:
            raise InstagramAnalyzerError("No data collected. Call collect_following_list() and collect_followers_list() first.")
        
        with self._error_context("data processing"):
            self._report_progress("Processing data to identify non-reciprocal followers")
            
            self._analysis_result = self.data_processor.process_analysis(
                self._following_list,
                self._followers_list,
                target_username
            )
            
            stats = self._analysis_result.generate_summary_statistics()
            self.logger.info(
                f"Data processing complete: {stats['non_reciprocal_followers']} "
                f"non-reciprocal followers found out of {stats['total_following']} following"
            )
            
            return self._analysis_result
    
    def generate_reports(self, output_format: str = None) -> dict:
        """
        Generate analysis reports in the specified format(s).
        
        Args:
            output_format: Format to generate ('console', 'json', 'csv', 'all')
                          If None, uses config setting
            
        Returns:
            Dictionary mapping format names to file paths (empty for console)
            
        Raises:
            InstagramAnalyzerError: If components not initialized or no analysis result
        """
        if not self.report_generator or not self._analysis_result:
            raise InstagramAnalyzerError("Components not initialized or no analysis result available.")
        
        format_to_use = output_format or self.config.output.format
        
        with self._error_context("report generation"):
            self._report_progress(f"Generating reports in {format_to_use} format")
            
            generated_files = {}
            
            if format_to_use == "console":
                self.report_generator.generate_console_report(self._analysis_result)
                generated_files["console"] = ""
                
            elif format_to_use == "json":
                json_path = self.report_generator.generate_json_report(self._analysis_result)
                generated_files["json"] = json_path
                self.logger.info(f"JSON report saved to: {json_path}")
                
            elif format_to_use == "csv":
                csv_path = self.report_generator.generate_csv_report(self._analysis_result)
                generated_files["csv"] = csv_path
                self.logger.info(f"CSV report saved to: {csv_path}")
                
            elif format_to_use == "all":
                # Generate console report
                self.report_generator.generate_console_report(self._analysis_result)
                generated_files["console"] = ""
                
                # Generate file reports
                json_path = self.report_generator.generate_json_report(self._analysis_result)
                csv_path = self.report_generator.generate_csv_report(self._analysis_result)
                
                generated_files.update({
                    "json": json_path,
                    "csv": csv_path
                })
                
                self.logger.info(f"All reports generated - JSON: {json_path}, CSV: {csv_path}")
            
            else:
                raise InstagramAnalyzerError(f"Unsupported output format: {format_to_use}")
            
            return generated_files
    
    def cleanup(self) -> None:
        """
        Clean up resources and sensitive data.
        
        This method ensures proper cleanup of browser resources,
        clears sensitive authentication data, and performs garbage collection.
        """
        self._report_progress("Cleaning up resources and sensitive data")
        
        try:
            # Clear sensitive authentication data
            if self.auth_manager:
                try:
                    self.auth_manager.clear_sensitive_data()
                    self.logger.debug("Authentication data cleared")
                except Exception as e:
                    self.logger.warning(f"Error clearing authentication data: {e}")
            
            # Close browser and clean up WebDriver
            if self.driver_manager:
                try:
                    self.driver_manager.close_driver()
                    self.logger.debug("WebDriver closed")
                except Exception as e:
                    self.logger.warning(f"Error closing WebDriver: {e}")
            
            # Clear collected data from memory
            self._following_list.clear()
            self._followers_list.clear()
            self._analysis_result = None
            
            # Reset component references
            self.auth_manager = None
            self.following_scraper = None
            self.followers_scraper = None
            self.data_processor = None
            self.report_generator = None
            self.driver_manager = None
            
            # Reset progress tracking
            self._current_step = 0
            
            # Force garbage collection
            import gc
            gc.collect()
            
            self.logger.info("Cleanup completed successfully")
            
        except Exception as e:
            self.logger.warning(f"Error during cleanup: {e}")
            # Don't raise exceptions during cleanup - just log them
    
    def run_complete_analysis(self, target_username: str, auth_username: str, auth_password: str) -> AnalysisResult:
        """
        Run the complete Instagram follower analysis workflow.
        
        This is the main entry point that orchestrates the entire analysis process
        from authentication through report generation with comprehensive error handling.
        
        Args:
            target_username: Instagram username to analyze
            auth_username: Username for authentication
            auth_password: Password for authentication
            
        Returns:
            AnalysisResult containing the complete analysis
            
        Raises:
            InstagramAnalyzerError: If any step of the analysis fails
        """
        self.logger.info(f"Starting complete analysis for @{target_username}")
        
        try:
            # Initialize components
            self.initialize_components()
            
            # Authenticate
            self.authenticate(auth_username, auth_password)
            
            # Collect data
            self.collect_following_list(target_username)
            self.collect_followers_list(target_username)
            
            # Process data
            result = self.process_data(target_username)
            
            # Generate reports
            self.generate_reports()
            
            self.logger.info("Complete analysis finished successfully")
            return result
            
        except Exception as e:
            self.logger.error(f"Analysis failed: {str(e)}")
            raise
        finally:
            # Always cleanup, even if analysis failed
            try:
                self.cleanup()
            except Exception as cleanup_error:
                self.logger.warning(f"Cleanup failed: {cleanup_error}")
    
    def get_analysis_result(self) -> Optional[AnalysisResult]:
        """
        Get the current analysis result.
        
        Returns:
            AnalysisResult if analysis has been completed, None otherwise
        """
        return self._analysis_result
    
    def is_authenticated(self) -> bool:
        """
        Check if currently authenticated.
        
        Returns:
            True if authenticated, False otherwise
        """
        return self.auth_manager.is_authenticated() if self.auth_manager else False