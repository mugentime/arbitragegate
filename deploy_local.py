#!/usr/bin/env python3
"""
Local Deployment Script for Binance Flexible Loan Arbitrage Bot
This script helps you deploy the application locally with all dependencies.
"""

import os
import sys
import subprocess
import platform

def run_command(command, description=""):
    """Run a command and handle errors"""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {command}")
    print('='*60)
    
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        if result.stdout:
            print("Output:", result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")
        if e.stdout:
            print("stdout:", e.stdout)
        if e.stderr:
            print("stderr:", e.stderr)
        return False

def check_python():
    """Check Python version"""
    version = sys.version_info
    print(f"Python version: {version.major}.{version.minor}.{version.micro}")
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8 or higher required!")
        return False
    print("✅ Python version OK")
    return True

def install_dependencies():
    """Install required dependencies"""
    dependencies = [
        "flask==2.3.3",
        "flask-cors==4.0.0", 
        "python-binance==1.0.19",
        "psutil==5.9.6",
        "gunicorn==21.2.0",
        "requests==2.31.0",
        "cryptography==41.0.7"
    ]
    
    print("\n📦 Installing dependencies...")
    for dep in dependencies:
        if not run_command(f"pip install {dep}", f"Installing {dep}"):
            print(f"❌ Failed to install {dep}")
            return False
    
    print("✅ All dependencies installed successfully!")
    return True

def setup_environment():
    """Set up environment variables"""
    print("\n🔧 Environment Setup")
    print("You can set up your Binance API credentials now or skip for demo mode.")
    
    api_key = input("Enter your Binance API Key (press Enter to skip): ").strip()
    if api_key:
        api_secret = input("Enter your Binance API Secret: ").strip()
        use_testnet = input("Use Binance Testnet? (y/n, default: n): ").strip().lower()
        
        env_vars = f"""
# Binance API Configuration
export BINANCE_API_KEY="{api_key}"
export BINANCE_API_SECRET="{api_secret}"
export USE_TESTNET="{'true' if use_testnet == 'y' else 'false'}"

# Bot Configuration
export AUTO_START_BOT="false"
export DEFAULT_MAX_LTV="0.75"
export DEFAULT_MIN_LTV="0.50"
export UPDATE_INTERVAL="60"
"""
        
        with open('.env', 'w') as f:
            f.write(env_vars)
        
        print("✅ Environment variables saved to .env file")
        print("To load them, run: source .env")
    else:
        print("⚠️  Skipping API setup - application will run in demo mode")
    
    return True

def create_startup_script():
    """Create startup scripts for different platforms"""
    
    # Unix/Linux/Mac startup script
    unix_script = """#!/bin/bash
# Binance Arbitrage Bot Startup Script

echo "Starting Binance Flexible Loan Arbitrage Bot..."

# Load environment variables if .env exists
if [ -f .env ]; then
    echo "Loading environment variables from .env"
    source .env
fi

# Start the application
echo "Starting Flask application on http://localhost:5000"
gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app
"""

    # Windows startup script
    windows_script = """@echo off
REM Binance Arbitrage Bot Startup Script

echo Starting Binance Flexible Loan Arbitrage Bot...

REM Load environment variables if .env exists
if exist .env (
    echo Loading environment variables from .env
    for /f "tokens=*" %%i in (.env) do set %%i
)

REM Start the application
echo Starting Flask application on http://localhost:5000
gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app
"""

    # Create appropriate startup script based on platform
    if platform.system() == "Windows":
        with open('start_bot.bat', 'w') as f:
            f.write(windows_script)
        print("✅ Created start_bot.bat for Windows")
    else:
        with open('start_bot.sh', 'w') as f:
            f.write(unix_script)
        os.chmod('start_bot.sh', 0o755)
        print("✅ Created start_bot.sh for Unix/Linux/Mac")

def main():
    """Main deployment function"""
    print("🚀 Binance Flexible Loan Arbitrage Bot - Local Deployment")
    print("=" * 60)
    
    # Check Python version
    if not check_python():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        print("❌ Failed to install dependencies")
        sys.exit(1)
    
    # Setup environment
    if not setup_environment():
        print("❌ Failed to setup environment")
        sys.exit(1)
    
    # Create startup script
    create_startup_script()
    
    print("\n" + "=" * 60)
    print("🎉 Deployment completed successfully!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. To start the bot:")
    if platform.system() == "Windows":
        print("   - Run: start_bot.bat")
    else:
        print("   - Run: ./start_bot.sh")
        print("   - Or: bash start_bot.sh")
    
    print("2. Open your browser and go to: http://localhost:5000")
    print("3. If you skipped API setup, the bot will run in demo mode")
    
    # Ask if user wants to start now
    start_now = input("\nWould you like to start the bot now? (y/n): ").strip().lower()
    if start_now == 'y':
        print("\nStarting the bot...")
        if platform.system() == "Windows":
            os.system("start_bot.bat")
        else:
            os.system("./start_bot.sh")

if __name__ == "__main__":
    main()