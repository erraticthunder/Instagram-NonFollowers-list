"""Command-line interface for Instagram Follower Analyzer."""

import sys
import argparse
import getpass
from pathlib import Path
from typing import Optional

from .config.settings import load_configuration
from .utils.logging import configure_logging, get_logger
from .data_collector import DataCollector
from .models.exceptions import (
    InstagramAnalyzerError,
    AuthenticationError,
    AccountNotFoundError,
    PrivateAccountError,
    RateLimitError,
    CaptchaError,
    NetworkError
)


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        prog="instagram-analyzer",
        description="Analyze Instagram followers to find non-reciprocal relationships",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  instagram-analyzer --username myusername
  instagram-analyzer --username myusername --output json
  instagram-analyzer --config my_config.yaml --username myusername
  
Legal Notice:
  This tool is for personal use only. Use responsibly and in accordance
  with Instagram's terms of service. Only analyze your own account.
        """
    )
    
    parser.add_argument(
        "--username",
        type=str,
        help="Instagram username to analyze (your own account)"
    )
    
    parser.add_argument(
        "--config",
        type=str,
        help="Path to configuration file (YAML format)"
    )
    
    parser.add_argument(
        "--output",
        choices=["console", "json", "csv", "all"],
        default="console",
        help="Output format for results (default: console)"
    )
    
    parser.add_argument(
        "--output-dir",
        type=str,
        default="./reports",
        help="Directory to save output files (default: ./reports)"
    )
    
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in headless mode (no GUI)"
    )
    
    parser.add_argument(
        "--delay",
        type=float,
        default=2.0,
        help="Delay between requests in seconds (default: 2.0)"
    )
    
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="Instagram Follower Analyzer 1.0.0"
    )
    
    return parser


def validate_arguments(args: argparse.Namespace) -> bool:
    """Validate command-line arguments."""
    if not args.username:
        print("Error: Username is required. Use --username to specify your Instagram username.")
        return False
    
    if args.config and not Path(args.config).exists():
        print(f"Error: Configuration file not found: {args.config}")
        return False
    
    return True


def main() -> int:
    """Main CLI entry point."""
    parser = create_parser()
    args = parser.parse_args()
    
    if not validate_arguments(args):
        return 1
    
    data_collector = None
    
    try:
        # Load configuration
        config = load_configuration(args.config)
        
        # Override config with command-line arguments
        if args.output:
            config.output.format = args.output
        if args.output_dir:
            config.output.directory = args.output_dir
        if args.headless:
            config.browser.headless = True
        if args.delay:
            config.scraping.delay_between_requests = args.delay
        if args.verbose:
            config.logging.level = "DEBUG"
        
        # Configure logging
        configure_logging(config.logging)
        logger = get_logger()
        
        logger.info("Instagram Follower Analyzer starting...")
        logger.info(f"Target username: {args.username}")
        logger.info(f"Output format: {config.output.format}")
        logger.info(f"Output directory: {config.output.directory}")
        
        # Initialize DataCollector
        data_collector = DataCollector(config)
        
        # Set up progress callback for user feedback
        def progress_callback(message: str, progress: int):
            print(f"[{progress:3d}%] {message}")
        
        data_collector.set_progress_callback(progress_callback)
        
        # Get authentication credentials
        print("\nInstagram Authentication Required")
        print("Note: Your credentials are used only for authentication and are not stored.")
        
        auth_username = input("Instagram username or email: ").strip()
        if not auth_username:
            print("Error: Username is required for authentication.")
            return 1
        
        auth_password = getpass.getpass("Instagram password: ")
        if not auth_password:
            print("Error: Password is required for authentication.")
            return 1
        
        print(f"\nStarting analysis for @{args.username}...")
        print("This may take several minutes depending on the number of followers/following.")
        print("Press Ctrl+C to cancel at any time.\n")
        
        # Run the complete analysis
        result = data_collector.run_complete_analysis(
            target_username=args.username,
            auth_username=auth_username,
            auth_password=auth_password
        )
        
        # Display summary
        stats = result.generate_summary_statistics()
        print(f"\n✅ Analysis completed successfully!")
        print(f"📊 Summary:")
        print(f"   • Following: {stats['total_following']}")
        print(f"   • Followers: {stats['total_followers']}")
        print(f"   • Non-reciprocal followers: {stats['non_reciprocal_followers']}")
        print(f"   • Reciprocal percentage: {stats.get('reciprocal_percentage', 0):.1f}%")
        
        if config.output.format != "console":
            print(f"\n📁 Reports saved to: {config.output.directory}")
        
        logger.info("Analysis completed successfully")
        return 0
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Operation cancelled by user.")
        if data_collector:
            print("Cleaning up resources...")
            data_collector.cleanup()
        return 130
        
    except AuthenticationError as e:
        print(f"\n❌ Authentication failed: {e.message}")
        print("Please check your username and password and try again.")
        logger.error(f"Authentication error: {e}")
        return 1
        
    except AccountNotFoundError as e:
        print(f"\n❌ Account not found: {e.message}")
        print("Please verify the target username is correct.")
        logger.error(f"Account not found: {e}")
        return 1
        
    except PrivateAccountError as e:
        print(f"\n❌ Private account: {e.message}")
        print("This tool can only analyze public accounts or your own account.")
        logger.error(f"Private account error: {e}")
        return 1
        
    except RateLimitError as e:
        print(f"\n❌ Rate limit exceeded: {e.message}")
        print("Instagram has temporarily limited requests. Please try again later.")
        logger.error(f"Rate limit error: {e}")
        return 1
        
    except CaptchaError as e:
        print(f"\n❌ Captcha challenge: {e.message}")
        print("Instagram requires manual verification. Please try again later.")
        logger.error(f"Captcha error: {e}")
        return 1
        
    except NetworkError as e:
        print(f"\n❌ Network error: {e.message}")
        print("Please check your internet connection and try again.")
        logger.error(f"Network error: {e}")
        return 1
        
    except InstagramAnalyzerError as e:
        print(f"\n❌ Analysis error: {e.message}")
        if e.details:
            print(f"Details: {e.details}")
        logger.error(f"Analysis error: {e}")
        return 1
        
    except Exception as e:
        print(f"\n❌ Unexpected error: {str(e)}")
        print("Please check the logs for more details.")
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return 1
        
    finally:
        # Always cleanup resources
        if data_collector:
            try:
                data_collector.cleanup()
            except Exception as cleanup_error:
                logger.warning(f"Cleanup failed: {cleanup_error}")


if __name__ == "__main__":
    sys.exit(main())