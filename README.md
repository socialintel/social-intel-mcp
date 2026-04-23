# Social Intel MCP

MCP server for Instagram influencer search. Pay per request in USDC via
[x402](https://x402.org) — no API keys, no subscriptions, no accounts.

- **Live endpoint:** https://socialintel.dev/mcp
- **Main site:** https://socialintel.dev
- **Pricing:** $0.50 USDC (up to 20 results) • $0.80 (limit=50) • $1.30 (limit=100), on Base or Solana
- **Free demo:** `demo=true` returns 3 results with no payment

## What this server exposes

One tool: `search_leads`. Ten parameters, all optional.

| Param | Type | What it does |
|---|---|---|
| `query` | string | Keyword search on name/bio (e.g. `yoga`, `travel blogger`) |
| `country` | string | ISO code (`US`, `DE`, `FR`, `UK`, `IN`, `BR`) or full name (`United States`) |
| `city` | string | City filter (e.g. `Los Angeles`). Use with `country` for local targeting |
| `category` | string | Instagram business category: `Fitness`, `Beauty`, `Travel`, `Food & Beverage`, `Gaming`, `Fashion`, `Lifestyle`, `Sports`, `Education`, `Finance`, `Tech`, ... |
| `gender` | string | `male` or `female` (also accepts `man` / `woman`) |
| `min_followers` | int | Floor; `10000` for micro-influencers, `100000` for macros |
| `max_followers` | int | Ceiling; `100000` to exclude large brands |
| `limit` | int | 1–100 (default 20). Price scales with limit |
| `demo` | bool | `true` = 3 free preview results, no payment |

Each result row:

```json
{
  "username": "yoga_with_adriene",
  "full_name": "Adriene Mishler",
  "followers": 10500000,
  "category": "Fitness",
  "bio": "Yoga teacher & filmmaker from Austin TX",
  "public_email": "contact@adriene.com",
  "is_verified": true,
  "is_business": true,
  "gender": "woman"
}
```

`public_email` is populated where available (roughly half of business accounts;
lower for personal creator accounts — Instagram platform reality, not a
filter we apply).

## Install

### Claude Desktop / Cursor / any MCP-compatible client

Add to your MCP config (on macOS Claude Desktop: `~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "social-intel": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/socialintel/social-intel-mcp",
        "social-intel-mcp"
      ],
      "env": {
        "SOCIAL_INTEL_API_URL": "https://socialintel.dev"
      }
    }
  }
}
```

Restart the client. You should see `search_leads` in the tool list.

### Direct Python install (for custom agents / scripts)

```bash
pip install "git+https://github.com/socialintel/social-intel-mcp"
```

Then run as an MCP server via stdio:

```bash
SOCIAL_INTEL_API_URL=https://socialintel.dev \
  python -m social_intel_mcp
```

### Remote MCP endpoint (no install)

Connect any MCP client that speaks HTTP/SSE to:

```
https://socialintel.dev/mcp
```

## Payment flow (what actually happens)

1. Your agent calls `search_leads(category="Fitness", country="US")`.
2. This server forwards the call to `https://socialintel.dev/v1/search`.
3. The API returns HTTP 402 with `x402` payment requirements in the body.
4. If your agent/runtime has an x402 client (e.g.
   [agentcash](https://github.com/merit-systems/agentcash),
   [x402-httpx](https://pypi.org/project/x402-httpx/)), it signs a USDC
   transfer on Base or Solana and retries. The server verifies + settles
   through a facilitator and returns the results.
5. If your client doesn't speak x402, set `demo=true` to get 3 preview
   results with no payment, or follow the `one_command` hint in the 402
   response body (includes `npx agentcash@latest fetch <url>`).

See https://x402.org for the spec.

## Typical use cases

```
# Find fitness influencers in the US:
search_leads(category="Fitness", country="US", limit=20)

# Micro-influencers (10K–100K followers):
search_leads(query="yoga", min_followers=10000, max_followers=100000)

# Food creators in LA:
search_leads(city="Los Angeles", category="Food & Beverage")

# Free preview (no payment):
search_leads(category="Beauty", demo=True)
```

## Cost model

Transparent per-call pricing — no monthly minimums:

| Limit | Price (USDC) |
|---|---|
| 1–20 | $0.50 |
| 50 | $0.80 |
| 100 | $1.30 |

Formula: `$0.50 + max(0, limit − 20) × $0.01`.

## Related

- **x402 protocol:** https://x402.org
- **agentcash** (x402 CLI/SDK): https://github.com/merit-systems/agentcash
- **Base network (USDC):** https://basescan.org
- **CDP Bazaar listing:** https://agentic.market

## License

MIT — see [LICENSE](./LICENSE).

## Issues

Bug reports, feature requests, and agent integration questions welcome:
https://github.com/socialintel/social-intel-mcp/issues
