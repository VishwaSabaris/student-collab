"""Hackathon scrapers package for Student Collab platform."""

from scrapers.db_loader import load_hackathons_to_db
from scrapers.devpost_scraper import DevpostScraper
from scrapers.unstop_scraper import UnstopScraper

__all__ = ["DevpostScraper", "UnstopScraper", "load_hackathons_to_db"]
