"""
football-data: Football match information CLI tool

A flexible command-line tool for fetching football match data with
JSON output and customizable template formatting.
"""

__version__ = "0.1.0"

from .api import fetch_matches, fetch_competitions, get_competition_name

__all__ = ["fetch_matches", "fetch_competitions", "get_competition_name", "__version__"]