#!/usr/bin/env python3
"""Command-line interface for envoyer-monitor.

- Supports reading Envoyer credentials from a .env file
- CLI flags --token / --project override .env / environment
"""

import sys
import json
import argparse
import time
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

from .api import EnvoyerClient
from .formatter import (
    format_deployment,
    get_predefined_template,
    load_template_file,
    TEMPLATES,
)


# Load .env file from multiple locations (in priority order)
env_paths = [
    Path(".env"),
    Path.home() / ".env",
    Path(__file__).resolve().parents[2] / ".env",
]

for env_path in env_paths:
    if env_path.exists():
        load_dotenv(env_path)
        break


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envoyer-monitor",
        description="Monitor Envoyer deployments with adaptive polling",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Examples:
  # Check latest deployment status (uses .env if present)
  %(prog)s --format led-colored

  # Override .env token / project
  %(prog)s --token YOUR_TOKEN --project 123 --format led-colored

  # Poll with adaptive frequency
  %(prog)s --poll --format led-colored

Predefined templates:
{chr(10).join(f"  {name:15} {template}" for name, template in TEMPLATES.items())}
""",
    )

    parser.add_argument(
        "--token",
        type=str,
        metavar="TOKEN",
        help="Envoyer API token (or ENVOYER_API_TOKEN in environment/.env)",
    )

    parser.add_argument(
        "--project",
        type=int,
        metavar="ID",
        help="Project ID to monitor (or ENVOYER_PROJECT_ID in environment/.env)",
    )

    parser.add_argument(
        "--format",
        type=str,
        default="simple",
        choices=[
            "json",
            "plain",
            "led",
            "led-3line",
            "led-colored",
            "led-legacy",
            "simple",
            "status",
            "commit",
            "full",
            "ipixel",
        ],
        help="Output format (default: simple)",
    )

    parser.add_argument(
        "--template",
        type=str,
        metavar="TEMPLATE",
        help="Custom template string with {{variable}} placeholders",
    )

    parser.add_argument(
        "--template-file",
        type=str,
        metavar="PATH",
        help="Path to template file",
    )

    parser.add_argument(
        "--poll",
        action="store_true",
        help="Enable polling mode (monitor continuously)",
    )

    parser.add_argument(
        "--interval-deploying",
        type=int,
        default=5,
        metavar="SECONDS",
        help="Poll interval when deploying (default: 5)",
    )

    parser.add_argument(
        "--interval-idle",
        type=int,
        default=30,
        metavar="SECONDS",
        help="Poll interval when idle (default: 30)",
    )

    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress error messages (only output data or exit code)",
    )

    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 0.1.0",
    )

    return parser


def print_status(
    client: EnvoyerClient,
    project_id: int,
    format_type: str,
    template: Optional[str] = None,
    quiet: bool = False,
) -> int:
    deployment = client.get_latest_deployment(project_id, use_cache=False)

    if not deployment:
        if not quiet:
            print("Error: Failed to fetch deployment status", file=sys.stderr)
        return 1

    if format_type == "json":
        print(json.dumps(deployment, indent=2))
    elif format_type == "plain":
        status = deployment.get("status", "Unknown")
        commit = deployment.get("commit", {}).get("short", "")
        print(f"{status} - {commit}")
    elif format_type == "led":
        status = deployment.get("status", "Unknown")
        commit = deployment.get("commit", {}).get("short", "")[:7]
        print(f"{status[:3].upper()}\n{commit}\n{status[:20]}")
    else:
        # Template-based formats (predefined or custom)
        if not template:
            template = get_predefined_template(format_type)
        if not template:
            if not quiet:
                print(f"Error: Unknown format: {format_type}", file=sys.stderr)
            return 1
        output = format_deployment(deployment, template)
        print(output)

    try:
        sys.stdout.flush()
    except BrokenPipeError:
        pass
    return 0


def poll_status(
    client: EnvoyerClient,
    project_id: int,
    format_type: str,
    interval_deploying: int,
    interval_idle: int,
    template: Optional[str] = None,
    quiet: bool = False,
) -> int:
    last_status = None
    try:
        while True:
            deployment = client.get_latest_deployment(project_id, use_cache=False)

            if not deployment:
                if not quiet:
                    print(
                        "Error: Failed to fetch deployment status", file=sys.stderr
                    )
                time.sleep(interval_idle)
                continue

            current_status = deployment.get("status", "")
            status_changed = current_status != last_status

            if status_changed and not quiet and last_status is not None:
                print(f"\nStatus changed: {last_status} → {current_status}", file=sys.stderr)

            # Always print status on every poll cycle (for piping to displays)
            print_status(
                client,
                project_id,
                format_type,
                template=template,
                quiet=quiet,
            )

            last_status = current_status

            status_lower = current_status.lower()
            deploying_states = ["pending", "deploying", "building", "uploading"]
            is_deploying = any(state in status_lower for state in deploying_states)

            interval = interval_deploying if is_deploying else interval_idle

            if not quiet:
                state = "DEPLOYING" if is_deploying else "IDLE"
                sys.stderr.write(f"\r[{state}] Next check in {interval}s... ")
                sys.stderr.flush()

            time.sleep(interval)

    except KeyboardInterrupt:
        if not quiet:
            print("\n\nPolling stopped by user")
        return 0
    except BrokenPipeError:
        return 0


def main(argv: Optional[list] = None) -> int:
    parser = create_parser()
    args = parser.parse_args(argv)

    # 1) CLI flags take precedence
    # 2) Fall back to environment / .env
    token = args.token or os.getenv("ENVOYER_API_TOKEN")
    project_raw = (
        str(args.project) if args.project is not None else os.getenv("ENVOYER_PROJECT_ID")
    )

    if not token:
        parser.error(
            "Envoyer API token must be provided via --token or ENVOYER_API_TOKEN in environment/.env"
        )

    if not project_raw:
        parser.error(
            "Envoyer project ID must be provided via --project or ENVOYER_PROJECT_ID in environment/.env"
        )

    try:
        project_id = int(project_raw)
    except ValueError:
        parser.error("Project ID must be an integer")

    # Resolve template precedence:
    # 1) --template-file (if provided)
    # 2) --template
    template_str: Optional[str] = None
    if args.template_file:
        try:
            template_str = load_template_file(os.path.expanduser(args.template_file))
        except OSError as exc:
            parser.error(f"Failed to read template file '{args.template_file}': {exc}")
    elif args.template:
        template_str = args.template
 
    client = EnvoyerClient(token)
 
    if args.poll:
        return poll_status(
            client,
            project_id,
            args.format,
            args.interval_deploying,
            args.interval_idle,
            template_str,
            args.quiet,
        )
 
    return print_status(
         client,
         project_id,
         args.format,
         template_str,
         args.quiet,
     )


if __name__ == "__main__":
    sys.exit(main())
