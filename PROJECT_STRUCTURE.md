# Instagram Follower Analyzer - Project Structure

This document outlines the complete project structure for the Instagram Follower Analyzer.

## Directory Structure

```
instagram-follower-analyzer/
├── instagram_follower_analyzer/          # Main package
│   ├── __init__.py                       # Package initialization
│   ├── main.py                           # Main entry point
│   ├── cli.py                            # Command-line interface
│   │
│   ├── auth/                             # Authentication modules
│   │   └── __init__.py
│   │
│   ├── config/                           # Configuration management
│   │   ├── __init__.py
│   │   └── settings.py                   # Configuration classes and loading
│   │
│   ├── models/                           # Data models
│   │   └── __init__.py
│   │
│   ├── processing/                       # Data processing logic
│   │   └── __init__.py
│   │
│   ├── reporting/                        # Report generation
│   │   └── __init__.py
│   │
│   ├── scrapers/                         # Web scraping modules
│   │   └── __init__.py
│   │
│   └── utils/                            # Utility functions
│       ├── __init__.py
│       └── logging.py                    # Logging utilities
│
├── tests/                                # Test suite
│   ├── __init__.py
│   ├── test_config.py                    # Configuration tests
│   └── test_logging.py                   # Logging tests
│
├── config.yaml                           # Default configuration file
├── requirements.txt                      # Python dependencies
├── setup.py                             # Package setup script
├── pytest.ini                           # Pytest configuration
├── README.md                            # Project documentation
├── .gitignore                           # Git ignore rules
└── PROJECT_STRUCTURE.md                 # This file
```

## Package Components

### Core Modules

- **`main.py`**: Main application entry point that delegates to CLI
- **`cli.py`**: Command-line interface with argument parsing and validation

### Configuration System

- **`config/settings.py`**: Complete configuration management system
  - `Configuration`: Main configuration class
  - `BrowserConfig`: Browser-specific settings
  - `ScrapingConfig`: Web scraping parameters
  - `OutputConfig`: Report output settings
  - `FilteringConfig`: Data filtering options
  - `LoggingConfig`: Logging configuration
  - `load_configuration()`: Configuration loading function

### Logging System

- **`utils/logging.py`**: Comprehensive logging utilities
  - `InstagramAnalyzerLogger`: Custom logger class
  - `get_logger()`: Logger instance getter
  - `configure_logging()`: Logger configuration
  - Various logging helper functions for different scenarios

### Package Structure

- **`auth/`**: Authentication and session management (to be implemented)
- **`models/`**: Data models for Instagram users and analysis results (to be implemented)
- **`processing/`**: Data processing and analysis logic (to be implemented)
- **`reporting/`**: Report generation in multiple formats (to be implemented)
- **`scrapers/`**: Web scraping modules for Instagram data (to be implemented)

## Configuration Features

### YAML Configuration Support
- Hierarchical configuration structure
- Environment variable overrides
- Default value fallbacks
- File-based and programmatic configuration loading

### Logging Features
- Colored console output
- File logging with rotation
- Multiple log levels
- Structured logging for different event types

### CLI Features
- Comprehensive argument parsing
- Configuration file support
- Output format selection
- Verbose logging option
- Built-in help and usage examples

## Testing Infrastructure

### Test Organization
- Unit tests for configuration management
- Unit tests for logging utilities
- Property-based testing support (Hypothesis)
- Pytest configuration with markers

### Test Coverage
- Configuration loading and validation
- Logging system functionality
- Error handling scenarios
- File operations and cleanup

## Dependencies

### Core Dependencies
- **selenium**: Web automation framework
- **webdriver-manager**: Automatic WebDriver management
- **hypothesis**: Property-based testing
- **pydantic**: Data validation
- **pyyaml**: YAML configuration parsing
- **colorlog**: Colored logging output

### Development Dependencies
- **pytest**: Testing framework
- **pytest-cov**: Coverage reporting
- **black**: Code formatting
- **flake8**: Code linting
- **mypy**: Type checking

## Installation and Usage

### Installation
```bash
pip install -r requirements.txt
pip install -e .
```

### Usage
```bash
# Using the installed command
instagram-analyzer --username myusername

# Using Python module
python -m instagram_follower_analyzer.main --username myusername

# With configuration file
instagram-analyzer --config my_config.yaml --username myusername
```

### Testing
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=instagram_follower_analyzer

# Run specific test categories
pytest -m unit
pytest -m property
```

## Next Steps

The project structure is now complete and ready for implementation of the core functionality:

1. **Data Models** (Task 2): Instagram user and analysis result classes
2. **WebDriver Management** (Task 3): Browser automation setup
3. **Authentication** (Task 4): Instagram login and session management
4. **Data Scraping** (Task 6): Following and followers list extraction
5. **Data Processing** (Task 7): List comparison and analysis
6. **Report Generation** (Task 8): Multi-format output generation

Each subsequent task will build upon this foundation, implementing specific functionality while maintaining the established architecture and patterns.