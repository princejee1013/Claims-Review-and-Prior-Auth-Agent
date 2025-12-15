"""MCP Client with proper stdio subprocess communication - blocking I/O pattern"""
import asyncio
import json
import sys
import subprocess
import threading
import time
from typing import Dict, Optional, Any
from pathlib import Path

from config.logging_config import DebugLogger

logger = DebugLogger(component="MCPClientV2", use_stderr=True)


class MCPClientV2:
    """MCP Client managing stdio-based subprocess communication with FastMCP servers"""

    def __init__(self, mcp_servers_config: Optional[Dict[str, Dict[str, Any]]] = None):
        """Initialize MCP client with server configuration"""
        self.servers = mcp_servers_config or {}
        self.initialized = False
        self.server_processes = {}  # Map of server_name -> subprocess
        self.server_locks = {}  # Per-server lock to prevent concurrent requests
        self.request_id_counter = int(time.time() * 1000)  # Unique request IDs

    def _drain_stderr(self, process: subprocess.Popen, server_name: str):
        """
        Background thread to drain stderr from server process.
        Prevents buffer overflow that can deadlock on Windows.
        """
        try:
            for line in iter(process.stderr.readline, b''):
                decoded_line = line.decode(errors='ignore').rstrip()
                if decoded_line:
                    logger.debug(f"[{server_name} STDERR] {decoded_line}")
        except Exception as e:
            logger.debug(f"[{server_name}] Stderr drain ended: {e}")

    async def initialize(self) -> bool:
        """Initialize MCP by launching server subprocesses with stdio pipes"""
        logger.debug("Initializing MCP Client V2...")
        try:
            # Launch all servers marked as "existing"
            for server_name, server_info in self.servers.items():
                if server_info.get("process") == "existing":
                    logger.debug(f"Launching {server_name}...")
                    success = await self._launch_server(server_name)
                    if success:
                        logger.info(f"[OK] Launched MCP server: {server_name}")
                    else:
                        logger.warning(f"Failed to launch {server_name}, will use fallback")
            
            self.initialized = True
            logger.info("MCP Client V2 initialized")
            return True
        except Exception as e:
            import traceback
            logger.error(f"Failed to initialize MCP Client V2: {e}")
            logger.debug(f"Traceback: {traceback.format_exc()}")
            self.initialized = False
            return False

    async def _launch_server(self, server_name: str) -> bool:
        """Launch a server subprocess with stdio pipes"""
        server_info = self.servers.get(server_name)
        if not server_info:
            logger.error(f"Server {server_name} not in configuration")
            return False
        
        try:
            script = server_info.get("script")
            if not script:
                logger.error(f"No script for {server_name}")
                return False
            
            script_path = Path(script)
            if not script_path.exists():
                logger.error(f"Script not found: {script}")
                return False
            
            logger.debug(f"Starting: {script}")
            
            # Launch subprocess with stdio pipes for MCP communication
            # Use subprocess.Popen directly for Windows compatibility
            process = subprocess.Popen(
                [sys.executable, str(script_path.absolute())],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.PIPE,
            )
            
            time.sleep(0.5)  # Give server time to start
            
            if process.returncode is not None:
                # Process crashed immediately
                stderr_output = process.stderr.read().decode('utf-8', errors='ignore')
                logger.error(f"[LAUNCH FAILED] {server_name} crashed immediately")
                logger.error(f"[STDERR] {stderr_output}")
                return False
            
            self.server_processes[server_name] = process
            logger.info(f"[LAUNCHED] {server_name} with PID {process.pid}")
            
            # Start background thread to drain stderr (prevents buffer overflow deadlock on Windows)
            stderr_thread = threading.Thread(
                target=self._drain_stderr,
                args=(process, server_name),
                daemon=True
            )
            stderr_thread.start()
            logger.debug(f"[STDERR DRAIN] Started for {server_name}")
            
            # Wait for server to start up
            await asyncio.sleep(1.5)
            
            # Check if process already died
            if process.returncode is not None:
                logger.error(f"{server_name} exited with code {process.returncode}")
                return False
            
            # Send MCP initialize handshake to complete protocol initialization
            # This must be done before any tool calls
            try:
                init_request = {
                    "jsonrpc": "2.0",
                    "id": 0,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {
                            "name": "claims-review-agent",
                            "version": "1.0.0"
                        }
                    }
                }
                
                init_json = json.dumps(init_request)
                init_message = (init_json + "\n").encode("utf-8")
                
                # Write initialize request
                await asyncio.to_thread(process.stdin.write, init_message)
                await asyncio.to_thread(process.stdin.flush)
                
                # Read initialize response - skip non-matching messages (notifications, etc)
                start_time = time.time()
                init_timeout = 5.0
                
                while time.time() - start_time < init_timeout:
                    def read_line():
                        return process.stdout.readline()
                    
                    line = await asyncio.to_thread(read_line)
                    
                    if not line:
                        logger.warning(f"{server_name} closed stdout during initialization")
                        return False
                    
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        msg = json.loads(line.decode("utf-8"))
                        # Wait for initialize response (id=0)
                        if msg.get("id") == 0:
                            if "result" in msg or "error" in msg:
                                logger.debug(f"[{server_name}] Received initialize response")
                                break
                    except json.JSONDecodeError:
                        # Skip non-JSON lines during initialization
                        continue
                
                logger.info(f"[OK] {server_name} initialization complete (PID: {process.pid})")
                return True
                
            except Exception as e:
                logger.error(f"Initialization handshake failed for {server_name}: {e}")
                return False
            
        except Exception as e:
            import traceback
            logger.error(f"Failed to launch {server_name}: {type(e).__name__}: {e}")
            logger.debug(f"Traceback: {traceback.format_exc()}")
            return False

    def is_server_healthy(self, server_name: str) -> bool:
        """Check if server subprocess is running"""
        if not self.initialized:
            return False
        
        process = self.server_processes.get(server_name)
        if not process:
            return False
        
        # Process is healthy if it's still running
        return process.returncode is None

    async def call_tool(
        self, 
        server_name: str, 
        tool_name: str, 
        **params
    ) -> Dict[str, Any]:
        """
        Call a tool on an MCP server using blocking stdio I/O (official MCP pattern).
        Per-server lock prevents concurrent requests to same server.
        """
        if not self.initialized:
            return {"success": False, "error": "MCP client not initialized"}
        
        if server_name not in self.server_processes:
            return {"success": False, "error": f"Server {server_name} not found"}
        
        process = self.server_processes[server_name]
        
        # Health check: process must exist and not have exited
        if process is None or process.returncode is not None:
            logger.error(f"Server {server_name} is not running (returncode: {process.returncode if process else 'None'})")
            return {"success": False, "error": f"Server {server_name} is not running"}
        
        # Get or create per-server lock
        if server_name not in self.server_locks:
            self.server_locks[server_name] = asyncio.Lock()
        
        # Acquire lock to prevent concurrent requests to same server (stdio not multiplexed)
        async with self.server_locks[server_name]:
            try:
                # Prepare JSON-RPC 2.0 request with unique ID
                self.request_id_counter += 1
                request_id = self.request_id_counter
                request = {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "method": "tools/call",
                    "params": {
                        "name": tool_name,
                        "arguments": params
                    }
                }
                
                # FastMCP uses newline-delimited JSON-RPC (no Content-Length headers needed)
                request_json = json.dumps(request)
                message = (request_json + "\n").encode("utf-8")
                
                logger.debug(f"Calling {tool_name} on {server_name} (request_id={request_id})")
                
                # Write JSON-RPC message (newline-delimited)
                await asyncio.to_thread(process.stdin.write, message)
                await asyncio.to_thread(process.stdin.flush)
                
                # Helper to read JSON-RPC response matching request ID
                async def read_jsonrpc_response(expected_id: int, timeout_sec=20.0):
                    """
                    Read newline-delimited JSON-RPC messages until we get
                    the response matching expected_id.
                    Skips notifications, handshakes, and capability messages.
                    """
                    start_time = time.time()
                    messages_received = 0

                    while True:
                        if time.time() - start_time > timeout_sec:
                            raise TimeoutError(f"Timeout waiting for response id={expected_id} (received {messages_received} messages)")

                        def read_line():
                            return process.stdout.readline()

                        line = await asyncio.to_thread(read_line)

                        if not line:
                            raise EOFError("Server closed stdout")

                        line = line.strip()
                        if not line:
                            continue  # ignore empty lines

                        try:
                            msg = json.loads(line.decode("utf-8"))
                            messages_received += 1
                        except json.JSONDecodeError:
                            logger.debug(f"[{server_name}] Ignoring non-JSON line: {line!r}")
                            continue

                        # Ignore notifications / handshake / capability messages
                        if msg.get("id") != expected_id:
                            logger.debug(f"[{server_name}] Skipped message (id={msg.get('id')} vs expected {expected_id}): {msg}")
                            continue

                        logger.debug(f"[{server_name}] Got matching response (id={expected_id})")
                        return msg
                
                # Read response with matching request ID
                try:
                    response = await read_jsonrpc_response(request_id, timeout_sec=20.0)
                except (TimeoutError, EOFError) as e:
                    logger.error(f"Response read error from {server_name}: {e}")
                    return {"success": False, "error": str(e)}
                
                # Extract result or error from response
                if "result" in response:
                    logger.debug(f"[OK] {tool_name} succeeded")
                    return {"success": True, "result": response.get("result")}
                elif "error" in response:
                    error_msg = response.get("error", {}).get("message", "Unknown error")
                    if isinstance(response.get("error"), str):
                        error_msg = response.get("error")
                    logger.error(f"Tool error: {error_msg}")
                    return {"success": False, "error": error_msg}
                else:
                    return {"success": True, "result": response}
                
            except Exception as e:
                logger.error(f"Error calling {tool_name} on {server_name}: {type(e).__name__}: {e}")
                return {"success": False, "error": str(e)}

    async def shutdown(self) -> None:
        """Shutdown all server processes"""
        logger.info("Shutting down MCP servers...")
        
        for server_name, process in self.server_processes.items():
            if process and process.returncode is None:
                try:
                    logger.debug(f"Terminating {server_name} (PID: {process.pid})")
                    process.terminate()
                    
                    try:
                        # Wait for process to terminate (synchronous)
                        process.wait(timeout=5.0)
                        logger.info(f"[OK] Stopped {server_name}")
                    except subprocess.TimeoutExpired:
                        logger.warning(f"Force killing {server_name}")
                        process.kill()
                        process.wait()
                except Exception as e:
                    logger.error(f"Error stopping {server_name}: {e}")
        
        logger.info("[OK] MCP servers shutdown complete")
