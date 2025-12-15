#!/usr/bin/env python
"""Script to fix all import issues in the project."""

import os
import re

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# Import fixes to apply
IMPORT_FIXES = [
    # config imports
    {
        "pattern": r"from config.settings import get_settings",
        "replacement": "from config.settings import get_settings"
    },
    {
        "pattern": r"from config.logging_config import DebugLogger",
        "replacement": "from config.logging_config import DebugLogger"
    },
    {
        "pattern": r"from config.logging_config import TransactionLogger",
        "replacement": "from config.logging_config import TransactionLogger"
    },
    {
        "pattern": r"from config.logging_config import AccessLogger",
        "replacement": "from config.logging_config import AccessLogger"
    },
    {
        "pattern": r"from config import \([\s\S]*?DebugLogger[\s\S]*?\)",
        "replacement": "from config.logging_config import DebugLogger, AccessLogger, TransactionLogger"
    },
    # core imports - simple
    {
        "pattern": r"from core.state import ClaimState",
        "replacement": "from core.state import ClaimState"
    },
    {
        "pattern": r"from core.constants import SystemLimits",
        "replacement": "from core.constants import SystemLimits"
    },
    {
        "pattern": r"from core.state import create_initial_state",
        "replacement": "from core.state import create_initial_state"
    },
    # security imports
    {
        "pattern": r"from security.input_guard import InputGuard",
        "replacement": "from security.input_guard import InputGuard"
    },
    {
        "pattern": r"from security import \(",
        "replacement": "from security.input_guard import ("
    },
    # services imports
    {
        "pattern": r"from services.llm_service import LLMService",
        "replacement": "from services.llm_service import LLMService"
    },
    {
        "pattern": r"from services.policy_manager import PolicyManager",
        "replacement": "from services.policy_manager import PolicyManager"
    },
    {
        "pattern": r"from services.document_preprocessor import DocumentPreprocessor",
        "replacement": "from services.document_preprocessor import DocumentPreprocessor"
    },
]

def fix_file(filepath):
    """Fix imports in a single file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Apply all fixes
        for fix in IMPORT_FIXES:
            content = re.sub(
                fix['pattern'],
                fix['replacement'],
                content,
                flags=re.MULTILINE
            )
        
        # Write if changed
        if content != original_content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✓ Fixed: {filepath}")
            return True
        
        return False
    
    except Exception as e:
        print(f"✗ Error in {filepath}: {e}")
        return False

def main():
    """Fix imports in all Python files."""
    fixed_count = 0
    total_count = 0
    
    for root, dirs, files in os.walk(PROJECT_ROOT):
        # Skip venv, __pycache__, .git, etc.
        dirs[:] = [d for d in dirs if d not in ('venv', '__pycache__', '.git', '.venv', 'env')]
        
        for file in files:
            if file.endswith('.py'):
                filepath = os.path.join(root, file)
                total_count += 1
                
                if fix_file(filepath):
                    fixed_count += 1
    
    print(f"\n✓ Fixed {fixed_count}/{total_count} files")

if __name__ == "__main__":
    main()
