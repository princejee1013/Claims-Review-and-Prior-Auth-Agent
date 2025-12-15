#!/usr/bin/env python
"""Check for import errors in the project."""

import sys
import os
import ast
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent

def check_imports_in_file(filepath):
    """Check imports in a single file and report any that look wrong."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Parse AST to get imports
        try:
            tree = ast.parse(content)
        except SyntaxError:
            return []
        
        bad_imports = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                module = node.module
                if module in ['core', 'config', 'security', 'services', 'logging_system', 'models']:
                    # These should use specific submodules
                    names = [alias.name for alias in node.names]
                    bad_imports.append({
                        'line': node.lineno,
                        'module': module,
                        'names': names,
                        'file': filepath
                    })
        
        return bad_imports
    
    except Exception as e:
        return []

def main():
    """Check all Python files."""
    bad_imports = []
    
    for py_file in PROJECT_ROOT.rglob('*.py'):
        # Skip special directories
        if any(part in py_file.parts for part in ['__pycache__', '.git', 'venv', '.venv']):
            continue
        
        file_bad_imports = check_imports_in_file(py_file)
        bad_imports.extend(file_bad_imports)
    
    if bad_imports:
        print(f"\n{'='*80}")
        print(f"Found {len(bad_imports)} potentially bad imports:")
        print(f"{'='*80}\n")
        
        for imp in sorted(bad_imports, key=lambda x: (str(x['file']), x['line'])):
            rel_path = imp['file'].relative_to(PROJECT_ROOT)
            print(f"{rel_path}:{imp['line']}")
            print(f"  from {imp['module']} import {', '.join(imp['names'])}")
            print()
    else:
        print("\n✓ No bad imports found!\n")

if __name__ == "__main__":
    main()
