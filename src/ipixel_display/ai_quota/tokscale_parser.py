import json
import subprocess
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta


def run_tokscale(period: str = "today", no_spinner: bool = True) -> Dict[str, Any]:
    cmd = ["tokscale", "models", "--json", "--no-spinner"]
    
    if period == "today":
        cmd.append("--today")
    elif period == "week":
        cmd.append("--week")
    elif period == "month":
        cmd.append("--month")
    elif period.startswith("since:"):
        date_str = period.split(":", 1)[1]
        cmd.extend(["--since", date_str])
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        raise RuntimeError(f"tokscale failed: {result.stderr}")
    
    return json.loads(result.stdout)


def normalize_provider(source: str, model: str, provider: str) -> str:
    if provider == "github-copilot" and "claude" in model.lower():
        return "anthropic-via-copilot"
    elif provider == "anthropic":
        return "anthropic"
    elif provider == "github-copilot":
        return "github-copilot"
    elif provider == "openai" or "gpt" in model.lower():
        return "openai"
    elif "gemini" in model.lower():
        return "gemini"
    else:
        return "opencode"


def aggregate_by_provider(entries: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    aggregated = {}
    
    for entry in entries:
        actual_provider = normalize_provider(
            entry.get("source", ""),
            entry.get("model", ""),
            entry.get("provider", "")
        )
        
        if actual_provider not in aggregated:
            aggregated[actual_provider] = {
                "provider": actual_provider,
                "input_tokens": 0,
                "output_tokens": 0,
                "cache_read_tokens": 0,
                "cache_write_tokens": 0,
                "reasoning_tokens": 0,
                "total_tokens": 0,
                "message_count": 0,
                "cost": 0.0,
                "models": set(),
            }
        
        agg = aggregated[actual_provider]
        agg["input_tokens"] += entry.get("input", 0)
        agg["output_tokens"] += entry.get("output", 0)
        agg["cache_read_tokens"] += entry.get("cacheRead", 0)
        agg["cache_write_tokens"] += entry.get("cacheWrite", 0)
        agg["reasoning_tokens"] += entry.get("reasoning", 0)
        agg["message_count"] += entry.get("messageCount", 0)
        agg["cost"] += entry.get("cost", 0.0)
        agg["models"].add(entry.get("model", "unknown"))
    
    for agg in aggregated.values():
        agg["total_tokens"] = (
            agg["input_tokens"] + 
            agg["output_tokens"] + 
            agg["cache_read_tokens"] +
            agg["cache_write_tokens"] +
            agg["reasoning_tokens"]
        )
        agg["models"] = list(agg["models"])
    
    return aggregated


def get_usage(period: str = "today") -> Dict[str, Dict[str, Any]]:
    data = run_tokscale(period)
    entries = data.get("entries", [])
    return aggregate_by_provider(entries)
