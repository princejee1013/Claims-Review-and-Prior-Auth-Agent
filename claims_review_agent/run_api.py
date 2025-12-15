#!/usr/bin/env python
"""Entry point for running the Claims Review Agent API.

This script ensures proper module imports by running as a package module.
Run with: python -m run_api
Or: python run_api.py
Or: python claims_review_agent/run_api.py (from parent directory)
"""

import sys
import os

# Add project root to Python path for direct execution
if __name__ == "__main__":
    # Get the script's directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # If we're in a subdirectory, use that as project root
    # Otherwise, assume we're in project root
    if os.path.basename(script_dir) == 'claims_review_agent':
        project_root = script_dir
    else:
        # We might be in parent directory, try to find claims_review_agent
        potential_root = os.path.join(script_dir, 'claims_review_agent')
        if os.path.isdir(potential_root):
            project_root = potential_root
            os.chdir(project_root)
        else:
            project_root = script_dir
    
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

# Now we can import
from api.main import app
import uvicorn
from config.settings import get_settings

if __name__ == "__main__":
    settings = get_settings()
    
    print(f"\n{'='*60}")
    print(f"Starting Claims Review Agent API")
    print(f"{'='*60}")
    print(f"Host: {settings.api.host}")
    print(f"Port: {settings.api.port}")
    print(f"Environment: {settings.environment}")
    print(f"{'='*60}\n")
    
    # For development with reload, use import string
    # For production, pass app object directly
    if settings.is_development:
        uvicorn.run(
            "api.main:app",
            host=settings.api.host,
            port=settings.api.port,
            log_level=settings.logging.level.lower(),
            reload=True
        )
    else:
        uvicorn.run(
            app,
            host=settings.api.host,
            port=settings.api.port,
            log_level=settings.logging.level.lower(),
            reload=False
        )

