# Instagram Follower Analyzer

A Python tool to analyze Instagram followers and identify non-reciprocal relationships (people you follow who don't follow you back).

## ⚠️ Important Notice

This tool uses web scraping techniques to access Instagram data. Please note:

- **Instagram's Official API does not provide follower/following lists** (see [INSTAGRAM_API_GUIDE.md](INSTAGRAM_API_GUIDE.md))
- Web scraping may violate Instagram's Terms of Service
- Use at your own risk - your account could be restricted
- Recommended for personal, occasional use only
- Instagram's anti-bot measures make full automation difficult (see [INSTAGRAM_SCRAPING_ANALYSIS.md](INSTAGRAM_SCRAPING_ANALYSIS.md))

## Features

- ✅ Analyze followers vs following
- ✅ Identify non-reciprocal relationships
- ✅ Generate detailed HTML reports
- ✅ Export results to text files
- ✅ Hybrid manual/automated approach for reliability
- ✅ Rate limiting and anti-detection measures
- ✅ Comprehensive error handling and logging

## Installation

### Prerequisites

- Python 3.8 or higher
- Google Chrome browser
- ChromeDriver (compatible with your Chrome version)

### Setup

1. Clone the repository:
```bash
git clone https://github.com/yourusername/instagram-follower-analyzer.git
cd instagram-follower-analyzer
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create configuration file:
```bash
copy config.example.yaml config.yaml
```

4. Edit `config.yaml` with your settings:
```yaml
instagram:
  username: "your_username"
  
selenium:
  headless: false
  implicit_wait: 10
  page_load_timeout: 30
  
scraping:
  scroll_pause_time: 2.0
  max_scroll_attempts: 200
  rate_limit_delay: 1.0
```

## Usage

### Method 1: Hybrid Manual Approach (Recommended)

This method combines manual scrolling with automated data extraction for the most reliable results.

1. Start Chrome with remote debugging:
```powershell
Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList "--remote-debugging-port=9222","--user-data-dir=C:\selenium\ChromeProfile"
```

2. Login to Instagram in that Chrome window

3. Run the script:
```bash
python run_analysis_manual_scroll.py
```

4. Follow the prompts:
   - Script opens followers dialog
   - **You manually scroll** down until all followers are loaded
   - Press Enter when done
   - Script opens following dialog
   - **You manually scroll** down until all following are loaded
   - Press Enter when done
   - Script analyzes and shows results

**Time required**: 5-10 minutes total

**Pros**: Most reliable, accurate results, no account risk

**Cons**: Requires manual scrolling

### Method 2: Automated Approach (Limited)

Attempts full automation but may only load partial data due to Instagram's anti-bot measures.

```bash
python run_analysis.py
```

**Note**: This typically only loads 10-50 users instead of your full list due to Instagram's lazy loading detection.

### Method 3: Advanced Scrolling Techniques

Experimental approaches that attempt to bypass Instagram's anti-automation:

```bash
# Human-like scrolling with random timing
python run_analysis_human_like.py

# Element-based scrolling with mutation observers
python run_analysis_advanced_scroll.py
```

**Note**: These may work slightly better but still face Instagram's anti-bot measures.

## Output

The tool generates:

1. **Console output**: Summary of results
2. **Text file**: `{username}_non_reciprocal.txt` - List of non-reciprocal followers
3. **HTML report**: Detailed analysis with statistics (when using full analyzer)

Example output:
```
📊 Summary for @your_username:
   • Followers: 1,230
   • Following: 602
   • Non-reciprocal: 245
   • Reciprocal: 59.3%

👥 People you follow who DON'T follow you back (245):
   1. @user1
   2. @user2
   ...
```

## Project Structure

```
instagram-follower-analyzer/
├── instagram_follower_analyzer/
│   ├── auth/              # Authentication handling
│   ├── scrapers/          # Web scraping logic
│   ├── processing/        # Data processing
│   ├── reporting/         # Report generation
│   ├── utils/             # Utilities (logging, errors, retry)
│   └── config/            # Configuration management
├── tests/                 # Test suite
├── run_analysis.py        # Main automated script
├── run_analysis_manual_scroll.py  # Hybrid manual approach
├── run_analysis_advanced_scroll.py  # Advanced techniques
├── requirements.txt       # Python dependencies
├── config.example.yaml    # Example configuration
└── README.md             # This file
```

## Technical Details

### Why Automation is Difficult

Instagram's follower/following lists use lazy loading that specifically resists automation:

- Detects automated scrolling and refuses to load content
- Only responds to genuine user interactions
- Uses browser fingerprinting and behavior analysis
- Rate limits automated requests

See [INSTAGRAM_SCRAPING_ANALYSIS.md](INSTAGRAM_SCRAPING_ANALYSIS.md) for detailed analysis.

### Why Not Use the Official API?

Instagram's Graph API does not provide access to follower/following lists. It only provides:
- Follower count (number only)
- Following count (number only)
- Media insights and engagement metrics

See [INSTAGRAM_API_GUIDE.md](INSTAGRAM_API_GUIDE.md) for complete API research.

## Testing

Run the test suite:

```bash
# All tests
pytest

# Specific test file
pytest tests/test_data_processing.py

# With coverage
pytest --cov=instagram_follower_analyzer
```

## Configuration

Key configuration options in `config.yaml`:

```yaml
instagram:
  username: "your_username"  # Your Instagram username

selenium:
  headless: false           # Run browser in background
  implicit_wait: 10         # Wait time for elements
  page_load_timeout: 30     # Page load timeout

scraping:
  scroll_pause_time: 2.0    # Pause between scrolls
  max_scroll_attempts: 200  # Maximum scroll attempts
  rate_limit_delay: 1.0     # Delay between requests

logging:
  level: "INFO"             # Logging level
  file: "instagram_analyzer.log"
```

## Troubleshooting

### "Only got 14 followers, expected 1,230"

This is Instagram's anti-automation at work. Use the hybrid manual approach instead.

### "Authentication failed"

- Make sure you're logged into Instagram in the Chrome window
- Check that Chrome is running with remote debugging
- Verify the debugging port (9222) is correct

### "Could not connect to Chrome"

Start Chrome with remote debugging:
```powershell
Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList "--remote-debugging-port=9222","--user-data-dir=C:\selenium\ChromeProfile"
```

### ChromeDriver version mismatch

Download ChromeDriver matching your Chrome version from:
https://chromedriver.chromium.org/downloads

## Limitations

- Cannot access private accounts you don't follow
- Requires manual scrolling for reliable results
- May be detected by Instagram's anti-bot measures
- Rate limited to prevent account restrictions
- Does not work with Instagram's official API

## Legal & Ethical Considerations

- This tool is for personal, educational use only
- Web scraping may violate Instagram's Terms of Service
- Use responsibly and respect others' privacy
- Do not use for commercial purposes
- Do not scrape data at scale
- Your account may be restricted if detected

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Disclaimer

This tool is provided as-is for educational purposes. The authors are not responsible for:
- Account restrictions or bans
- Violations of Instagram's Terms of Service
- Misuse of the tool
- Any damages resulting from use

Use at your own risk.

## Support

For issues and questions:
- Open an issue on GitHub
- Check existing issues for solutions
- Read the documentation files:
  - [INSTAGRAM_API_GUIDE.md](INSTAGRAM_API_GUIDE.md)
  - [INSTAGRAM_SCRAPING_ANALYSIS.md](INSTAGRAM_SCRAPING_ANALYSIS.md)
  - [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

## Acknowledgments

- Built with Selenium WebDriver
- Uses Python Hypothesis for property-based testing
- Inspired by the need for Instagram relationship analysis

---

**Remember**: The hybrid manual approach is the most reliable method. Full automation is difficult due to Instagram's anti-bot measures.
