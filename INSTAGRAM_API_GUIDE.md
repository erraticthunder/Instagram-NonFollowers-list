# Instagram Official API Guide

## Research Summary (January 2026)

After researching the Instagram Graph API, here's what I found about getting follower/following lists:

## The Bad News 🚫

**Instagram Graph API DOES NOT provide access to follower/following lists.**

According to [official Meta documentation](https://developers.facebook.com/community/threads/554226092217406/):

> "No, it's not possible to get the names of a user's followers. However, the Insights API provides info about the number of followers, etc."

### What Happened?

1. **Old Instagram API (Pre-2018)**: Had endpoints for followers/following
   - `/users/{user-id}/followed-by` - Get followers
   - `/users/{user-id}/follows` - Get following
   - **Status**: Deprecated April 4, 2018 due to privacy concerns

2. **Current Instagram Graph API (2018-Present)**: Does NOT have these endpoints
   - Reason: Privacy protection after API misuse
   - Many developers were scraping user data at scale

## What the Instagram Graph API CAN Do

The current API is designed for **Business and Creator accounts** only and provides:

### ✅ Available Features:
- Get follower **COUNT** (number only, not names)
- Get following **COUNT** (number only, not names)
- Publish photos, videos, stories
- Get media insights (likes, comments, engagement)
- Moderate comments
- Get basic profile data
- Discover hashtagged media
- Find @mentions

### ❌ NOT Available:
- List of follower usernames
- List of following usernames
- Access to consumer (personal) accounts
- Detailed follower demographics beyond aggregated insights

## Requirements for Instagram Graph API

Even though it won't help with your use case, here's what you'd need:

### 1. Account Requirements
- Must be an Instagram **Business** or **Creator** account
- Cannot use with personal accounts
- Must be linked to a Facebook Page

### 2. App Setup
- Create a Facebook App
- Add Instagram Graph API product
- Go through App Review process
- Get approved for specific permissions

### 3. Authentication
- Implement Facebook Login
- Request Instagram permissions
- Get user access token
- Token expires and needs refresh

### 4. Development Time
- Setup: 2-4 hours
- App Review: 1-2 weeks (if approved)
- Implementation: 4-8 hours

## Why This Doesn't Help You

For your use case (@erratic_thunder finding non-reciprocal followers):

1. **No follower list access**: API only gives you the COUNT, not the names
2. **Personal account**: Your account is likely personal, not Business/Creator
3. **Complex setup**: Requires Facebook app, review process, etc.
4. **Doesn't solve the problem**: Even with API access, you can't get the data you need

## Alternative Solutions

Since the official API doesn't provide follower/following lists, here are your actual options:

### Option 1: Hybrid Manual Approach ✅ (Recommended)
**File**: `run_analysis_manual_scroll.py`

**What it does**:
- You manually scroll through followers/following
- Script extracts the data after you scroll
- Takes 5-10 minutes total

**Pros**:
- Works reliably
- Accurate results
- No account risk
- No setup required

**Cons**:
- Requires manual scrolling
- Not fully automated

**Best for**: Personal use, occasional analysis

### Option 2: Third-Party Services 💰
Services that handle Instagram scraping:

**Phantombuster** (https://phantombuster.com/)
- Automated Instagram scraping
- Handles anti-bot measures
- Cost: ~$30-70/month
- May violate Instagram ToS

**Apify** (https://apify.com/)
- Instagram scrapers available
- Pay per use
- Cost: ~$0.25 per 1000 profiles
- May violate Instagram ToS

**Shofo.ai** (https://shofo.ai/)
- Instagram API alternative
- Provides follower/following lists
- Cost: Pay per API call
- May violate Instagram ToS

**Pros**:
- Fully automated
- Handle technical challenges
- Maintained by professionals

**Cons**:
- Costs money
- May violate Instagram ToS
- Risk of account restrictions
- Requires API integration

**Best for**: Business use with budget

### Option 3: Instagram's Undocumented GraphQL API ⚠️
Instagram has an internal GraphQL API that the web app uses.

**How it works**:
- Login to Instagram in browser
- Use browser console to make GraphQL queries
- Can get follower/following lists

**Example** (from StackOverflow):
```javascript
// This uses Instagram's internal API
// Not officially supported, may break anytime
const userId = "YOUR_USER_ID";
const url = `https://www.instagram.com/graphql/query/?query_hash=d04b0a864b4b54837c0d870b0e77e076&variables={"id":"${userId}","first":50}`;
```

**Pros**:
- Can get full follower/following lists
- No third-party service needed

**Cons**:
- Violates Instagram ToS
- Not officially supported
- Can break at any time
- Risk of account ban
- Requires reverse engineering
- Rate limited

**Best for**: Not recommended

### Option 4: Browser Extension
Create a Chrome extension that runs in the browser.

**How it works**:
- Extension runs in actual browser (not Selenium)
- Uses real user session
- Can trigger scrolling more naturally

**Pros**:
- Runs in real browser context
- May bypass some anti-automation
- Can use real user session

**Cons**:
- Still may not trigger lazy loading
- Complex to develop
- May violate Instagram ToS
- Requires Chrome extension development

**Best for**: Advanced users willing to develop

## My Recommendation

Based on your needs (@erratic_thunder, personal account, occasional use):

### Use the Hybrid Manual Approach

**Why**:
1. The official API doesn't provide what you need
2. Third-party services cost money and may risk your account
3. Undocumented APIs violate ToS and can break
4. Manual scrolling takes 5-10 minutes - reasonable trade-off

**How to use**:
```bash
# 1. Start Chrome with debugging (if not running)
Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList "--remote-debugging-port=9222","--user-data-dir=C:\selenium\ChromeProfile"

# 2. Login to Instagram in that Chrome window

# 3. Run the script
python run_analysis_manual_scroll.py

# 4. Follow the prompts:
#    - Script opens followers dialog
#    - You scroll down until all loaded (~2-3 minutes)
#    - Press Enter
#    - Script opens following dialog
#    - You scroll down until all loaded (~2-3 minutes)
#    - Press Enter
#    - Script shows results and saves to file
```

## Summary Table

| Solution | Automation | Cost | Setup Time | Account Risk | Data Accuracy |
|----------|-----------|------|------------|--------------|---------------|
| **Official API** | ❌ N/A | Free | N/A | None | N/A - No access to lists |
| **Hybrid Manual** | Partial | Free | 5 min | None | ✅ High |
| **Third-party** | ✅ Full | $30-70/mo | 1-2 hours | Medium | ✅ High |
| **GraphQL API** | ✅ Full | Free | 4-8 hours | High | ✅ High |
| **Browser Extension** | ✅ Full | Free | 8-16 hours | Medium | Medium |

## Conclusion

**The Instagram Official API cannot help with your use case** because it doesn't provide access to follower/following lists. This is by design for privacy protection.

Your best option remains the hybrid manual approach, which:
- Works reliably
- Takes 5-10 minutes
- Has no account risk
- Requires no ongoing costs
- Provides accurate results

The time investment to build a fully automated solution (8-40 hours) isn't justified to save 5-10 minutes of manual scrolling, especially considering the account risks and ToS violations involved.

## References

- [Instagram Graph API Documentation](https://developers.facebook.com/docs/instagram-api)
- [Meta Developer Community - Followers API](https://developers.facebook.com/community/threads/554226092217406/)
- [Instagram API Changelog](https://www.instagram.com/developer/changelog/)
- [StackOverflow: Instagram API Followers](https://stackoverflow.com/questions/52600488/instagram-graph-api-get-followers-of-followers)
