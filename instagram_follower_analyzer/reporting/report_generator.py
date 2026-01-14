"""
Report generation module for Instagram follower analysis.

This module provides the ReportGenerator class for creating formatted reports
of Instagram follower analysis results in multiple formats.
"""

import json
import csv
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from ..models.analysis import AnalysisResult
from ..models.user import InstagramUser


class ReportGenerator:
    """
    Generates formatted reports from Instagram follower analysis results.
    
    This class provides methods to generate reports in multiple formats including
    console output, JSON files, and CSV files. It handles formatting, statistics
    calculation, and file output operations.
    """

    def __init__(self, output_directory: str = "./reports"):
        """
        Initialize the ReportGenerator.
        
        Args:
            output_directory (str): Directory path for saving report files
        """
        self.output_directory = Path(output_directory)
        self.output_directory.mkdir(parents=True, exist_ok=True)

    def generate_console_report(self, result: AnalysisResult) -> None:
        """
        Generate and display a formatted console report.
        
        Args:
            result (AnalysisResult): The analysis result to report on
        """
        # Generate updated statistics
        stats = result.generate_summary_statistics()
        
        print("\n" + "="*60)
        print(f"INSTAGRAM FOLLOWER ANALYSIS REPORT")
        print("="*60)
        print(f"Target Account: @{result.target_username}")
        print(f"Analysis Date: {result.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        print("-"*60)
        
        # Summary statistics
        print(f"Total Following: {stats['total_following']:,}")
        print(f"Total Followers: {stats['total_followers']:,}")
        print(f"Follow Ratio: {stats['follow_ratio']}")
        print("-"*60)
        
        # Non-reciprocal followers section
        non_reciprocal_count = stats['non_reciprocal_followers']
        print(f"Non-Reciprocal Followers: {non_reciprocal_count:,} ({stats['non_reciprocal_percentage']}%)")
        
        if non_reciprocal_count == 0:
            print("\n🎉 Great news! All the accounts you follow are following you back!")
        else:
            print(f"Reciprocal Followers: {stats['reciprocal_followers']:,} ({stats['reciprocal_percentage']}%)")
            print("\nAccounts you follow who don't follow you back:")
            print("-"*60)
            
            # Display non-reciprocal followers
            for i, user in enumerate(result.non_reciprocal_followers, 1):
                verified_indicator = " ✓" if user.is_verified else ""
                private_indicator = " 🔒" if user.is_private else ""
                follower_info = f" ({user.follower_count:,} followers)" if user.follower_count else ""
                
                print(f"{i:3d}. {user.display_name} (@{user.username}){verified_indicator}{private_indicator}{follower_info}")
        
        print("="*60)
        
        # Additional insights
        if result.non_reciprocal_followers:
            verified_count = len(result.get_verified_non_reciprocal_followers())
            private_count = len(result.get_private_non_reciprocal_followers())
            high_follower_count = len(result.get_high_follower_non_reciprocal_followers())
            
            print("INSIGHTS:")
            if verified_count > 0:
                print(f"• {verified_count} verified accounts don't follow you back")
            if private_count > 0:
                print(f"• {private_count} private accounts don't follow you back")
            if high_follower_count > 0:
                print(f"• {high_follower_count} accounts with 10K+ followers don't follow you back")
            print("="*60)

    def generate_json_report(self, result: AnalysisResult, filename: Optional[str] = None) -> str:
        """
        Generate a JSON report file.
        
        Args:
            result (AnalysisResult): The analysis result to report on
            filename (Optional[str]): Custom filename, auto-generated if None
            
        Returns:
            str: Path to the generated JSON file
        """
        if filename is None:
            timestamp = result.timestamp.strftime("%Y%m%d_%H%M%S")
            filename = f"instagram_analysis_{result.target_username}_{timestamp}.json"
        
        filepath = self.output_directory / filename
        
        # Generate comprehensive data for JSON export
        report_data = {
            "metadata": {
                "target_username": result.target_username,
                "analysis_timestamp": result.timestamp.isoformat(),
                "generated_timestamp": datetime.now().isoformat(),
                "report_version": "1.0"
            },
            "statistics": result.generate_summary_statistics(),
            "following_list": [self._user_to_dict(user) for user in result.following_list],
            "followers_list": [self._user_to_dict(user) for user in result.followers_list],
            "non_reciprocal_followers": [self._user_to_dict(user) for user in result.non_reciprocal_followers],
            "insights": {
                "verified_non_reciprocal": [self._user_to_dict(user) for user in result.get_verified_non_reciprocal_followers()],
                "private_non_reciprocal": [self._user_to_dict(user) for user in result.get_private_non_reciprocal_followers()],
                "high_follower_non_reciprocal": [self._user_to_dict(user) for user in result.get_high_follower_non_reciprocal_followers()]
            }
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
        
        return str(filepath)

    def generate_csv_report(self, result: AnalysisResult, filename: Optional[str] = None) -> str:
        """
        Generate a CSV report file.
        
        Args:
            result (AnalysisResult): The analysis result to report on
            filename (Optional[str]): Custom filename, auto-generated if None
            
        Returns:
            str: Path to the generated CSV file
        """
        if filename is None:
            timestamp = result.timestamp.strftime("%Y%m%d_%H%M%S")
            filename = f"instagram_analysis_{result.target_username}_{timestamp}.csv"
        
        filepath = self.output_directory / filename
        
        # CSV will contain the non-reciprocal followers list
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow([
                'Username',
                'Display Name',
                'User ID',
                'Profile URL',
                'Is Verified',
                'Is Private',
                'Follower Count',
                'Following Count'
            ])
            
            # Write non-reciprocal followers data
            for user in result.non_reciprocal_followers:
                writer.writerow([
                    user.username,
                    user.display_name,
                    user.user_id or '',
                    user.profile_url,
                    user.is_verified,
                    user.is_private,
                    str(user.follower_count) if user.follower_count is not None else '',
                    str(user.following_count) if user.following_count is not None else ''
                ])
        
        return str(filepath)

    def generate_summary_statistics(self, result: AnalysisResult) -> Dict[str, Any]:
        """
        Generate comprehensive summary statistics for the analysis.
        
        Args:
            result (AnalysisResult): The analysis result to generate statistics for
            
        Returns:
            Dict[str, Any]: Dictionary containing various statistics
        """
        return result.generate_summary_statistics()

    def _user_to_dict(self, user: InstagramUser) -> Dict[str, Any]:
        """
        Convert an InstagramUser to a dictionary for serialization.
        
        Args:
            user (InstagramUser): The user to convert
            
        Returns:
            Dict[str, Any]: Dictionary representation of the user
        """
        return {
            'username': user.username,
            'display_name': user.display_name,
            'user_id': user.user_id,
            'profile_url': user.profile_url,
            'is_verified': user.is_verified,
            'is_private': user.is_private,
            'follower_count': user.follower_count,
            'following_count': user.following_count
        }

    def generate_all_reports(self, result: AnalysisResult, base_filename: Optional[str] = None) -> Dict[str, str]:
        """
        Generate reports in all supported formats.
        
        Args:
            result (AnalysisResult): The analysis result to report on
            base_filename (Optional[str]): Base filename for generated files
            
        Returns:
            Dict[str, str]: Dictionary mapping format names to file paths
        """
        # Generate console report
        self.generate_console_report(result)
        
        # Generate file reports
        if base_filename:
            json_filename = f"{base_filename}.json"
            csv_filename = f"{base_filename}.csv"
        else:
            json_filename = None
            csv_filename = None
        
        json_path = self.generate_json_report(result, json_filename)
        csv_path = self.generate_csv_report(result, csv_filename)
        
        return {
            'json': json_path,
            'csv': csv_path
        }