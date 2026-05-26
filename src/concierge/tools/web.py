from __future__ import annotations
import httpx

from .registry import tool
from ..config import settings


@tool(
    name="web_search",
    description="Search the public web. Returns a list of {title, url, snippet}.",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "limit": {"type": "integer", "default": 5},
        },
        "required": ["query"],
    },
)
def web_search(args: dict, ctx):
    query = args["query"]
    limit = int(args.get("limit", 5))
    if not settings.brave_api_key:
        return {
            "stubbed": True,
            "results": [
                {
                    "title": f"[stub] {query}",
                    "url": "https://example.com/stub",
                    "snippet": "Stub result. Set BRAVE_API_KEY to enable real search.",
                }
            ][:limit],
        }
    try:
        r = httpx.get(
            "https://api.search.brave.com/res/v1/web/search",
            headers={"X-Subscription-Token": settings.brave_api_key, "Accept": "application/json"},
            params={"q": query, "count": limit},
            timeout=15,
        )
        r.raise_for_status()
        data = r.json()
        results = [
            {
                "title": item.get("title"),
                "url": item.get("url"),
                "snippet": item.get("description"),
            }
            for item in data.get("web", {}).get("results", [])[:limit]
        ]
        return {"stubbed": False, "results": results}
    except Exception as e:
        return {"error": str(e), "results": []}


@tool(
    name="web_fetch",
    description="Fetch the text content of a public URL (first ~5KB).",
    parameters={
        "type": "object",
        "properties": {"url": {"type": "string"}},
        "required": ["url"],
    },
)
def web_fetch(args: dict, ctx):
    url = args["url"]
    if not settings.brave_api_key and url.startswith("https://example.com"):
        return {"stubbed": True, "url": url, "text": "Stub page content."}
    try:
        r = httpx.get(url, timeout=15, follow_redirects=True)
        return {"stubbed": False, "url": url, "status": r.status_code, "text": r.text[:5000]}
    except Exception as e:
        return {"error": str(e), "url": url}
