"""Quote source module for fetching inspirational quotes."""

import aiohttp
from typing import Dict, Optional


FALLBACK_QUOTE = {
    "content": "The only way to do great work is to love what you do.",
    "author": "Steve Jobs"
}


async def fetch_quote() -> Dict[str, str]:
    """
    Fetch a random quote from quotable.io API.
    
    Returns:
        Dict with 'content' and 'author' keys.
        Falls back to hardcoded quote on API failure.
    """
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://api.quotable.io/random",
                timeout=aiohttp.ClientTimeout(total=5)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return {
                        "content": data.get("content", FALLBACK_QUOTE["content"]),
                        "author": data.get("author", FALLBACK_QUOTE["author"])
                    }
                else:
                    return FALLBACK_QUOTE
    except Exception:
        # Any error (network, timeout, etc.) - return fallback
        return FALLBACK_QUOTE
