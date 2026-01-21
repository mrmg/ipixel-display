import sys
import json
import argparse
from typing import Dict, Any
from .calculator import calculate_all_quotas, calculate_quota


def format_simple(quota: Dict[str, Any]) -> str:
    provider = quota["provider_name"]
    usage = quota["usage"]
    limit = quota["limit"]
    percentage = quota["percentage"]
    quota_type = quota["quota_type"]
    
    if limit > 0:
        if quota_type == "tokens":
            usage_k = usage // 1000
            limit_k = limit // 1000
            return f"{provider}: {usage_k}K / {limit_k}K tokens ({percentage}%)"
        else:
            return f"{provider}: {usage} / {limit} {quota_type} ({percentage}%)"
    else:
        return f"{provider}: {usage} {quota_type} (no limit tracked)"


def format_detailed(quota: Dict[str, Any]) -> str:
    lines = [
        f"Provider: {quota['provider_name']}",
        f"Period: {quota['period']}",
        f"Usage: {quota['usage']} {quota['quota_type']}",
        f"Limit: {quota['limit']} {quota['quota_type']}",
        f"Percentage: {quota['percentage']}%",
        f"Status: {quota['status_color']}",
        f"Cost: ${quota['cost']}",
        f"Messages: {quota['message_count']}",
        f"Models: {', '.join(quota['models'])}",
    ]
    return "\n".join(lines)


def format_template(quota: Dict[str, Any], template: str) -> str:
    replacements = {
        "{{provider}}": quota["provider"],
        "{{provider_name}}": quota["provider_name"],
        "{{usage}}": str(quota["usage"]),
        "{{limit}}": str(quota["limit"]),
        "{{percentage}}": str(quota["percentage"]),
        "{{quota_type}}": quota["quota_type"],
        "{{status_color}}": quota["status_color"],
        "{{cost}}": str(quota["cost"]),
        "{{messages}}": str(quota["message_count"]),
        "{{tokens}}": str(quota["total_tokens"]),
    }
    
    result = template
    for placeholder, value in replacements.items():
        result = result.replace(placeholder, value)
    
    return result


def main():
    parser = argparse.ArgumentParser(
        description="AI quota tracking - parse local session data and calculate usage against limits"
    )
    parser.add_argument(
        "--provider",
        choices=["github-copilot", "anthropic", "anthropic-via-copilot", "openai", "gemini", "opencode"],
        help="Filter by provider (default: show all)",
    )
    parser.add_argument(
        "--period",
        choices=["today", "week", "month"],
        default="today",
        help="Time period (default: today)",
    )
    parser.add_argument(
        "--format",
        choices=["json", "simple", "detailed"],
        default="simple",
        help="Output format (default: simple)",
    )
    parser.add_argument(
        "--template",
        help="Custom template using {{variable}} syntax",
    )
    
    args = parser.parse_args()
    
    try:
        if args.provider:
            quotas = {args.provider: calculate_quota(args.provider, args.period)}
        else:
            quotas = calculate_all_quotas(args.period)
        
        if not quotas:
            print("No usage data found for the specified period.", file=sys.stderr)
            sys.exit(1)
        
        if args.format == "json":
            print(json.dumps(quotas, indent=2))
        elif args.template:
            for quota in quotas.values():
                print(format_template(quota, args.template))
        elif args.format == "detailed":
            for quota in quotas.values():
                print(format_detailed(quota))
                print()
        else:
            for quota in quotas.values():
                print(format_simple(quota))
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
