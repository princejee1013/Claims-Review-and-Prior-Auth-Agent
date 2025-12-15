"""
Setup verification script for Claims Review Agent.

Run this script to verify that the environment is correctly configured
and all dependencies are properly installed.

Usage:
    python verify_setup.py
"""

import sys
from pathlib import Path


def check_python_version() -> bool:
    """Verify Python version is 3.11.x."""
    version = sys.version_info
    if version.major == 3 and version.minor == 11:
        print(f"[PASS] Python version: {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"[FAIL] Python version: {version.major}.{version.minor}.{version.micro} (expected 3.11.x)")
        return False


def check_required_packages() -> bool:
    """Verify all required packages are installed."""
    required_packages = [
        ("langgraph", "langgraph"),
        ("langchain", "langchain"),
        ("langchain_openai", "langchain-openai"),
        ("openai", "openai"),
        ("fastapi", "fastapi"),
        ("uvicorn", "uvicorn"),
        ("streamlit", "streamlit"),
        ("pydantic", "pydantic"),
        ("pydantic_settings", "pydantic-settings"),
        ("structlog", "structlog"),
        ("httpx", "httpx"),
        ("tenacity", "tenacity"),
        ("pyvis", "pyvis"),
    ]
    
    all_passed = True
    for import_name, package_name in required_packages:
        try:
            module = __import__(import_name)
            version = getattr(module, "__version__", "unknown")
            print(f"[PASS] {package_name}: {version}")
        except ImportError:
            print(f"[FAIL] {package_name}: not installed")
            all_passed = False
    
    return all_passed


def check_project_structure() -> bool:
    """Verify project directory structure exists."""
    required_dirs = [
        "config",
        "core",
        "security",
        "agents",
        "graph",
        "services",
        "logging_system",
        "models",
        "data/sample_claims",
        "data/policy_rules",
        "data/clinical_guidelines",
        "tests",
        "api",
        "ui",
        "output/logs",
        "output/visualizations",
        "output/decisions",
    ]
    
    all_passed = True
    for dir_path in required_dirs:
        path = Path(dir_path)
        if path.exists() and path.is_dir():
            print(f"[PASS] Directory exists: {dir_path}")
        else:
            print(f"[FAIL] Directory missing: {dir_path}")
            all_passed = False
    
    return all_passed


def check_env_file() -> bool:
    """Verify .env file exists and has required keys."""
    env_path = Path(".env")
    if not env_path.exists():
        print("[FAIL] .env file not found")
        return False
    
    required_keys = [
        "AZURE_OPENAI_API_KEY",
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_DEPLOYMENT_NAME",
    ]
    
    env_content = env_path.read_text()
    all_passed = True
    
    for key in required_keys:
        if key in env_content:
            # Check if it's not just the placeholder
            for line in env_content.split("\n"):
                if line.startswith(key):
                    value = line.split("=", 1)[1].strip() if "=" in line else ""
                    if value and not value.startswith("your-"):
                        print(f"[PASS] Environment variable set: {key}")
                    else:
                        print(f"[WARN] Environment variable not configured: {key}")
                        all_passed = False
                    break
        else:
            print(f"[FAIL] Environment variable missing: {key}")
            all_passed = False
    
    return all_passed


def check_config_module() -> bool:
    """Verify configuration module loads correctly."""
    try:
        # Add current directory to path
        sys.path.insert(0, str(Path.cwd()))
        
        from config.settings import get_settings, validate_settings_on_startup
        
        # Try to load settings (will fail if .env is not properly configured)
        try:
            settings = get_settings()
            print(f"[PASS] Configuration loaded: {settings.name} v{settings.version}")
            return True
        except Exception as e:
            print(f"[WARN] Configuration load warning: {e}")
            print("[INFO] This is expected if Azure OpenAI credentials are not yet configured")
            return True  # Not a failure, just not configured yet
            
    except ImportError as e:
        print(f"[FAIL] Configuration module import failed: {e}")
        return False


def main() -> int:
    """Run all verification checks."""
    print("=" * 60)
    print("Claims Review Agent - Setup Verification")
    print("=" * 60)
    print()
    
    checks = [
        ("Python Version", check_python_version),
        ("Required Packages", check_required_packages),
        ("Project Structure", check_project_structure),
        ("Environment File", check_env_file),
        ("Configuration Module", check_config_module),
    ]
    
    results = []
    for name, check_func in checks:
        print(f"\n--- {name} ---")
        results.append(check_func())
    
    print("\n" + "=" * 60)
    if all(results):
        print("All checks passed. Environment is ready.")
        print("=" * 60)
        return 0
    else:
        print("Some checks failed. Please review the output above.")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())