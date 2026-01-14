#!/usr/bin/env python3
"""
Instagram Follower Analyzer - Human-like Scrolling
Attempts to mimic human scrolling behavior more closely
"""

import sys
import time
import random
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains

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

def human_like_scroll(driver, dialog):
    """
    Scroll in a more human-like way with:
    - Variable scroll amounts
    - Random pauses
    - Mouse movements
    - Occasional scroll-ups
    """
    actions = ActionChains(driver)
    
    # Move mouse to dialog to ensure focus
    try:
        actions.move_to_element(dialog).perform()
        time.sleep(0.5)
    except:
        pass
    
    # Scroll with human-like behavior
    scroll_script = """
    const dialog = arguments[0];
    const scrollAmount = arguments[1];
    dialog.scrollTop += scrollAmount;
    return dialog.scrollTop;
    """
    
    last_height = 0
    no_change_count = 0
    scroll_attempts = 0
    max_attempts = 300
    
    print("   Starting human-like scrolling...")
    
    while scroll_attempts < max_attempts:
        # Variable scroll amounts (like a human)
        scroll_amount = random.randint(100, 400)
        
        # Occasionally scroll up a bit (like reading)
        if random.random() < 0.1:
            scroll_amount = -random.randint(50, 150)
        
        # Execute scroll
        current_height = driver.execute_script(scroll_script, dialog, scroll_amount)
        
        # Random pause (humans don't scroll at constant speed)
        pause = random.uniform(0.2, 0.8)
        time.sleep(pause)
        
        # Occasionally longer pause (like reading a profile)
        if random.random() < 0.15:
            time.sleep(random.uniform(1.0, 2.5))
        
        # Check if we've reached the bottom
        if current_height == last_height and scroll_amount > 0:
            no_change_count += 1
            if no_change_count >= 5:
                print(f"   ✅ Reached bottom after {scroll_attempts} scrolls")
                break
        else:
            no_change_count = 0
        
        last_height = current_height
        scroll_attempts += 1
        
        if scroll_attempts % 20 == 0:
            print(f"   ... scrolled {scroll_attempts} times")
    
    # Final wait for any pending loads
    time.sleep(3)
    
    return scroll_attempts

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

def get_followers_human_like(driver, username):
    """Get followers with human-like scrolling."""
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
    
    # Find dialog and scroll
    try:
        dialog = driver.find_element(By.CSS_SELECTOR, "div[role='dialog']")
        scroll_count = human_like_scroll(driver, dialog)
        print(f"   Completed {scroll_count} scroll actions")
    except Exception as e:
        print(f"❌ Scroll error: {e}")
    
    print("\n📥 Extracting followers...")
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

def get_following_human_like(driver, username):
    """Get following with human-like scrolling."""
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
    
    # Find dialog and scroll
    try:
        dialog = driver.find_element(By.CSS_SELECTOR, "div[role='dialog']")
        scroll_count = human_like_scroll(driver, dialog)
        print(f"   Completed {scroll_count} scroll actions")
    except Exception as e:
        print(f"❌ Scroll error: {e}")
    
    print("\n📥 Extracting following...")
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
    print("Human-like Scrolling Method")
    print("="*60)
    print("\nAttempting to mimic human scrolling behavior:")
    print("  • Variable scroll speeds")
    print("  • Random pauses")
    print("  • Occasional scroll-ups")
    print("  • Mouse movements")
    print("="*60)
    
    driver = setup_driver()
    if not driver:
        return 1
    
    try:
        # Collect followers
        followers = get_followers_human_like(driver, target_username)
        
        # Collect following
        following = get_following_human_like(driver, target_username)
        
        # Analyze
        print("\n" + "="*60)
        print("ANALYSIS RESULTS")
        print("="*60)
        
        print(f"\n📊 Summary for @{target_username}:")
        print(f"   • Followers: {len(followers)} (expected ~1,230)")
        print(f"   • Following: {len(following)} (expected ~602)")
        
        if len(followers) < 1000:
            print(f"\n⚠️  WARNING: Only got {len(followers)} followers, expected ~1,230")
        if len(following) < 500:
            print(f"⚠️  WARNING: Only got {len(following)} following, expected ~602")
        
        # Find non-reciprocal
        followers_set = set(followers)
        non_reciprocal = [user for user in following if user not in followers_set]
        
        print(f"   • Non-reciprocal: {len(non_reciprocal)}")
        
        if non_reciprocal and len(followers) > 1000 and len(following) > 500:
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
            print("\n⚠️  Results may be incomplete due to scrolling issues")
        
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
