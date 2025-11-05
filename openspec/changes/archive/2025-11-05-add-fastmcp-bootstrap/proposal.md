# Change: Add minimal fastmcp MCP server bootstrap

## Why
We need a minimal MCP server to verify the environment (Python 3.12 + uv + fastmcp) is correctly set up and can run via stdio.

## What Changes
- Proposal only (no implementation at this stage)
- After approval, add a minimal fastmcp-based MCP server exposing a `health_check` tool that returns `{ status: "ok" }` with basic environment info
- After approval, add Python project files (pyproject.toml) for uv, and a README with run steps
- Add OpenSpec delta for a new capability `mcp-server/bootstrap`

## Impact
- Affected specs: `mcp-server`
- Affected code: `server/app.py`, `pyproject.toml`
