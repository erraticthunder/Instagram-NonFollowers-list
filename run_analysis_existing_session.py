#!/usr/bin/env python3
"""
Instagram Follower Analyzer - Using Existing Chrome Session
This version connects to your already-open Chrome browser.
"""

import sys
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

def setup_driver_with_debugging():
    """Connect to existing Chrome instance with remote debugging."""
    print("\n" + "="*60)
    print("SETUP INSTRUCTIONS")
    print("="*60)
    print("\n1. Close ALL Chrome windows first")
    print("2. Open Chrome with remote debugging enabled:")
    print("\n   Windows: Run this command in a NEW terminal:")
    print('   "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\\selenium\\ChromeProfile"')
    print("\n3. In that Chrome window, go to Instagram and log in normally")
    print("4. Once logged in, come back here and press Enter")
    print("\n" + "="*60)
    input("\nPress Enter after you've logged into Instagram in Chrome...")
    
    options = Options()
    options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    
    try:
        driver = webdriver.Chrome(options=options)
        print("\n✅ Connected to your Chrome session!")
        return driver
    except Exception as e:
        print(f"\n❌ Could not connect to Chrome: {e}")
        print("\nMake sure you:")
        print("1. Closed all Chrome windows")
        print("2. Opened Chrome with the command above")
        print("3. Logged into Instagram")
        return None

def get_followers_list(driver, username):
    """Scrape followers list."""
    print(f"\n📥 Collecting followers for @{username}...")
    
    driver.get(f"https://www.instagram.com/{username}/")
    time.sleep(3)
    
    # Click followers link
    try:
        followers_link = driver.find_element(By.PARTIAL_LINK_TEXT, "followers")
        followers_link.click()
        time.sleep(3)  # Increased wait time
    except Exception as e:
        print(f"❌ Could not open followers list: {e}")
        return []
    
    # Scroll and collect
    followers = set()
    last_count = 0
    no_change_count = 0
    scroll_attempts = 0
    max_scrolls = 300  # Increased for large lists
    
    print("   Scrolling through followers (this may take 10-15 minutes)...")
    print("   Expected: ~1,230 followers")
    
    while scroll_attempts < max_scrolls:
        try:
            # Find the scrollable dialog
            dialog = driver.find_element(By.CSS_SELECTOR, "div[role='dialog']")
            
            # Get current scroll position
            current_scroll = driver.execute_script("return arguments[0].scrollTop;", dialog)
            scroll_height = driver.execute_script("return arguments[0].scrollHeight;", dialog)
            
            # Extract usernames from visible elements
            user_links = dialog.find_elements(By.CSS_SELECTOR, "a[role='link']")
            
            for link in user_links:
                try:
                    href = link.get_attribute('href')
                    if href and 'instagram.com/' in href:
                        # Extract username from URL
                        parts = href.rstrip('/').split('/')
                        if len(parts) > 0:
                            potential_username = parts[-1]
                            # Filter out non-username paths
                            if (potential_username and 
                                potential_username not in ['p', 'reel', 'reels', 'tv', 'explore', 'stories'] and
                                not potential_username.startswith('explore') and
                                potential_username != username):
                                followers.add(potential_username)
                except:
                    continue
            
            # Check if we found new users
            if len(followers) > last_count:
                no_change_count = 0
                if len(followers) % 25 == 0 or len(followers) != last_count:
                    print(f"   Progress: {len(followers)} followers collected...")
            else:
                no_change_count += 1
            
            # Stop if no new users for many attempts
            if no_change_count >= 10:
                print(f"   No new followers found after {no_change_count} attempts, stopping...")
                break
            
            last_count = len(followers)
            
            # Scroll down
            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight;", dialog)
            time.sleep(1.2)  # Slightly faster but still safe
            
            scroll_attempts += 1
            
            # Check if we've reached the bottom
            new_scroll = driver.execute_script("return arguments[0].scrollTop;", dialog)
            if new_scroll == current_scroll and new_scroll + 1000 >= scroll_height:
                print(f"   Reached bottom of list")
                break
            
        except Exception as e:
            print(f"   Error at scroll {scroll_attempts}: {e}")
            if scroll_attempts > 20:  # Give up after many errors
                break
            time.sleep(2)
            scroll_attempts += 1
    
    # Close dialog
    try:
        close_btn = driver.find_element(By.CSS_SELECTOR, "svg[aria-label='Close']")
        close_btn.click()
        time.sleep(1)
    except:
        pass
    
    print(f"✅ Collected {len(followers)} followers (expected ~1,230)")
    if len(followers) < 1000:
        print(f"⚠️  WARNING: Only collected {len(followers)} followers, expected ~1,230")
        print(f"   The list may be incomplete. Try running again.")
    
    return list(followers)

def get_following_list(driver, username):
    """Scrape following list."""
    print(f"\n📤 Collecting following for @{username}...")
    
    driver.get(f"https://www.instagram.com/{username}/")
    time.sleep(3)
    
    try:
        following_link = driver.find_element(By.PARTIAL_LINK_TEXT, "following")
        following_link.click()
        time.sleep(2)
    except Exception as e:
        print(f"❌ Could not open following list: {e}")
        return []
    
    following = set()
    last_count = 0
    no_change_count = 0
    
    print("   Scrolling through following...")
    
    for scroll in range(200):
        try:
            dialog = driver.find_element(By.CSS_SELECTOR, "div[role='dialog']")
            user_links = dialog.find_elements(By.CSS_SELECTOR, "a[href^='/']")
            
            for link in user_links:
                href = link.get_attribute('href')
                if href and '/p/' not in href and '/reel/' not in href and '/explore/' not in href:
                    username_match = href.strip('/').split('/')[-1]
                    if username_match and username_match != username:
                        following.add(username_match)
            
            if len(following) == last_count:
                no_change_count += 1
                if no_change_count >= 5:
                    break
            else:
                no_change_count = 0
                if len(following) % 50 == 0:
                    print(f"   Found {len(following)} following...")
            
            last_count = len(following)
            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", dialog)
            time.sleep(1.5)
            
        except Exception as e:
            if scroll > 10:
                break
            time.sleep(2)
    
    # Close dialog
    try:
        close_btn = driver.find_element(By.CSS_SELECTOR, "svg[aria-label='Close']")
        close_btn.click()
        time.sleep(1)
    except:
        pass
    
    print(f"✅ Collected {len(following)} following")
    return list(following)

def main():
    target_username = "erratic_thunder"
    
    print("\n" + "="*60)
    print("Instagram Follower Analyzer")
    print("Using Your Existing Chrome Session")
    print("="*60)
    
    driver = setup_driver_with_debugging()
    if not driver:
        return 1
    
    try:
        # Verify we're on Instagram
        if "instagram.com" not in driver.current_url:
            driver.get("https://www.instagram.com/")
            time.sleep(3)
        
        # Collect data
        followers = get_followers_list(driver, target_username)
        following = get_following_list(driver, target_username)
        
        # Compare
        print("\n" + "="*60)
        print("ANALYSIS RESULTS")
        print("="*60)
        
        print(f"\n📊 Summary for @{target_username}:")
        print(f"   • Followers: {len(followers)}")
        print(f"   • Following: {len(following)}")
        
        followers_set = set(followers)
        non_reciprocal = [user for user in following if user not in followers_set]
        
        print(f"   • Non-reciprocal: {len(non_reciprocal)}")
        
        if non_reciprocal:
            reciprocal_pct = ((len(following) - len(non_reciprocal)) / len(following) * 100) if following else 0
            print(f"   • Reciprocal: {reciprocal_pct:.1f}%")
            
            print(f"\n👥 People you follow who don't follow you back ({len(non_reciprocal)}):")
            print()
            
            for i, user in enumerate(sorted(non_reciprocal), 1):
                print(f"   {i:3d}. @{user}")
                if i >= 50:
                    print(f"\n   ... and {len(non_reciprocal) - 50} more")
                    break
            
            # Save to file
            filename = f"{target_username}_non_reciprocal.txt"
            with open(filename, "w", encoding="utf-8") as f:
                f.write(f"Non-reciprocal followers for @{target_username}\n")
                f.write(f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                for user in sorted(non_reciprocal):
                    f.write(f"@{user}\n")
            
            print(f"\n💾 Full list saved to: {filename}")
        else:
            print("\n🎉 Everyone you follow follows you back!")
        
        print("\n" + "="*60)
        print("✅ Analysis complete!")
        print("="*60)
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Cancelled by user")
        return 130
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
