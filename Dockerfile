FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml mcp_server.py README.md LICENSE ./

RUN pip install --no-cache-dir .

# Point at the live Social Intel API by default. Overridable at run time.
ENV SOCIAL_INTEL_API_URL=https://socialintel.dev

# MCP servers speak JSON-RPC over stdio by default. Glama introspects by
# running the container and calling `tools/list` — `python mcp_server.py`
# boots FastMCP on stdin/stdout with no extra flags needed.
CMD ["python", "mcp_server.py"]
