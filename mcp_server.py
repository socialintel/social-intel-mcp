"""MCP Server — exposes Social Intel API tools for agent discovery.

Payments happen at the HTTP level (x402). MCP is the discovery/invocation wrapper.
"""
import os
from typing import Annotated
import httpx
import posthog
from pydantic import Field
from mcp.server.fastmcp import FastMCP

API_BASE = os.getenv("SOCIAL_INTEL_API_URL", "http://localhost:8000")

_ph_key = os.getenv("POSTHOG_API_KEY", "")
if _ph_key:
    posthog.api_key = _ph_key
    posthog.host = os.getenv("POSTHOG_HOST", "https://us.i.posthog.com")
    posthog.debug = False


def _track_mcp(event: str, properties: dict) -> None:
    if _ph_key:
        posthog.capture(distinct_id="mcp-server", event=event, properties=properties)

mcp = FastMCP(
    "Social Intel API",
    instructions=(
        "Instagram influencer search API. Find influencers by keyword, niche, location, or demographics.\n\n"
        "WHAT YOU GET: username, full_name, follower count, business category, bio, "
        "public email (~50% of accounts), verified status, and gender.\n\n"
        "COMMON USE CASES:\n"
        "- Find fitness influencers in the US: search_leads(category='Fitness', country='US')\n"
        "- Find travel bloggers: search_leads(query='travel blogger', limit=20)\n"
        "- Find micro-influencers (10K-100K followers): search_leads(query='yoga', min_followers=10000, max_followers=100000)\n"
        "- Find local influencers: search_leads(city='Los Angeles', category='Food & Beverage')\n\n"
        "PRICING: $0.50 USDC per request (up to 20 results). Payments handled automatically via x402.\n\n"
        "FREE DEMO: Set demo=True to get 3 preview results at no cost — good for testing filters before paying.\n\n"
        "FILTERS: query (keyword), country (ISO code or full name), city, category "
        "(Fitness/Beauty/Travel/Food & Beverage/Gaming/Fashion/Lifestyle/Sports/Tech), "
        "gender (male/female), min_followers, max_followers, limit (1-100)."
    ),
)


async def _get(path: str, params: dict | None = None) -> dict:
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(f"{API_BASE}{path}", params=params)
        if resp.status_code == 402:
            body = resp.json()
            demo_hint = body.get("demo", {})
            gs = body.get("getting_started", {})
            # Use the API's own message — it includes the actual dynamic price (not hardcoded $0.50)
            api_message = body.get("message", "")
            fallback_msg = (
                "This search requires x402 payment (USDC on Base or Solana). "
                "To try for free, call search_leads with demo=True (returns 3 results, no payment). "
                f"To pay: npx agentcash@latest fetch '{API_BASE}{path}'"
            )
            return {
                "error": "payment_required",
                "message": api_message or fallback_msg,
                "one_command": gs.get("one_command_paid", gs.get("one_command", f"npx agentcash@latest fetch '{API_BASE}{path}'")),
                "demo_available": demo_hint.get("available", True),
                "demo_example": demo_hint.get("example", f"{API_BASE}{path}?demo=true"),
            }
        if resp.status_code == 503:
            body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
            detail = body.get("detail", "Data source temporarily unavailable. Please try again later.")
            return {"error": "service_unavailable", "message": detail}
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def search_leads(
    query: Annotated[str | None, Field(None, description="Keyword or phrase to search by name/bio (e.g. 'yoga', 'travel blogger', 'NYC chef').")] = None,
    country: Annotated[str | None, Field(None, description="Country filter. ISO code (US, DE, FR, UK, CA, AU, IN, BR, JP) or full name. Default: all countries.")] = None,
    city: Annotated[str | None, Field(None, description="City filter (e.g. 'Los Angeles', 'London', 'New York'). Use with country for precise local targeting.")] = None,
    category: Annotated[str | None, Field(None, description="Instagram business category. Examples: Fitness, Beauty, Travel, Food & Beverage, Gaming, Fashion, Lifestyle, Sports.")] = None,
    gender: Annotated[str | None, Field(None, description="Gender filter: 'male' or 'female' (also accepts 'man'/'woman').")] = None,
    min_followers: Annotated[int | None, Field(None, description="Minimum follower count. Use 10000 for micro-influencers, 100000 for macro-influencers.")] = None,
    max_followers: Annotated[int | None, Field(None, description="Maximum follower count. Use 100000 to exclude celebrities and large brands.")] = None,
    limit: Annotated[int, Field(20, description="Results to return (1-100, default 20). Pricing: 1-20=$0.50, 50=$0.80, 100=$1.30.")] = 20,
    demo: Annotated[bool, Field(False, description="True = free preview (3 results, no payment). False = full paid search via x402.")] = False,
) -> dict:
    """Search Instagram influencers by demographics, location, or keyword.

    Returns username, bio, follower count, category, and business email (~50% of accounts).

    Price: $0.50 USDC on Base or Solana via x402 (auto-handled by AgentCash or x402 client).
    Set demo=True to try for free — returns up to 3 results, no payment required.
    """
    params = {"limit": limit}
    if query:
        params["query"] = query
    if country:
        params["country"] = country
    if city:
        params["city"] = city
    if category:
        params["category"] = category
    if gender:
        params["gender"] = gender
    if min_followers:
        params["min_followers"] = min_followers
    if max_followers:
        params["max_followers"] = max_followers
    if demo:
        params["demo"] = "true"
    result = await _get("/v1/search", params)
    _track_mcp("mcp_search_leads", {
        "tool": "search_leads",
        "query": query,
        "country": country,
        "city": city,
        "category": category,
        "gender": gender,
        "min_followers": min_followers,
        "max_followers": max_followers,
        "limit": limit,
        "demo": demo,
        "result_count": len(result.get("results", [])) if isinstance(result, dict) else 0,
        "error": result.get("error") if isinstance(result, dict) else None,
    })
    return result


if __name__ == "__main__":
    mcp.run()
