"""Load authentication credentials from various sources."""

import json
import os
from pathlib import Path
from typing import Optional, Dict, Any


def load_opencode_auth() -> Dict[str, Any]:
    """
    Load auth.json from OpenCode's storage directory.
    
    Returns:
        Dictionary with provider credentials, or empty dict if not found.
    """
    auth_path = Path.home() / ".local" / "share" / "opencode" / "auth.json"
    
    if not auth_path.exists():
        return {}
    
    try:
        with open(auth_path, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def get_openai_token() -> Optional[str]:
    """
    Get OpenAI API token from multiple sources.
    
    Priority order:
    1. OPENAI_ADMIN_KEY environment variable
    2. OPENAI_API_KEY environment variable  
    3. OpenCode auth.json OAuth access token
    
    Returns:
        API token string, or None if not found.
    """
    # Try environment variables first
    if token := os.getenv("OPENAI_ADMIN_KEY"):
        return token
    
    if token := os.getenv("OPENAI_API_KEY"):
        return token
    
    # Try OpenCode auth.json
    auth_data = load_opencode_auth()
    if openai_auth := auth_data.get("openai"):
        if access_token := openai_auth.get("access"):
            return access_token
    
    return None


def get_anthropic_token() -> Optional[str]:
    """
    Get Anthropic API token from multiple sources.
    
    Priority order:
    1. ANTHROPIC_API_KEY environment variable
    2. OpenCode auth.json (if Anthropic support is added)
    
    Returns:
        API token string, or None if not found.
    """
    # Try environment variable
    if token := os.getenv("ANTHROPIC_API_KEY"):
        return token
    
    # Currently, OpenCode auth.json doesn't store Anthropic credentials
    # This is a placeholder for future support
    auth_data = load_opencode_auth()
    if anthropic_auth := auth_data.get("anthropic"):
        if access_token := anthropic_auth.get("access"):
            return access_token
    
    return None


def get_github_copilot_token() -> Optional[str]:
    """
    Get GitHub Copilot token from multiple sources.
    
    Priority order:
    1. GITHUB_TOKEN environment variable
    2. OpenCode auth.json OAuth access token
    
    Returns:
        API token string, or None if not found.
    """
    # Try environment variable
    if token := os.getenv("GITHUB_TOKEN"):
        return token
    
    # Try OpenCode auth.json
    auth_data = load_opencode_auth()
    if copilot_auth := auth_data.get("github-copilot"):
        if access_token := copilot_auth.get("access"):
            return access_token
    
    return None
