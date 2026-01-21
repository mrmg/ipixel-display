#!/usr/bin/env python3
"""
Command-line interface for football-data.
"""

import sys
import json
import argparse
import os
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

env_paths = [
    Path(".env"),
    Path.home() / ".env",
    Path(__file__).resolve().parents[2] / ".env",
]

for env_path in env_paths:
    if env_path.exists():
        if load_dotenv:
            load_dotenv(env_path)
        break

from .api import fetch_matches, fetch_competitions, fetch_raw_matches, get_competition_name, fetch_match_by_id
from .formatter import (
    format_matches,
    load_template_file,
    get_predefined_template,
    format_led_matches,
    format_match,
    _enhance_match,
    TEMPLATES
)

def create_parser() -> argparse.ArgumentParser:
    """Create and configure argument parser."""
    parser = argparse.ArgumentParser(
        prog='football-data',
        description='Fetch football match information with flexible output formats',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Examples:
  # Test installation (no API token needed)
  %(prog)s --test

  # JSON output
  %(prog)s --competition PL --format json

  # Predefined templates
  %(prog)s --competition PL --format simple
  %(prog)s --competition PL --format led-scoreboard

  # Custom template
  %(prog)s --competition PL --template "{{{{home_team}}}} vs {{{{away_team}}}} ({{{{status_display}}}})"

  # Template file
  %(prog)s --competition PL --template-file ~/.config/football-data/bar.tmpl

  # Filter by date
  %(prog)s --competition PL --date-from 2024-01-01 --date-to 2024-01-31

  # Limit number of results
  %(prog)s --competition PL --num 5

Available template variables:
  {{{{date}}}}              Match date (YYYY-MM-DD)
  {{{{time}}}}              Match time (HH:MM)
   {{{{home_team}}}}         Home team name
   {{{{away_team}}}}         Away team name
   {{{{home_team_short}}}}   Home team name (shortened, 14 chars)
   {{{{away_team_short}}}}   Away team name (shortened, 14 chars)
  {{{{home_team_medium}}}}  Home team name (capped at 10 chars)
  {{{{away_team_medium}}}}  Away team name (capped at 10 chars)
  {{{{home_team_long}}}}    Home team name (capped at 16 chars)
  {{{{away_team_long}}}}    Away team name (capped at 16 chars)
  {{{{home_score}}}}        Home team score
  {{{{away_score}}}}        Away team score
  {{{{home_score_2d}}}}     Home team score (2 digits, e.g., "02")
  {{{{away_score_2d}}}}     Away team score (2 digits, e.g., "01")
  {{{{score_display}}}}     Score display (e.g., "2-1")
  {{{{status}}}}            Match status (SCHEDULED, LIVE, FINISHED, etc.)
  {{{{status_display}}}}    Human-readable status
  {{{{competition}}}}       Competition name
  {{{{matchday}}}}          Match day number
  {{{{minute}}}}            Current match minute (live matches)
  {{{{minute_00}}}}         Current match minute (00:00 format)
  {{{{last_scorer}}}}       Last goal scorer name
  {{{{last_scorer_00}}}}    Last goal scorer (00ScorerName, 10 chars max)
  {{{{last_minute}}}}       Minute of last goal

Team colors (for inline markup):
  {{{{home_team_color}}}}   Home team primary color
  {{{{away_team_color}}}}   Away team primary color

Status colors (for inline markup):
  {{{{status_color}}}}      green/red/amber/white based on status

Predefined templates:
{chr(10).join(f"  {name:15} {template}" for name, template in TEMPLATES.items())}
        """
    )

    parser.add_argument(
        '--competition',
        dest='competition_id',
        type=str,
        metavar='ID',
        help='Competition ID (e.g., PL for Premier League, BL1 for Bundesliga, CL for Champions League)'
    )

    parser.add_argument(
        '--date-from',
        type=str,
        default=None,
        metavar='YYYY-MM-DD',
        help='Start date for matches'
    )

    parser.add_argument(
        '--date-to',
        type=str,
        default=None,
        metavar='YYYY-MM-DD',
        help='End date for matches'
    )

    parser.add_argument(
        '--status',
        type=str,
        default=None,
        choices=['SCHEDULED', 'LIVE', 'IN_PLAY', 'PAUSED', 'FINISHED', 'POSTPONED', 'SUSPENDED', 'CANCELLED'],
        help='Filter matches by status'
    )

    parser.add_argument(
        '--num',
        type=int,
        default=10,
        metavar='N',
        help='Number of matches to fetch (default: 10)'
    )

    # Output format options
    format_group = parser.add_mutually_exclusive_group()

    format_group.add_argument(
        '--format',
        type=str,
        default='simple',
        choices=['json', 'raw'] + sorted(TEMPLATES.keys()),
        help='Output format (default: simple). Use "raw" for unprocessed API response.'
    )

    format_group.add_argument(
        '--template',
        type=str,
        metavar='TEMPLATE',
        help='Custom template string with {{variable}} placeholders'
    )

    format_group.add_argument(
        '--template-file',
        type=str,
        metavar='PATH',
        help='Path to template file'
    )

    parser.add_argument(
        '--quiet',
        action='store_true',
        help='Suppress error messages (only output data or exit code)'
    )

    parser.add_argument(
        '--force-refresh',
        action='store_true',
        help='Bypass cache and fetch fresh data'
    )

    parser.add_argument(
        '--test',
        action='store_true',
        help='Test package functionality and API connectivity'
    )

    parser.add_argument(
        '--test-api',
        action='store_true',
        help='Test API token by fetching competitions'
    )

    parser.add_argument(
        '--match-id',
        type=int,
        help='Fetch and display a specific match by ID'
    )

    parser.add_argument(
        '--interactive',
        action='store_true',
        help='Interactive mode: pick league, then match, then display on LED'
    )

    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 0.1.0'
    )

    return parser

def main(argv: Optional[list] = None) -> int:
    """
    Main entry point for CLI.

    Args:
        argv: Command-line arguments (defaults to sys.argv)

    Returns:
        Exit code (0 for success, 1 for error)
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    # Handle test modes
    if args.test_api:
        print("🔍 Testing API connectivity...")
        competitions = fetch_competitions()
        if competitions is None:
            print("❌ API test failed - check your token and internet connection")
            return 1

        print("✅ API connection successful!")
        print(f"✅ Token is valid - found {len(competitions)} competitions")

        # Show a few competitions
        print("\n📋 Available competitions (first 5):")
        for comp in competitions[:5]:
            code = comp.get('code', 'N/A')
            name = comp.get('name', 'Unknown')
            area = comp.get('area', {}).get('name', 'Unknown')
            print(f"  {code:6} - {name} ({area})")

        print("\n💡 Your token works! Now try:")
        print("   football-data --competition PL --format led-scoreboard --num 1")
        return 0

    elif args.test:
        # Test basic functionality without API call
        print("✅ football-data package loaded successfully!")
        print("✅ CLI arguments parsed correctly!")
        print("✅ Template system ready!")

        # Show available competitions from sample data
        sample_competitions = [
            {"code": "PL", "name": "Premier League", "area": {"name": "England"}},
            {"code": "BL1", "name": "Bundesliga", "area": {"name": "Germany"}},
            {"code": "SA", "name": "Serie A", "area": {"name": "Italy"}},
            {"code": "PD", "name": "Primera Division", "area": {"name": "Spain"}},
            {"code": "FL1", "name": "Ligue 1", "area": {"name": "France"}},
            {"code": "CL", "name": "UEFA Champions League", "area": {"name": "Europe"}},
        ]

        print(f"\n📋 Sample competitions (from {len(sample_competitions)} available):")
        for comp in sample_competitions:
            code = comp.get('code', 'N/A')
            name = comp.get('name', 'Unknown')
            area = comp.get('area', {}).get('name', 'Unknown')
            print(f"  {code:6} - {name} ({area})")

        # Test the scoreboard template with sample data
        print("\n🎯 Testing led-scoreboard template:")
        sample_match = {
            "home_team": "Manchester United FC",
            "away_team": "Tottenham Hotspur",
            "home_score": 2,
            "away_score": 1,
            "minute": 67,
            "last_scorer": "João Pedro Gonçalves",
            "status": "IN_PLAY"
        }

        from .formatter import format_match
        result = format_match(sample_match, TEMPLATES["led-scoreboard"])
        print("Sample output:")
        print(result)

        print("\n💡 To test with real data:")
        print("   1. Test your token: football-data --test-api")
        print("   2. Get real matches: football-data --competition PL --format led-scoreboard --num 1")

        return 0

    if args.match_id:
        from .api import fetch_match_by_id
        match_data = fetch_match_by_id(args.match_id)
        if not match_data:
            print("Error: Failed to fetch match", file=sys.stderr)
            return 1
        
        enhanced = _enhance_match(match_data)
        formatted = format_matches([enhanced], TEMPLATES["led-scoreboard"])
        print(formatted)
        return 0

    elif args.interactive:
        from .interactive import run_interactive
        run_interactive()
        return 0

    if not args.competition_id:
        print("Error: --competition is required unless using --test, --test-api, or --interactive", file=sys.stderr)
        return 1

    # Fetch data
    if args.format == 'raw':
        # Raw API response
        data = fetch_raw_matches(
            args.competition_id.upper()
        )

        if data is None:
            if not args.quiet:
                print("Error: Failed to fetch data from API", file=sys.stderr)
            return 1

        print(json.dumps(data, indent=2))
        return 0

    else:
        matches = fetch_matches(
            args.competition_id.upper(),
            num_matches=args.num,
            date_from=args.date_from,
            date_to=args.date_to,
            status=args.status,
            force_refresh=args.force_refresh
        )

        if matches is None or len(matches) == 0:
            if not args.quiet:
                if matches is None:
                    print("Error: Failed to fetch data from API", file=sys.stderr)
                else:
                    print("Error: No matches found", file=sys.stderr)
            return 1

        if args.format == 'json':
            print(json.dumps(matches, indent=2))
        elif args.format.startswith('led-'):
            # LED display formats
            if args.format == 'led-matches':
                output = format_led_matches(matches, max_matches=args.num)
            else:
                # Use predefined template
                template = get_predefined_template(args.format)
                if template:
                    output = format_matches(matches, template)
                else:
                    output = format_matches(matches, TEMPLATES['led-compact'])
            print(output)
        elif args.template:
            output = format_matches(matches, args.template)
            print(output)
        elif args.template_file:
            try:
                template = load_template_file(args.template_file)
                output = format_matches(matches, template)
                print(output)
            except FileNotFoundError:
                if not args.quiet:
                    print(f"Error: Template file not found: {args.template_file}", file=sys.stderr)
                return 1
            except IOError as e:
                if not args.quiet:
                    print(f"Error: Failed to read template file: {e}", file=sys.stderr)
                return 1
        else:
            template = get_predefined_template(args.format)
            if template is None:
                if not args.quiet:
                    print(f"Error: Unknown format: {args.format}", file=sys.stderr)
                return 1
            output = format_matches(matches, template)
            print(output)
        return 0

if __name__ == '__main__':
    sys.exit(main())