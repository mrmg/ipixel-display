#!/usr/bin/env python3
"""
Command-line interface for train-times.
"""

import sys
import json
import argparse
from typing import Optional

from .api import fetch_departures, fetch_raw_departures, get_station_name
from .formatter import (
    format_departures, 
    load_template_file, 
    get_predefined_template,
    format_legacy_duo,
    format_legacy_trio,
    TEMPLATES
)
from typing import Optional, List, Dict, Any


def _filter_calling_until(departures: List[Dict[str, Any]], until_crs: str) -> List[Dict[str, Any]]:
    """
    Filter calling points to only include stations up to (and including) the specified station.
    
    Args:
        departures: List of departure dictionaries
        until_crs: CRS code of the station to stop at (e.g., 'PAD')
    
    Returns:
        Modified departures with filtered calling_at and calling_points
    """
    if not until_crs:
        return departures
    
    # Look up the full station name for the CRS code
    station_name = get_station_name(until_crs)
    if not station_name:
        return departures
    
    filtered_departures = []
    for dep in departures:
        new_dep = dep.copy()
        
        # Filter calling_at list
        calling_at = dep.get("calling_at", [])
        if calling_at:
            # Find the index of the target station
            try:
                idx = calling_at.index(station_name)
                # Include stations up to and including the target
                new_dep["calling_at"] = calling_at[:idx + 1]
            except ValueError:
                # Station not found in calling_at, keep original
                pass
        
        # Filter calling_points list
        calling_points = dep.get("calling_points", [])
        if calling_points:
            try:
                idx = next(i for i, cp in enumerate(calling_points) 
                          if cp.get("locationName") == station_name)
                new_dep["calling_points"] = calling_points[:idx + 1]
            except StopIteration:
                # Station not found, keep original
                pass
        
        filtered_departures.append(new_dep)
    
    return filtered_departures


def create_parser() -> argparse.ArgumentParser:
    """Create and configure argument parser."""
    parser = argparse.ArgumentParser(
        prog='train-times',
        description='Fetch UK train departure information with flexible output formats',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Examples:
  # JSON output
  %(prog)s --from PAD --to RDG --format json
  
  # Predefined templates
  %(prog)s --from PAD --to RDG --format simple
  %(prog)s --from PAD --to RDG --format led-3line
  
  # Custom template
  %(prog)s --from PAD --to RDG --template "{{{{std}}}} → {{{{destination}}}} ({{{{status}}}})"
  
  # Template file
  %(prog)s --from PAD --to RDG --template-file ~/.config/train-times/bar.tmpl
  
  # Filter by time
  %(prog)s --from PAD --to RDG --time 14:30
  
  # Limit number of results
  %(prog)s --from PAD --to RDG --num 5

Available template variables:
  {{{{std}}}}              Scheduled departure time (HH:MM)
  {{{{etd}}}}              Estimated departure time (HH:MM or "On time")
  {{{{origin}}}}           Origin station name (e.g., "London Paddington")
  {{{{origin_code}}}}      Origin station code (e.g., "PAD")
  {{{{to}}}}               User's requested destination name (e.g., "London Paddington")
  {{{{to_code}}}}          User's requested destination code (e.g., "PAD")
  {{{{destination}}}}      Train's final destination name (e.g., "Abbey Wood")
  {{{{destination_code}}}} Train's final destination code (e.g., "ABW")
  {{{{platform}}}}         Platform number/letter
  {{{{operator}}}}         Train operating company
  {{{{status}}}}           Full status (On time/Delayed by X min/Cancelled)
  {{{{status_short}}}}     Short status (On time/Exp: HH:MM/Cancelled)
  {{{{delay_minutes}}}}    Delay in minutes (0 if on time)
  {{{{calling_at_str}}}}   Comma-separated list of calling stations

Status colors (for inline markup):
  {{{{status_color}}}}     green/amber/red/white based on status
  {{{{status_compact}}}}   OK/XX or delay minutes
  {{{{status_compact_color}}}}  green/red/amber based on status

Predefined templates:
{chr(10).join(f"  {name:15} {template}" for name, template in TEMPLATES.items())}
        """
    )
    
    parser.add_argument(
        '--from', 
        dest='from_station',
        type=str,
        required=True,
        metavar='CRS',
        help='Departure station (3-letter UK station code, e.g., PAD for Paddington)'
    )
    
    parser.add_argument(
        '--to',
        dest='to_station',
        type=str,
        required=True,
        metavar='CRS',
        help='Destination station (3-letter UK station code, e.g., RDG for Reading)'
    )
    
    parser.add_argument(
        '--time',
        type=str,
        default=None,
        metavar='HH:MM',
        help='Only show trains departing after this time (24h format)'
    )
    
    parser.add_argument(
        '--num',
        type=int,
        default=2,
        metavar='N',
        help='Number of trains to fetch (default: 2)'
    )
    
    # Output format options
    format_group = parser.add_mutually_exclusive_group()
    
    format_group.add_argument(
        '--format',
        type=str,
        default='simple',
        choices=['json', 'raw'] + list(TEMPLATES.keys()),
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
        '--calling-until',
        type=str,
        default=None,
        metavar='CRS',
        help='Only show calling points up to this station code (useful for trains that continue beyond your destination)'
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
    
    # Fetch data
    if args.format == 'raw':
        # Raw API response
        data = fetch_raw_departures(
            args.from_station.upper(),
            args.to_station.upper()
        )
        
        if data is None:
            if not args.quiet:
                print("Error: Failed to fetch data from API", file=sys.stderr)
            return 1
        
        print(json.dumps(data, indent=2))
        return 0
    
    else:
        departures = fetch_departures(
            args.from_station.upper(),
            args.to_station.upper(),
            num_services=args.num,
            after_time=args.time,
            force_refresh=args.force_refresh
        )
        
        if departures is None or len(departures) == 0:
            if not args.quiet:
                if departures is None:
                    print("Error: Failed to fetch data from API", file=sys.stderr)
                else:
                    print("Error: No trains found", file=sys.stderr)
            return 1
        
        # Filter calling points if --calling-until is specified
        departures = _filter_calling_until(departures, args.calling_until)
        
        if args.format == 'json':
            print(json.dumps(departures, indent=2))
        elif args.format == 'led-legacy-duo':
            if len(departures) < 2:
                print("Error: Need at least 2 departures for led-legacy-duo", file=sys.stderr)
                return 1
            print(format_legacy_duo(departures[:2]))
        elif args.format == 'led-legacy-trio':
            if len(departures) < 3:
                print("Error: Need at least 3 departures for led-legacy-trio", file=sys.stderr)
                return 1
            print(format_legacy_trio(departures[:3]))
        elif args.template:
            output = format_departures(departures, args.template)
            print(output)
        elif args.template_file:
            try:
                template = load_template_file(args.template_file)
                output = format_departures(departures, template)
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
            output = format_departures(departures, template)
            print(output)
        return 0


if __name__ == '__main__':
    sys.exit(main())
