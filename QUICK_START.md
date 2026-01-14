# Quick Start Guide

Get up and running with Instagram Follower Analyzer in 5 minutes.

## Installation (2 minutes)

```powershell
# 1. Clone or download the project
cd instagram-follower-analyzer-github

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create config file
copy config.example.yaml config.yaml

# 4. Edit config.yaml - add your Instagram username
notepad config.yaml
```

## Usage (3 minutes)

### Recommended: Hybrid Manual Approach

**Step 1**: Start Chrome with debugging
```powershell
Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList "--remote-debugging-port=9222","--user-data-dir=C:\selenium\ChromeProfile"
```

**Step 2**: Login to Instagram in that Chrome window

**Step 3**: Run the script
```powershell
python run_analysis_manual_scroll.py
```

**Step 4**: Follow prompts
- Script opens followers → You scroll → Press Enter
- Script opens following → You scroll → Press Enter
- Done! Results saved to file

## Output

You'll get:
- Console summary
- `{username}_non_reciprocal.txt` - List of people who don't follow back

## That's It!

For more details, see [README.md](README.md)

## Common Issues

**"Could not connect to Chrome"**
→ Make sure Chrome is running with debugging (Step 1)

**"Only got 14 followers"**
→ Use the manual scroll approach, not automated

**"Authentication failed"**
→ Login to Instagram in the Chrome window first

## Need Help?

- Read [README.md](README.md) for full documentation
- Check [INSTAGRAM_SCRAPING_ANALYSIS.md](INSTAGRAM_SCRAPING_ANALYSIS.md) for technical details
- Open an issue on GitHub
