#!/usr/bin/env python3
"""
Environment wrapper for ModelScope skill scripts.
Automatically manages virtual environment and dependencies.
"""

import os
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).parent.parent
VENV_DIR = SKILL_DIR / ".venv"
REQUIREMENTS_FILE = SKILL_DIR / "requirements.txt"


def setup_venv():
    """Create virtual environment if it doesn't exist."""
    if not VENV_DIR.exists():
        print("Creating virtual environment...")
        subprocess.run([sys.executable, "-m", "venv", str(VENV_DIR)], check=True)


def install_dependencies():
    """Install dependencies if requirements.txt has changed."""
    pip_exe = VENV_DIR / "Scripts" / "pip.exe" if sys.platform == "win32" else VENV_DIR / "bin" / "pip"

    if not pip_exe.exists():
        return

    # Always ensure dependencies are installed
    subprocess.run([str(pip_exe), "install", "-r", str(REQUIREMENTS_FILE)], check=True)


def get_python_executable():
    """Get the Python executable from the virtual environment."""
    if sys.platform == "win32":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def main():
    """Main entry point."""
    setup_venv()
    install_dependencies()

    # Get script to run
    if len(sys.argv) < 2:
        print("Usage: python run.py <script> [args...]")
        print("Available scripts:")
        print("  generate.py - Generate images from text prompts")
        sys.exit(1)

    script_name = sys.argv[1]
    script_path = SKILL_DIR / "scripts" / script_name

    if not script_path.exists():
        print(f"Error: Script not found: {script_name}")
        sys.exit(1)

    # Run the script with venv Python
    python_exe = get_python_executable()
    subprocess.run([str(python_exe), str(script_path)] + sys.argv[2:])


if __name__ == "__main__":
    main()
