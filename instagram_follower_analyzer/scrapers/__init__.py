"""Data scraping modules for Instagram following and followers lists."""

from .following_list_scraper import FollowingListScraper
from .followers_list_scraper import FollowersListScraper

__all__ = [
    'FollowingListScraper',
    'FollowersListScraper'
]