#!/usr/bin/env python3
"""
Instagram Follower Analyzer - Manual Scroll Method
YOU scroll manually, the script extracts the data
"""

import sys
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

def setup_driver():
    """Connect to existing Chrome instance."""
    options = Options()
    options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    
    try:
        driver = webdriver.Chrome(options=options)
        print("✅ Connected to Chrome!")
        return driver
    except Exception as e:
        print(f"❌ Could not connect: {e}")
        return None

def extract_usernames_from_dialog(driver):
    """Extract all usernames from the currently open dialog."""
    usernames = set()
    
    try:
        dialog = driver.find_element(By.CSS_SELECTOR, "div[role='dialog']")
        links = dialog.find_elements(By.TAG_NAME, "a")
        
        for link in links:
            try:
                href = link.get_attribute('href')
                if href and 'instagram.com/' in href:
                    parts = href.rstrip('/').split('/')
                    if len(parts) > 0:
                        username = parts[-1]
                        if (username and 
                            username not in ['p', 'reel', 'reels', 'tv', 'explore', 'stories', 'accounts', 'direct', 'erratic_thunder'] and
                            not username.startswith('explore')):
                            usernames.add(username)
            except:
                continue
    except Exception as e:
        print(f"Error extracting usernames: {e}")
    
    return list(usernames)

def get_followers_with_manual_scroll(driver, username):
    """Get followers - YOU scroll manually."""
    print("\n" + "="*60)
    print("STEP 1: COLLECTING FOLLOWERS")
    print("="*60)
    
    driver.get(f"https://www.instagram.com/{username}/")
    time.sleep(3)
    
    # Click followers
    try:
        links = driver.find_elements(By.TAG_NAME, "a")
        for link in links:
            href = link.get_attribute('href')
            if href and 'followers' in href:
                print("\n✅ Opening followers dialog...")
                link.click()
                time.sleep(3)
                break
    except Exception as e:
        print(f"❌ Error: {e}")
        return []
    
    print("\n📜 MANUAL SCROLLING REQUIRED:")
    print("   1. Look at the Chrome window")
    print("   2. The followers dialog should be open")
    print("   3. SCROLL DOWN manually until you reach the bottom")
    print("   4. You'll know you're done when no new followers load")
    print("   5. Expected: ~1,230 followers")
    print("\n⏳ Scroll now, then come back here and press Enter...")
    input()
    
    print("\n📥 Extracting all followers from the dialog...")
    followers = extract_usernames_from_dialog(driver)
    print(f"✅ Extracted {len(followers)} followers")
    
    # Close dialog
    try:
        from selenium.webdriver.common.keys import Keys
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
        time.sleep(2)
    except:
        pass
    
    return followers

def get_following_with_manual_scroll(driver, username):
    """Get following - YOU scroll manually."""
    print("\n" + "="*60)
    print("STEP 2: COLLECTING FOLLOWING")
    print("="*60)
    
    driver.get(f"https://www.instagram.com/{username}/")
    time.sleep(3)
    
    # Click following
    try:
        links = driver.find_elements(By.TAG_NAME, "a")
        for link in links:
            href = link.get_attribute('href')
            if href and 'following' in href and 'followers' not in href:
                print("\n✅ Opening following dialog...")
                link.click()
                time.sleep(3)
                break
    except Exception as e:
        print(f"❌ Error: {e}")
        return []
    
    print("\n📜 MANUAL SCROLLING REQUIRED:")
    print("   1. Look at the Chrome window")
    print("   2. The following dialog should be open")
    print("   3. SCROLL DOWN manually until you reach the bottom")
    print("   4. You'll know you're done when no new following load")
    print("   5. Expected: ~602 following")
    print("\n⏳ Scroll now, then come back here and press Enter...")
    input()
    
    print("\n📥 Extracting all following from the dialog...")
    following = extract_usernames_from_dialog(driver)
    print(f"✅ Extracted {len(following)} following")
    
    # Close dialog
    try:
        from selenium.webdriver.common.keys import Keys
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
        time.sleep(2)
    except:
        pass
    
    return following

def main():
    target_username = "erratic_thunder"
    
    print("\n" + "="*60)
    print("Instagram Follower Analyzer")
    print("Manual Scroll Method")
    print("="*60)
    print("\nThis method requires YOU to scroll manually")
    print("The script will extract the data after you scroll")
    print("="*60)
    
    driver = setup_driver()
    if not driver:
        return 1
    
    try:
        # Collect followers (you scroll)
        followers = get_followers_with_manual_scroll(driver, target_username)
        
        # Collect following (you scroll)
        following = get_following_with_manual_scroll(driver, target_username)
        
        # Analyze
        print("\n" + "="*60)
        print("ANALYSIS RESULTS")
        print("="*60)
        
        print(f"\n📊 Summary for @{target_username}:")
        print(f"   • Followers: {len(followers)}")
        print(f"   • Following: {len(following)}")
        
        # Find non-reciprocal
        followers_set = set(followers)
        non_reciprocal = [user for user in following if user not in followers_set]
        
        print(f"   • Non-reciprocal: {len(non_reciprocal)}")
        
        if non_reciprocal:
            reciprocal_pct = ((len(following) - len(non_reciprocal)) / len(following) * 100) if following else 0
            print(f"   • Reciprocal: {reciprocal_pct:.1f}%")
            
            print(f"\n👥 People you follow who DON'T follow you back ({len(non_reciprocal)}):")
            print()
            
            for i, user in enumerate(sorted(non_reciprocal), 1):
                print(f"   {i:3d}. @{user}")
                if i >= 100:
                    print(f"\n   ... and {len(non_reciprocal) - 100} more")
                    break
            
            # Save to file
            filename = f"{target_username}_non_reciprocal_final.txt"
            with open(filename, "w", encoding="utf-8") as f:
                f.write(f"Non-reciprocal followers for @{target_username}\n")
                f.write(f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Followers: {len(followers)}, Following: {len(following)}\n")
                f.write(f"Non-reciprocal: {len(non_reciprocal)}\n\n")
                for user in sorted(non_reciprocal):
                    f.write(f"@{user}\n")
            
            print(f"\n💾 Full list saved to: {filename}")
        else:
            print("\n🎉 Everyone you follow follows you back!")
        
        print("\n" + "="*60)
        print("✅ Analysis Complete!")
        print("="*60)
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Cancelled")
        return 130
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
