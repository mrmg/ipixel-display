"""
envoyer-monitor: Envoyer deployment status monitoring tool

A flexible command-line tool for monitoring Envoyer deployments with
adaptive polling, smart caching, and customizable output formatting.
"""

__version__ = "0.1.0"

from .api import EnvoyerClient

__all__ = ["EnvoyerClient", "__version__"]
