import json
import subprocess
from dataclasses import dataclass
from typing import Optional, List
from datetime import datetime, timezone


@dataclass
class ProviderQuota:
    provider_id: str
    display_name: str
    monthly_budget_usd: Optional[float] = None
    daily_budget_usd: Optional[float] = None
    daily_token_limit: Optional[int] = None
    quota_type: str = "cost"
    
    def calculate_daily_budget(self) -> float:
        if self.daily_budget_usd:
            return self.daily_budget_usd
        if self.monthly_budget_usd:
            return self.monthly_budget_usd / 30
        return 0.0


KNOWN_QUOTAS = {
    "anthropic": ProviderQuota(
        provider_id="anthropic",
        display_name="Claude",
        daily_budget_usd=10.0,
        quota_type="cost",
    ),
    "openai": ProviderQuota(
        provider_id="openai",
        display_name="OpenAI",
        daily_budget_usd=10.0,
        quota_type="cost",
    ),
    "google": ProviderQuota(
        provider_id="google",
        display_name="Gemini",
        daily_token_limit=1_000_000,
        quota_type="tokens",
    ),
    "github-copilot": ProviderQuota(
        provider_id="github-copilot",
        display_name="Copilot",
        daily_budget_usd=5.0,
        quota_type="cost",
    ),
    "opencode": ProviderQuota(
        provider_id="opencode",
        display_name="OpenCode",
        quota_type="cost",
    ),
}


def run_tokscale(period: str = "today") -> Optional[dict]:
    import os
    tokscale_path = os.path.expanduser("~/.bun/bin/tokscale")
    
    try:
        cmd = [tokscale_path, "--json", f"--{period}"]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=10,
            shell=False
        )
        
        if result.returncode != 0:
            return None
        
        return json.loads(result.stdout)
    except (subprocess.TimeoutExpired, subprocess.SubprocessError, json.JSONDecodeError, FileNotFoundError):
        return None


def get_provider_cost(tokscale_data: dict, provider: str, period: str = "today") -> float:
    if not tokscale_data or "entries" not in tokscale_data:
        return 0.0
    
    total = sum(
        entry.get("cost", 0.0)
        for entry in tokscale_data["entries"]
        if entry.get("provider") == provider
    )
    
    return total


def calculate_quota_percentage(provider_id: str, period: str = "today") -> Optional[float]:
    quota = KNOWN_QUOTAS.get(provider_id)
    if not quota:
        return None
    
    tokscale_data = run_tokscale(period)
    if not tokscale_data:
        return None
    
    cost = get_provider_cost(tokscale_data, provider_id, period)
    
    if period == "today":
        budget = quota.calculate_daily_budget()
    else:
        budget = quota.monthly_budget_usd or 0.0
    
    if budget == 0:
        return 0.0
    
    return (cost / budget) * 100.0


def get_all_quotas(period: str = "today") -> dict:
    tokscale_data = run_tokscale(period)
    if not tokscale_data:
        return {}
    
    result = {}
    
    for provider_id, quota in KNOWN_QUOTAS.items():
        cost = get_provider_cost(tokscale_data, provider_id, period)
        
        if period == "today":
            budget = quota.calculate_daily_budget()
        else:
            budget = quota.monthly_budget_usd or 0.0
        
        percentage = (cost / budget * 100.0) if budget and budget > 0 else 0.0
        
        result[provider_id] = {
            "name": quota.display_name,
            "cost": cost,
            "budget": budget,
            "percentage": percentage,
            "period": period
        }
    
    return result
