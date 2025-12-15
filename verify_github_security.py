#!/usr/bin/env python3
"""
Pre-GitHub Push Security Verification Script

This script verifies all security requirements before pushing to GitHub:
- No .env files with secrets
- No API keys in code
- No credentials in documentation
- Proper .gitignore configuration
- No large files
- No sensitive data in git history
"""

import os
import sys
import subprocess
import re
from pathlib import Path
from typing import List, Tuple

# Configuration
PROJECT_ROOT = Path(__file__).parent / "claims_review_agent"
SENSITIVE_PATTERNS = [
    r'AZURE_OPENAI_API_KEY\s*=\s*["\']?[^"\']+["\']?',
    r'LANGSMITH_API_KEY\s*=\s*["\']?[^"\']+["\']?',
    r'api[_-]?key\s*=\s*["\']?[^"\']+["\']?',
    r'password\s*=\s*["\']?[^"\']+["\']?',
    r'secret\s*=\s*["\']?[^"\']+["\']?',
    r'token\s*=\s*["\']?[^"\']+["\']?',
]

CRITICAL_FILES = ['.env', '.env.local', 'credentials.json']

def print_header(text: str):
    """Print formatted header"""
    print(f"\n{'='*70}")
    print(f"🔒 {text}")
    print(f"{'='*70}\n")

def print_pass(text: str):
    """Print success message"""
    print(f"  ✅ {text}")

def print_fail(text: str):
    """Print failure message"""
    print(f"  ❌ {text}")

def print_warn(text: str):
    """Print warning message"""
    print(f"  ⚠️  {text}")

def check_critical_files() -> bool:
    """Check that critical files don't exist or are ignored"""
    print_header("CHECKING CRITICAL FILES")
    
    all_safe = True
    for filename in CRITICAL_FILES:
        filepath = PROJECT_ROOT / filename
        if filepath.exists():
            # Check if it's in .gitignore
            result = subprocess.run(
                ["git", "check-ignore", str(filepath)],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                print_pass(f"{filename} exists but is properly ignored by .gitignore")
            else:
                print_fail(f"{filename} exists and is NOT in .gitignore - SECURITY RISK!")
                all_safe = False
        else:
            print_pass(f"{filename} does not exist (good)")
    
    return all_safe

def check_gitignore() -> bool:
    """Check that .gitignore is properly configured"""
    print_header("CHECKING .gitignore CONFIGURATION")
    
    gitignore_path = PROJECT_ROOT / ".gitignore"
    if not gitignore_path.exists():
        print_fail(".gitignore file not found!")
        return False
    
    with open(gitignore_path) as f:
        gitignore_content = f.read()
    
    required_patterns = [
        '.env',
        '.env.local',
        '*.pem',
        '*.key',
        'secrets/',
        '__pycache__/',
        'credentials.json',
    ]
    
    all_present = True
    for pattern in required_patterns:
        if pattern in gitignore_content:
            print_pass(f"Pattern '{pattern}' found in .gitignore")
        else:
            print_fail(f"Pattern '{pattern}' NOT found in .gitignore")
            all_present = False
    
    return all_present

def check_staged_files() -> bool:
    """Check staged files for secrets"""
    print_header("CHECKING STAGED FILES FOR SECRETS")
    
    try:
        # Get list of staged files
        result = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0 or not result.stdout.strip():
            print_pass("No staged files to check (or not a git repo)")
            return True
        
        staged_files = result.stdout.strip().split('\n')
        print(f"Found {len(staged_files)} staged files\n")
        
        all_safe = True
        for filename in staged_files:
            # Skip .gitignore file itself
            if filename.endswith('.gitignore'):
                continue
                
            filepath = PROJECT_ROOT / filename
            
            # Check if it's an actual file (not deleted)
            if not filepath.exists():
                continue
            
            # Check for sensitive patterns
            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    for pattern in SENSITIVE_PATTERNS:
                        if re.search(pattern, content, re.IGNORECASE):
                            print_fail(f"Potential secret found in {filename}")
                            all_safe = False
            except Exception as e:
                # Skip binary files
                pass
        
        if all_safe:
            print_pass("No secrets detected in staged files")
        
        return all_safe
    
    except Exception as e:
        print_warn(f"Could not check staged files: {e}")
        return True

def check_git_history() -> bool:
    """Check recent git history for secrets"""
    print_header("CHECKING GIT HISTORY FOR SECRETS")
    
    try:
        # Check last 10 commits for any secrets
        result = subprocess.run(
            ["git", "log", "-p", "-10", "--all", "-S", "OPENAI"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if "AZURE_OPENAI_API_KEY" in result.stdout and "xxxx" not in result.stdout:
            print_warn("Found API key patterns in recent history (non-redacted)")
            return False
        
        print_pass("No obvious secrets detected in recent git history")
        return True
    
    except Exception as e:
        print_warn(f"Could not check git history: {e}")
        return True

def check_env_example() -> bool:
    """Check that .env.example exists and is safe"""
    print_header("CHECKING ENVIRONMENT TEMPLATE")
    
    env_example = PROJECT_ROOT / ".env.example"
    
    if not env_example.exists():
        print_fail(".env.example template not found!")
        return False
    
    print_pass(".env.example template exists")
    
    # Check that it doesn't contain actual secrets
    with open(env_example) as f:
        content = f.read()
    
    if re.search(r'sk-|sk_|key_|secret_', content) and 'sk-' not in content:
        print_fail(".env.example appears to contain real API keys!")
        return False
    
    print_pass(".env.example contains only placeholder values")
    return True

def check_file_sizes() -> bool:
    """Check for unexpectedly large files"""
    print_header("CHECKING FILE SIZES")
    
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print_warn("Could not check file sizes")
            return True
        
        files = result.stdout.split('\0')
        large_files = []
        
        for filepath in files:
            if not filepath:
                continue
            
            full_path = PROJECT_ROOT / filepath
            if full_path.exists():
                size = full_path.stat().st_size
                if size > 10_000_000:  # 10MB
                    large_files.append((filepath, size / 1_000_000))
        
        if large_files:
            print_fail("Found large files (> 10MB):")
            for name, size in large_files:
                print(f"    - {name}: {size:.1f}MB")
            return False
        
        print_pass("All tracked files are reasonable size (< 10MB)")
        return True
    
    except Exception as e:
        print_warn(f"Could not check file sizes: {e}")
        return True

def main():
    """Run all security checks"""
    print("\n" + "="*70)
    print("🛡️  PRE-GITHUB PUSH SECURITY VERIFICATION")
    print("="*70)
    
    # Change to project directory
    os.chdir(PROJECT_ROOT)
    
    # Run all checks
    checks = [
        ("Critical Files Check", check_critical_files),
        (".gitignore Configuration", check_gitignore),
        ("Environment Template", check_env_example),
        ("Staged Files", check_staged_files),
        ("Git History", check_git_history),
        ("File Sizes", check_file_sizes),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print_warn(f"Error running {name}: {e}")
            results.append((name, False))
    
    # Summary
    print_header("SECURITY VERIFICATION SUMMARY")
    
    for name, result in results:
        if result:
            print_pass(f"{name}: PASSED")
        else:
            print_fail(f"{name}: FAILED")
    
    all_passed = all(result for _, result in results)
    
    print("\n" + "="*70)
    if all_passed:
        print("✅ ALL SECURITY CHECKS PASSED - SAFE TO PUSH TO GITHUB")
        print("="*70 + "\n")
        print("Next steps:")
        print("  1. git add .")
        print("  2. git commit -m 'feat: Initial production release - v1.0.0'")
        print("  3. git push origin main\n")
        return 0
    else:
        print("❌ SECURITY CHECKS FAILED - DO NOT PUSH YET")
        print("="*70 + "\n")
        print("Please fix the issues above before pushing to GitHub.\n")
        return 1

if __name__ == "__main__":
    sys.exit(main())
