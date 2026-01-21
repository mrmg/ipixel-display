"""
train-times: UK train departure information CLI tool

A flexible command-line tool for fetching UK train departure data with
JSON output and customizable template formatting.
"""

__version__ = "0.1.0"

from .api import fetch_departures, get_station_name

__all__ = ["fetch_departures", "get_station_name", "__version__"]
