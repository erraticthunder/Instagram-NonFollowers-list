#!/usr/bin/env python3
"""
Quick script to run Instagram follower analysis.
This script provides better progress tracking for large follower lists.
"""

import sys
import getpass
from instagram_follower_analyzer.config.settings import load_configuration
from instagram_follower_analyzer.utils.logging import configure_logging, get_logger
from instagram_follower_analyzer.data_collector import DataCollector

def main():
    print("=" * 60)
    print("Instagram Follower Analyzer")
    print("=" * 60)
    print()
    
    # Get target username
    target_username = input("Enter Instagram username to analyze: ").strip()
    if not target_username:
        print("Error: Username is required")
        return 1
    
    # Get authentication credentials
    print("\n🔐 Authentication Required")
    print("Your credentials are used only for this session and are NOT stored.")
    print()
    
    auth_username = input("Your Instagram username/email: ").strip()
    if not auth_username:
        print("Error: Username is required")
        return 1
    
    auth_password = getpass.getpass("Your Instagram password: ")
    if not auth_password:
        print("Error: Password is required")
        return 1
    
    print()
    print("=" * 60)
    print(f"Starting analysis for @{target_username}")
    print("This may take 10-20 minutes for large follower lists")
    print("Press Ctrl+C to cancel at any time")
    print("=" * 60)
    print()
    
    try:
        # Load configuration
        config = load_configuration()
        config.browser.headless = True  # Run in background
        config.scraping.delay_between_requests = 1.5  # Faster but safe
        config.logging.level = "INFO"
        
        # Configure logging
        configure_logging(config.logging)
        logger = get_logger()
        
        # Initialize DataCollector
        data_collector = DataCollector(config)
        
        # Progress tracking
        last_progress = 0
        def progress_callback(message: str, progress: int):
            nonlocal last_progress
            if progress != last_progress or progress in [0, 25, 50, 75, 100]:
                print(f"[{progress:3d}%] {message}")
                last_progress = progress
        
        data_collector.set_progress_callback(progress_callback)
        
        # Run analysis
        result = data_collector.run_complete_analysis(
            target_username=target_username,
            auth_username=auth_username,
            auth_password=auth_password
        )
        
        # Display results
        print()
        print("=" * 60)
        print("✅ Analysis Complete!")
        print("=" * 60)
        
        stats = result.generate_summary_statistics()
        print(f"\n📊 Summary for @{target_username}:")
        print(f"   • Following: {stats['total_following']}")
        print(f"   • Followers: {stats['total_followers']}")
        print(f"   • Non-reciprocal followers: {stats['non_reciprocal_followers']}")
        print(f"   • Reciprocal percentage: {stats.get('reciprocal_percentage', 0):.1f}%")
        
        # Show non-reciprocal followers
        if result.non_reciprocal_followers:
            print(f"\n👥 People you follow who don't follow you back ({len(result.non_reciprocal_followers)}):")
            print()
            
            # Show first 20
            for i, user in enumerate(result.non_reciprocal_followers[:20], 1):
                verified = "✓" if user.is_verified else " "
                private = "🔒" if user.is_private else "  "
                print(f"   {i:3d}. {private} [{verified}] @{user.username:20s} - {user.display_name}")
            
            if len(result.non_reciprocal_followers) > 20:
                print(f"\n   ... and {len(result.non_reciprocal_followers) - 20} more")
                print(f"\n   💾 Full list saved to: {config.output.directory}/")
        else:
            print("\n🎉 Everyone you follow follows you back!")
        
        print()
        print("=" * 60)
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Cancelled by user")
        if 'data_collector' in locals():
            data_collector.cleanup()
        return 130
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        print("\nCheck instagram_analyzer.log for details")
        return 1

if __name__ == "__main__":
    sys.exit(main())
