#!/usr/bin/env python
"""Test document_parser MCP server in isolation"""
import subprocess
import json
import time
import sys
from pathlib import Path

def test_document_parser():
    """Launch document_parser and test it"""
    print("=" * 70)
    print("TESTING DOCUMENT_PARSER MCP SERVER")
    print("=" * 70)
    
    script_path = Path(__file__).parent / "mcp_integration" / "servers" / "document_parser_server.py"
    print(f"\n[INFO] Launching: {script_path}")
    
    # Start server
    process = subprocess.Popen(
        [sys.executable, str(script_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        stdin=subprocess.PIPE,
        bufsize=0  # Unbuffered binary mode
    )
    
    print(f"[OK] Server started (PID: {process.pid})")
    time.sleep(1)
    
    # Check if process is still running
    if process.poll() is not None:
        stderr = process.stderr.read()
        print(f"[ERROR] Server crashed immediately!")
        print(f"STDERR:\n{stderr}")
        return False
    
    # Test 1: extract_text
    print("\n[TEST 1] Calling extract_text...")
    
    request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "extract_text",
            "arguments": {
                "file_content": "Test patient document content",
                "filename": "test.txt"
            }
        }
    }
    
    request_json = json.dumps(request)
    framed_request = f"Content-Length: {len(request_json)}\r\n\r\n{request_json}"
    
    try:
        # Send request (as bytes)
        process.stdin.write(framed_request.encode('utf-8'))
        process.stdin.flush()
        
        # Read response headers (byte-by-byte until empty line)
        print("[DEBUG] Reading response headers...")
        headers = {}
        header_buffer = b''
        
        while True:
            byte = process.stdout.read(1)
            if not byte:
                print("[ERROR] No response from server")
                return False
            
            header_buffer += byte
            
            # Check if we have a complete line (\r\n)
            if header_buffer.endswith(b'\r\n'):
                header_line = header_buffer[:-2].decode('utf-8', errors='ignore')
                header_buffer = b''
                
                if not header_line:
                    print("[DEBUG] End of headers")
                    break
                
                if ':' in header_line:
                    key, value = header_line.split(':', 1)
                    headers[key.strip()] = value.strip()
                    print(f"[DEBUG] Header: {key.strip()} = {value.strip()}")
        
        # Get Content-Length
        if 'Content-Length' not in headers:
            print("[ERROR] No Content-Length in response")
            return False
        
        content_length = int(headers['Content-Length'])
        print(f"[DEBUG] Content-Length: {content_length}")
        
        # Read response body (exact bytes)
        response_body = process.stdout.read(content_length)
        response_text = response_body.decode('utf-8')
        
        print(f"[DEBUG] Response body: {response_text[:200]}")
        
        # Parse JSON
        response = json.loads(response_text)
        
        if "result" in response:
            print(f"[OK] extract_text succeeded")
            result = response['result']
            print(f"    - success: {result.get('success')}")
            print(f"    - filename: {result.get('filename')}")
            print(f"    - content_length: {result.get('content_length')}")
            return True
        else:
            print(f"[ERROR] Unexpected response: {response}")
            return False
            
    except Exception as e:
        print(f"[ERROR] Exception: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # Cleanup
        try:
            process.terminate()
            process.wait(timeout=5)
            print(f"\n[OK] Server terminated cleanly")
        except Exception as e:
            print(f"\n[WARNING] Error terminating server: {e}")
            process.kill()

if __name__ == "__main__":
    success = test_document_parser()
    print("\n" + "=" * 70)
    if success:
        print("[SUCCESS] document_parser test PASSED")
        print("=" * 70)
        sys.exit(0)
    else:
        print("[FAILURE] document_parser test FAILED")
        print("=" * 70)
        sys.exit(1)
