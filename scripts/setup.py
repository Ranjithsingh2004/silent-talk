"""
Setup script to help users get started quickly.

This script:
1. Creates necessary directories
2. Copies .env.example to .env if not exists
3. Checks Python version
4. Optionally creates a virtual environment
5. Installs dependencies
"""

import os
import sys
import subprocess
from pathlib import Path


def check_python_version():
    """Check if Python version is 3.10+"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print(f"❌ Python 3.10+ required. You have {version.major}.{version.minor}")
        return False
    print(f"✓ Python version: {version.major}.{version.minor}.{version.micro}")
    return True


def create_directories():
    """Create necessary directories"""
    directories = [
        "models",
        "data",
        "audio_cache",
        "logs"
    ]

    for directory in directories:
        path = Path(directory)
        path.mkdir(exist_ok=True)
        print(f"✓ Created directory: {directory}/")


def setup_env_file():
    """Copy .env.example to .env if not exists"""
    env_path = Path(".env")
    example_path = Path(".env.example")

    if env_path.exists():
        print("✓ .env file already exists")
    elif example_path.exists():
        import shutil
        shutil.copy(example_path, env_path)
        print("✓ Created .env from .env.example")
    else:
        print("⚠ .env.example not found")


def create_venv():
    """Ask user if they want to create a virtual environment"""
    response = input("\nCreate a virtual environment? (recommended) [y/N]: ").strip().lower()

    if response == 'y':
        print("\nCreating virtual environment...")
        try:
            subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
            print("✓ Virtual environment created in ./venv/")
            print("\nTo activate it:")
            if sys.platform == "win32":
                print("  venv\\Scripts\\activate")
            else:
                print("  source venv/bin/activate")
        except subprocess.CalledProcessError:
            print("❌ Failed to create virtual environment")


def install_dependencies():
    """Ask user if they want to install dependencies"""
    response = input("\nInstall dependencies from requirements.txt? [y/N]: ").strip().lower()

    if response == 'y':
        print("\nInstalling dependencies...")
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
                check=True
            )
            print("✓ Dependencies installed")
        except subprocess.CalledProcessError:
            print("❌ Failed to install dependencies")


def main():
    print("=" * 60)
    print("Lip Reading Backend - Setup Script")
    print("=" * 60)

    # Check Python version
    if not check_python_version():
        sys.exit(1)

    print("\n1. Creating directories...")
    create_directories()

    print("\n2. Setting up environment file...")
    setup_env_file()

    print("\n3. Virtual environment setup...")
    create_venv()

    print("\n4. Dependencies installation...")
    install_dependencies()

    print("\n" + "=" * 60)
    print("✅ Setup complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Activate virtual environment (if created)")
    print("2. Review and edit .env file with your settings")
    print("3. Run the server:")
    print("   uvicorn app.main:app --reload")
    print("4. Open browser to http://localhost:8000/client/index.html")
    print("\nFor more information, see README.md")


if __name__ == "__main__":
    main()
