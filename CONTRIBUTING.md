# Contributing to Instagram Follower Analyzer

Thank you for considering contributing to this project! Here are some guidelines to help you get started.

## Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Help others learn and grow
- Respect privacy and ethical boundaries

## How to Contribute

### Reporting Bugs

If you find a bug, please open an issue with:

1. **Clear title**: Describe the issue briefly
2. **Description**: Detailed explanation of the problem
3. **Steps to reproduce**: How to recreate the issue
4. **Expected behavior**: What should happen
5. **Actual behavior**: What actually happens
6. **Environment**: OS, Python version, Chrome version
7. **Logs**: Relevant error messages or logs

### Suggesting Features

For feature requests, open an issue with:

1. **Use case**: Why is this feature needed?
2. **Description**: What should the feature do?
3. **Alternatives**: Other ways to achieve the same goal
4. **Implementation ideas**: How might this work?

### Pull Requests

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/your-feature-name`
3. **Make your changes**
4. **Add tests**: Ensure new code is tested
5. **Run tests**: `pytest` - all tests should pass
6. **Update documentation**: README, docstrings, etc.
7. **Commit with clear messages**: Describe what and why
8. **Push to your fork**: `git push origin feature/your-feature-name`
9. **Open a pull request**: Describe your changes

### Code Style

- Follow PEP 8 style guidelines
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Keep functions focused and small
- Comment complex logic

Example:
```python
def extract_usernames(driver: webdriver.Chrome) -> List[str]:
    """
    Extract usernames from Instagram dialog.
    
    Args:
        driver: Selenium WebDriver instance
        
    Returns:
        List of extracted usernames
        
    Raises:
        NoSuchElementException: If dialog not found
    """
    usernames = []
    # Implementation...
    return usernames
```

### Testing

- Write tests for new functionality
- Use pytest for unit tests
- Use Hypothesis for property-based tests
- Aim for high test coverage
- Test edge cases and error conditions

Run tests:
```bash
# All tests
pytest

# Specific file
pytest tests/test_data_processing.py

# With coverage
pytest --cov=instagram_follower_analyzer

# Verbose output
pytest -v
```

### Documentation

- Update README.md for user-facing changes
- Update docstrings for code changes
- Add comments for complex logic
- Update PROJECT_STRUCTURE.md if structure changes
- Create examples for new features

## Development Setup

1. Clone your fork:
```bash
git clone https://github.com/yourusername/instagram-follower-analyzer.git
cd instagram-follower-analyzer
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
pip install pytest pytest-cov hypothesis  # Testing dependencies
```

4. Create config file:
```bash
copy config.example.yaml config.yaml
```

5. Run tests:
```bash
pytest
```

## Project Structure

```
instagram-follower-analyzer/
├── instagram_follower_analyzer/
│   ├── auth/              # Authentication
│   ├── scrapers/          # Web scraping
│   ├── processing/        # Data processing
│   ├── reporting/         # Report generation
│   ├── utils/             # Utilities
│   └── config/            # Configuration
├── tests/                 # Test suite
└── run_*.py              # Entry point scripts
```

## Areas for Contribution

### High Priority

- Improve scrolling reliability
- Better anti-detection measures
- Enhanced error handling
- Performance optimizations
- More comprehensive tests

### Medium Priority

- Additional report formats (JSON, CSV)
- Better logging and debugging
- Configuration validation
- Progress indicators
- Retry mechanisms

### Low Priority

- UI/GUI interface
- Database storage
- Historical tracking
- Comparison reports
- Batch processing

## Ethical Guidelines

When contributing, please:

- **Respect Instagram's ToS**: Don't encourage ToS violations
- **Protect privacy**: Don't store or share user data
- **Rate limiting**: Don't remove anti-detection measures
- **Educational focus**: Keep the tool for personal/educational use
- **No commercial use**: Don't add features for commercial scraping

## Questions?

If you have questions:

1. Check existing issues and documentation
2. Open a discussion issue
3. Ask in pull request comments

## Recognition

Contributors will be:
- Listed in the README
- Credited in release notes
- Appreciated for their work!

Thank you for contributing! 🎉
