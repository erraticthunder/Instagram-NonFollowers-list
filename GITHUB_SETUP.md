# GitHub Setup Guide

This guide will help you upload the Instagram Follower Analyzer project to GitHub.

## Prerequisites

- GitHub account
- Git installed on your computer
- Project folder ready (`instagram-follower-analyzer-github`)

## Step 1: Create GitHub Repository

1. Go to [GitHub](https://github.com)
2. Click the **+** icon in the top right
3. Select **New repository**
4. Fill in the details:
   - **Repository name**: `instagram-follower-analyzer`
   - **Description**: `A Python tool to analyze Instagram followers and identify non-reciprocal relationships`
   - **Visibility**: Choose Public or Private
   - **DO NOT** initialize with README (we already have one)
5. Click **Create repository**

## Step 2: Initialize Git in Your Project

Open PowerShell/Terminal in the `instagram-follower-analyzer-github` folder:

```powershell
cd instagram-follower-analyzer-github
git init
```

## Step 3: Add Files to Git

```powershell
git add .
```

This stages all files for commit.

## Step 4: Create Initial Commit

```powershell
git commit -m "Initial commit: Instagram Follower Analyzer"
```

## Step 5: Connect to GitHub

Replace `YOUR_USERNAME` with your GitHub username:

```powershell
git remote add origin https://github.com/YOUR_USERNAME/instagram-follower-analyzer.git
```

## Step 6: Push to GitHub

```powershell
git branch -M main
git push -u origin main
```

If prompted, enter your GitHub credentials.

## Step 7: Verify Upload

1. Go to your GitHub repository
2. Refresh the page
3. You should see all your files!

## What's Included

Your repository now contains:

### Core Files
- ✅ `README.md` - Comprehensive project documentation
- ✅ `LICENSE` - MIT License with disclaimer
- ✅ `CONTRIBUTING.md` - Contribution guidelines
- ✅ `.gitignore` - Excludes sensitive/unnecessary files
- ✅ `requirements.txt` - Python dependencies
- ✅ `setup.py` - Package setup
- ✅ `pytest.ini` - Test configuration

### Documentation
- ✅ `INSTAGRAM_API_GUIDE.md` - Official API research
- ✅ `INSTAGRAM_SCRAPING_ANALYSIS.md` - Technical analysis
- ✅ `PROJECT_STRUCTURE.md` - Project organization
- ✅ `GITHUB_SETUP.md` - This file

### Source Code
- ✅ `instagram_follower_analyzer/` - Main package
  - `auth/` - Authentication handling
  - `scrapers/` - Web scraping logic
  - `processing/` - Data processing
  - `reporting/` - Report generation
  - `utils/` - Utilities
  - `config/` - Configuration

### Scripts
- ✅ `run_analysis.py` - Main automated script
- ✅ `run_analysis_manual_scroll.py` - Hybrid approach (recommended)
- ✅ `run_analysis_advanced_scroll.py` - Advanced techniques
- ✅ `run_analysis_human_like.py` - Human-like scrolling
- ✅ `run_analysis_existing_session.py` - Connect to existing Chrome

### Tests
- ✅ `tests/` - Complete test suite
  - Unit tests
  - Integration tests
  - Property-based tests
  - Performance tests

### Configuration
- ✅ `config.example.yaml` - Example configuration

## What's Excluded (.gitignore)

The following are automatically excluded:

- ❌ `__pycache__/` - Python cache
- ❌ `*.log` - Log files
- ❌ `config.yaml` - Your personal config (contains username)
- ❌ `*_non_reciprocal*.txt` - Your analysis results
- ❌ `reports/` - Generated reports
- ❌ `.vscode/`, `.idea/` - IDE settings
- ❌ `venv/`, `env/` - Virtual environments
- ❌ `ChromeProfile/` - Chrome debugging data

This protects your privacy and keeps the repository clean.

## Repository Settings (Optional)

### Add Topics

Add relevant topics to help others find your project:

1. Go to your repository
2. Click the gear icon next to "About"
3. Add topics:
   - `instagram`
   - `python`
   - `selenium`
   - `web-scraping`
   - `follower-analysis`
   - `instagram-api`

### Add Description

In the "About" section, add:
```
A Python tool to analyze Instagram followers and identify non-reciprocal relationships. Uses hybrid manual/automated approach for reliability.
```

### Enable Issues

1. Go to Settings → General
2. Check "Issues" under Features
3. This allows others to report bugs and suggest features

### Add Branch Protection (Optional)

For collaborative projects:

1. Go to Settings → Branches
2. Add rule for `main` branch
3. Enable:
   - Require pull request reviews
   - Require status checks to pass

## Making Updates

After making changes to your local code:

```powershell
# Stage changes
git add .

# Commit with descriptive message
git commit -m "Add feature: improved scrolling detection"

# Push to GitHub
git push
```

## Creating Releases

When you have a stable version:

1. Go to your repository
2. Click "Releases" → "Create a new release"
3. Tag version: `v1.0.0`
4. Release title: `Version 1.0.0 - Initial Release`
5. Description: List features and changes
6. Click "Publish release"

## Sharing Your Project

Share your repository:

```
https://github.com/YOUR_USERNAME/instagram-follower-analyzer
```

## Cloning Your Repository

Others (or you on another machine) can clone it:

```powershell
git clone https://github.com/YOUR_USERNAME/instagram-follower-analyzer.git
cd instagram-follower-analyzer
pip install -r requirements.txt
```

## Troubleshooting

### Authentication Failed

If push fails with authentication error:

**Option 1: Personal Access Token**
1. Go to GitHub Settings → Developer settings → Personal access tokens
2. Generate new token (classic)
3. Select scopes: `repo`
4. Copy the token
5. Use token as password when pushing

**Option 2: SSH Key**
1. Generate SSH key: `ssh-keygen -t ed25519 -C "your_email@example.com"`
2. Add to GitHub: Settings → SSH and GPG keys
3. Change remote URL: `git remote set-url origin git@github.com:YOUR_USERNAME/instagram-follower-analyzer.git`

### Large Files

If you get "file too large" error:
1. Check what's being committed: `git status`
2. Add large files to `.gitignore`
3. Remove from staging: `git reset`
4. Commit again

### Wrong Files Committed

To remove sensitive files:
```powershell
git rm --cached config.yaml
git commit -m "Remove sensitive config file"
git push
```

## Next Steps

1. ✅ Upload to GitHub (you're doing this now!)
2. Add a nice README badge (optional)
3. Set up GitHub Actions for CI/CD (optional)
4. Share with the community
5. Accept contributions

## Support

If you need help:
- Check [GitHub Docs](https://docs.github.com)
- Ask in GitHub Discussions
- Open an issue in your repository

---

**Congratulations!** Your project is now on GitHub! 🎉
