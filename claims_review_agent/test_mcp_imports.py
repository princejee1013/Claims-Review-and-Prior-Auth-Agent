#!/usr/bin/env python
"""Test MCP imports to find correct paths"""
import sys

print("Testing MCP imports...")

# Test 1: Check if StdioClientTransport exists in different locations
try:
    from mcp.client.stdio import StdioClientTransport
    print("✓ Found: from mcp.client.stdio import StdioClientTransport")
except ImportError as e:
    print(f"✗ Failed: from mcp.client.stdio: {e}")

try:
    from mcp.client.types import StdioClientTransport  
    print("✓ Found: from mcp.client.types import StdioClientTransport")
except ImportError as e:
    print(f"✗ Failed: from mcp.client.types: {e}")

try:
    from mcp.types import StdioClientTransport
    print("✓ Found: from mcp.types import StdioClientTransport")
except ImportError as e:
    print(f"✗ Failed: from mcp.types: {e}")

# Test 2: Check what's actually in stdio
try:
    import mcp.client.stdio as stdio_module
    print("\nAvailable in mcp.client.stdio:", [x for x in dir(stdio_module) if not x.startswith('_')][:15])
except Exception as e:
    print(f"Error checking mcp.client.stdio: {e}")

# Test 3: Check FastMCP
try:
    from mcp.server.fastmcp import FastMCP
    print("✓ Found: from mcp.server.fastmcp import FastMCP")
except ImportError as e:
    print(f"✗ Failed: from mcp.server.fastmcp: {e}")

# Test 4: Check ClientSession
try:
    from mcp import ClientSession
    print("✓ Found: from mcp import ClientSession")
except ImportError as e:
    print(f"✗ Failed: from mcp: {e}")
    
try:
    from mcp.client import ClientSession
    print("✓ Found: from mcp.client import ClientSession")
except ImportError as e:
    print(f"✗ Failed: from mcp.client: {e}")

print("\nMCP version info:")
try:
    import mcp
    if hasattr(mcp, '__version__'):
        print(f"MCP version: {mcp.__version__}")
    else:
        print("MCP version: not available")
except Exception as e:
    print(f"Error: {e}")
