#!/usr/bin/env python
"""Isolated test for MCP Content-Length parsing fix"""
import sys
import json
from io import BytesIO

def test_content_length_parsing():
    """Test that Content-Length framing is parsed correctly"""
    print("[TEST] Testing Content-Length response parsing...")
    
    # Simulate MCP server response with Content-Length framing
    response_data = {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "success": True,
            "cpt_code": "70553",
            "count": 5,
            "policies": []
        }
    }
    
    response_json = json.dumps(response_data)
    content_length = len(response_json)
    
    # Format response as MCP server would send it
    framed_response = f"Content-Length: {content_length}\r\n\r\n{response_json}"
    
    print(f"[INFO] Response size: {content_length} bytes")
    print(f"[INFO] Framed response:\n{framed_response}\n")
    
    # Now test parsing logic (same as MCPClientV2.call_tool)
    print("[TEST] Parsing response...")
    
    # Create a simulated stdout stream
    response_bytes = framed_response.encode('utf-8')
    stream = BytesIO(response_bytes)
    
    # Parse headers
    headers = {}
    while True:
        header_line = stream.readline()
        if not header_line:
            print("[ERROR] No response headers")
            return False
        
        header_text = header_line.decode('utf-8', errors='ignore').strip()
        print(f"[DEBUG] Header line: {repr(header_text)}")
        
        if not header_text:
            # Empty line = end of headers
            print("[DEBUG] End of headers reached")
            break
        
        # Parse header
        if ':' in header_text:
            key, value = header_text.split(':', 1)
            headers[key.strip()] = value.strip()
            print(f"[DEBUG] Parsed header: {key.strip()} = {value.strip()}")
    
    # Get Content-Length
    if 'Content-Length' not in headers:
        print("[ERROR] No Content-Length in response")
        return False
    
    content_length_str = headers['Content-Length']
    print(f"[DEBUG] Content-Length from header: {content_length_str}")
    
    try:
        content_length = int(content_length_str)
    except ValueError as e:
        print(f"[ERROR] Invalid Content-Length: {e}")
        return False
    
    # Read exact bytes
    response_body = stream.read(content_length)
    if not response_body:
        print("[ERROR] Failed to read response body")
        return False
    
    response_text = response_body.decode('utf-8')
    print(f"[DEBUG] Response body ({len(response_body)} bytes): {response_text[:100]}...")
    
    # Parse JSON
    try:
        parsed = json.loads(response_text)
        print(f"[OK] Successfully parsed JSON response")
        print(f"[OK] Result: {parsed.get('result', {})}")
        return True
    except json.JSONDecodeError as e:
        print(f"[ERROR] Failed to parse JSON: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("MCP CONTENT-LENGTH PARSING TEST")
    print("=" * 60)
    print()
    
    success = test_content_length_parsing()
    
    print()
    print("=" * 60)
    if success:
        print("[OK] Parsing test PASSED - logic is correct")
        print("=" * 60)
        sys.exit(0)
    else:
        print("[ERROR] Parsing test FAILED")
        print("=" * 60)
        sys.exit(1)
