#!/usr/bin/env python3
"""
Instagram Follower Analyzer - Advanced Scrolling Techniques
Uses multiple strategies to trigger Instagram's lazy loading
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

def advanced_scroll_strategy(driver, dialog, expected_count):
    """
    Advanced scrolling with multiple techniques:
    1. Scroll to specific elements (not just positions)
    2. Trigger scroll events explicitly
    3. Wait for network activity
    4. Use IntersectionObserver to detect new elements
    """
    
    # Install a mutation observer to detect new elements
    observer_script = """
    window.newElementsDetected = 0;
    const dialog = arguments[0];
    
    const observer = new MutationObserver((mutations) => {
        mutations.forEach((mutation) => {
            if (mutation.addedNodes.length > 0) {
                window.newElementsDetected++;
            }
        });
    });
    
    observer.observe(dialog, {
        childList: true,
        subtree: true
    });
    
    return true;
    """
    
    driver.execute_script(observer_script, dialog)
    print("   Installed mutation observer")
    
    # Scrolling strategy
    scroll_script = """
    const dialog = arguments[0];
    const scrollableDiv = dialog.querySelector('div[style*="overflow"]') || dialog;
    
    // Get all user links
    const links = Array.from(dialog.querySelectorAll('a[href*="/"]'));
    const userLinks = links.filter(a => {
        const href = a.getAttribute('href');
        return href && !href.includes('/p/') && !href.includes('/reel/');
    });
    
    // Scroll to the last visible element
    if (userLinks.length > 0) {
        const lastLink = userLinks[userLinks.length - 1];
        lastLink.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }
    
    return userLinks.length;
    """
    
    last_count = 0
    no_change_iterations = 0
    total_iterations = 0
    max_iterations = 200
    
    print(f"   Target: {expected_count} users")
    print("   Starting advanced scroll...")
    
    while total_iterations < max_iterations:
        # Execute scroll
        current_count = driver.execute_script(scroll_script, dialog)
        
        # Check mutation observer
        new_elements = driver.execute_script("return window.newElementsDetected;")
        driver.execute_script("window.newElementsDetected = 0;")
        
        # Wait for content to load
        time.sleep(1.5)
        
        # Progress update
        if total_iterations % 10 == 0:
            print(f"   ... iteration {total_iterations}: {current_count} users visible, {new_elements} new elements")
        
        # Check if we're making progress
        if current_count == last_count and new_elements == 0:
            no_change_iterations += 1
            if no_change_iterations >= 8:
                print(f"   ✅ No new content after {no_change_iterations} iterations")
                break
        else:
            no_change_iterations = 0
        
        # Check if we've reached expected count
        if current_count >= expected_count * 0.95:
            print(f"   ✅ Reached target count: {current_count}")
            break
        
        last_count = current_count
        total_iterations += 1
    
    # Final wait
    time.sleep(3)
    
    final_count = driver.execute_script(scroll_script, dialog)
    print(f"   Final count: {final_count} users visible")
    
    return final_count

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

def get_followers_advanced(driver, username):
    """Get followers with advanced scrolling."""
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
                time.sleep(5)  # Longer wait for dialog
                break
    except Exception as e:
        print(f"❌ Error: {e}")
        return []
    
    # Find dialog and scroll - try multiple times
    dialog = None
    for attempt in range(5):
        try:
            dialog = driver.find_element(By.CSS_SELECTOR, "div[role='dialog']")
            print(f"   Found dialog on attempt {attempt + 1}")
            break
        except:
            print(f"   Waiting for dialog... attempt {attempt + 1}")
            time.sleep(2)
    
    if dialog:
        try:
            visible_count = advanced_scroll_strategy(driver, dialog, 1230)
        except Exception as e:
            print(f"❌ Scroll error: {e}")
    else:
        print("❌ Could not find dialog")
    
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

def get_following_advanced(driver, username):
    """Get following with advanced scrolling."""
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
                time.sleep(5)  # Longer wait for dialog
                break
    except Exception as e:
        print(f"❌ Error: {e}")
        return []
    
    # Find dialog and scroll - try multiple times
    dialog = None
    for attempt in range(5):
        try:
            dialog = driver.find_element(By.CSS_SELECTOR, "div[role='dialog']")
            print(f"   Found dialog on attempt {attempt + 1}")
            break
        except:
            print(f"   Waiting for dialog... attempt {attempt + 1}")
            time.sleep(2)
    
    if dialog:
        try:
            visible_count = advanced_scroll_strategy(driver, dialog, 602)
        except Exception as e:
            print(f"❌ Scroll error: {e}")
    else:
        print("❌ Could not find dialog")
    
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
    print("Advanced Scrolling Method")
    print("="*60)
    print("\nUsing advanced techniques:")
    print("  • Scroll to specific elements")
    print("  • Mutation observer for new content")
    print("  • Element-based scrolling")
    print("  • Network activity detection")
    print("="*60)
    
    driver = setup_driver()
    if not driver:
        return 1
    
    try:
        # Collect followers
        followers = get_followers_advanced(driver, target_username)
        
        # Collect following
        following = get_following_advanced(driver, target_username)
        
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
