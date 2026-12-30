"""MCP server for OpenDataLoader PDF."""

import sys

if sys.platform != "linux":
    raise ImportError("OpenDataLoader PDF MCP requires Linux")
