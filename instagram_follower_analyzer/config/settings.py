"""Configuration management for Instagram Follower Analyzer."""

import os
import yaml
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from pathlib import Path


@dataclass
class BrowserConfig:
    """Browser configuration settings."""
    headless: bool = True
    user_agent: Optional[str] = None
    timeout: int = 30
    window_width: int = 1920
    window_height: int = 1080
    disable_images: bool = True
    disable_javascript: bool = False


@dataclass
class ScrapingConfig:
    """Web scraping configuration settings."""
    delay_between_requests: float = 2.0
    max_retries: int = 3
    pagination_delay: float = 1.0
    scroll_pause_time: float = 2.0
    max_scroll_attempts: int = 10
    element_wait_timeout: int = 10


@dataclass
class OutputConfig:
    """Output and reporting configuration settings."""
    format: str = "console"  # console, json, csv, all
    directory: str = "./reports"
    include_statistics: bool = True
    timestamp_format: str = "%Y%m%d_%H%M%S"
    json_indent: int = 2


@dataclass
class FilteringConfig:
    """Data filtering configuration settings."""
    exclude_verified: bool = False
    exclude_private: bool = False
    exclude_users: List[str] = field(default_factory=list)
    min_follower_count: Optional[int] = None
    max_follower_count: Optional[int] = None


@dataclass
class LoggingConfig:
    """Logging configuration settings."""
    level: str = "INFO"
    file: Optional[str] = "instagram_analyzer.log"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5


@dataclass
class Configuration:
    """Main configuration class containing all settings."""
    browser: BrowserConfig = field(default_factory=BrowserConfig)
    scraping: ScrapingConfig = field(default_factory=ScrapingConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    filtering: FilteringConfig = field(default_factory=FilteringConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    @classmethod
    def from_file(cls, config_path: str) -> 'Configuration':
        """Load configuration from YAML file."""
        config_file = Path(config_path)
        
        if not config_file.exists():
            # Return default configuration if file doesn't exist
            return cls()
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f) or {}
            
            # Extract nested configuration sections
            instagram_config = config_data.get('instagram_analyzer', {})
            
            return cls(
                browser=BrowserConfig(**instagram_config.get('browser', {})),
                scraping=ScrapingConfig(**instagram_config.get('scraping', {})),
                output=OutputConfig(**instagram_config.get('output', {})),
                filtering=FilteringConfig(**instagram_config.get('filtering', {})),
                logging=LoggingConfig(**instagram_config.get('logging', {}))
            )
        
        except (yaml.YAMLError, TypeError, ValueError) as e:
            raise ValueError(f"Error loading configuration from {config_path}: {e}")
    
    @classmethod
    def from_env(cls) -> 'Configuration':
        """Load configuration from environment variables."""
        config = cls()
        
        # Browser settings
        if os.getenv('INSTAGRAM_HEADLESS'):
            config.browser.headless = os.getenv('INSTAGRAM_HEADLESS').lower() == 'true'
        if os.getenv('INSTAGRAM_USER_AGENT'):
            config.browser.user_agent = os.getenv('INSTAGRAM_USER_AGENT')
        if os.getenv('INSTAGRAM_TIMEOUT'):
            config.browser.timeout = int(os.getenv('INSTAGRAM_TIMEOUT'))
        
        # Scraping settings
        if os.getenv('INSTAGRAM_DELAY'):
            config.scraping.delay_between_requests = float(os.getenv('INSTAGRAM_DELAY'))
        if os.getenv('INSTAGRAM_MAX_RETRIES'):
            config.scraping.max_retries = int(os.getenv('INSTAGRAM_MAX_RETRIES'))
        
        # Output settings
        if os.getenv('INSTAGRAM_OUTPUT_FORMAT'):
            config.output.format = os.getenv('INSTAGRAM_OUTPUT_FORMAT')
        if os.getenv('INSTAGRAM_OUTPUT_DIR'):
            config.output.directory = os.getenv('INSTAGRAM_OUTPUT_DIR')
        
        # Logging settings
        if os.getenv('INSTAGRAM_LOG_LEVEL'):
            config.logging.level = os.getenv('INSTAGRAM_LOG_LEVEL')
        if os.getenv('INSTAGRAM_LOG_FILE'):
            config.logging.file = os.getenv('INSTAGRAM_LOG_FILE')
        
        return config
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            'instagram_analyzer': {
                'browser': {
                    'headless': self.browser.headless,
                    'user_agent': self.browser.user_agent,
                    'timeout': self.browser.timeout,
                    'window_width': self.browser.window_width,
                    'window_height': self.browser.window_height,
                    'disable_images': self.browser.disable_images,
                    'disable_javascript': self.browser.disable_javascript,
                },
                'scraping': {
                    'delay_between_requests': self.scraping.delay_between_requests,
                    'max_retries': self.scraping.max_retries,
                    'pagination_delay': self.scraping.pagination_delay,
                    'scroll_pause_time': self.scraping.scroll_pause_time,
                    'max_scroll_attempts': self.scraping.max_scroll_attempts,
                    'element_wait_timeout': self.scraping.element_wait_timeout,
                },
                'output': {
                    'format': self.output.format,
                    'directory': self.output.directory,
                    'include_statistics': self.output.include_statistics,
                    'timestamp_format': self.output.timestamp_format,
                    'json_indent': self.output.json_indent,
                },
                'filtering': {
                    'exclude_verified': self.filtering.exclude_verified,
                    'exclude_private': self.filtering.exclude_private,
                    'exclude_users': self.filtering.exclude_users,
                    'min_follower_count': self.filtering.min_follower_count,
                    'max_follower_count': self.filtering.max_follower_count,
                },
                'logging': {
                    'level': self.logging.level,
                    'file': self.logging.file,
                    'format': self.logging.format,
                    'max_file_size': self.logging.max_file_size,
                    'backup_count': self.logging.backup_count,
                }
            }
        }
    
    def save_to_file(self, config_path: str) -> None:
        """Save configuration to YAML file."""
        config_file = Path(config_path)
        config_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(self.to_dict(), f, default_flow_style=False, indent=2)


def load_configuration(config_path: Optional[str] = None) -> Configuration:
    """Load configuration from file or environment variables."""
    if config_path and Path(config_path).exists():
        return Configuration.from_file(config_path)
    
    # Try default config file locations
    default_paths = [
        'config.yaml',
        'config.yml',
        'instagram_analyzer.yaml',
        'instagram_analyzer.yml',
        os.path.expanduser('~/.instagram_analyzer.yaml'),
        os.path.expanduser('~/.config/instagram_analyzer.yaml')
    ]
    
    for path in default_paths:
        if Path(path).exists():
            return Configuration.from_file(path)
    
    # Fall back to environment variables or defaults
    return Configuration.from_env()