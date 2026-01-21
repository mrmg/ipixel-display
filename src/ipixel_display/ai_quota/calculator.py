from typing import Dict, Any, Optional
from .tokscale_parser import get_usage
from .limits import get_limits, get_provider_name


def calculate_quota(provider: str, period: str = "today") -> Dict[str, Any]:
    usage_data = get_usage(period)
    provider_usage = usage_data.get(provider, {})
    
    if not provider_usage:
        return {
            "provider": provider,
            "provider_name": get_provider_name(provider),
            "period": period,
            "usage": 0,
            "limit": 0,
            "percentage": 0.0,
            "status": "no_data",
        }
    
    limits = get_limits(provider)
    total_tokens = provider_usage.get("total_tokens", 0)
    message_count = provider_usage.get("message_count", 0)
    cost = provider_usage.get("cost", 0.0)
    
    if provider == "github-copilot":
        limit = limits.get("premium_requests_monthly", 1000)
        usage = message_count
        percentage = (usage / limit * 100) if limit > 0 else 0
        quota_type = "requests"
    elif provider in ["anthropic", "anthropic-via-copilot"]:
        limit = limits.get("7d_tokens", 20_000_000)
        usage = total_tokens
        percentage = (usage / limit * 100) if limit > 0 else 0
        quota_type = "tokens"
    else:
        limit = 0
        usage = total_tokens
        percentage = 0.0
        quota_type = "tokens"
    
    if percentage < 50:
        status_color = "green"
    elif percentage < 80:
        status_color = "yellow"
    else:
        status_color = "red"
    
    return {
        "provider": provider,
        "provider_name": get_provider_name(provider),
        "period": period,
        "usage": usage,
        "limit": limit,
        "percentage": round(percentage, 2),
        "quota_type": quota_type,
        "status_color": status_color,
        "cost": round(cost, 2),
        "total_tokens": total_tokens,
        "message_count": message_count,
        "models": provider_usage.get("models", []),
    }


def calculate_all_quotas(period: str = "today") -> Dict[str, Dict[str, Any]]:
    usage_data = get_usage(period)
    quotas = {}
    
    for provider in usage_data.keys():
        quotas[provider] = calculate_quota(provider, period)
    
    return quotas
