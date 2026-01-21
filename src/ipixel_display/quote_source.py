"""Quote source module for fetching inspirational quotes."""

import aiohttp
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


FALLBACK_QUOTE = {
    "content": "The only way to do great work is to love what you do.",
    "author": "Steve Jobs"
}


async def fetch_quote() -> Dict[str, str]:
    """
    Fetch a random quote from ZenQuotes.io API.
    
    Returns:
        Dict with 'content' and 'author' keys.
        Falls back to hardcoded quote on API failure.
    """
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://zenquotes.io/api/random",
                timeout=aiohttp.ClientTimeout(total=5)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    # ZenQuotes returns an array with one quote object
                    quote = data[0] if data else {}
                    logger.info("Successfully fetched quote from ZenQuotes API")
                    return {
                        "content": quote.get("q", FALLBACK_QUOTE["content"]),
                        "author": quote.get("a", FALLBACK_QUOTE["author"])
                    }
                else:
                    logger.warning(f"API returned non-200 status: {response.status}")
                    return FALLBACK_QUOTE
    except Exception as e:
        logger.error(f"Failed to fetch quote from API: {type(e).__name__}: {e}")
        return FALLBACK_QUOTE
