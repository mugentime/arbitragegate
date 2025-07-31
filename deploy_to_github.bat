@echo off
REM GitHub Deployment Script for Binance Arbitrage Bot (Windows)

echo 🚀 Binance Arbitrage Bot - GitHub Deployment
echo ==============================================

REM Check if git is installed
git --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Git is not installed. Please install Git first.
    pause
    exit /b 1
)

REM Get repository URL from user
echo.
set /p REPO_URL="Enter your GitHub repository URL (e.g., https://github.com/username/repo.git): "

if "%REPO_URL%"=="" (
    echo ❌ Repository URL is required!
    pause
    exit /b 1
)

REM Initialize git if not already initialized
if not exist ".git" (
    echo 📦 Initializing Git repository...
    git init
)

REM Add all files
echo 📁 Adding files to Git...
git add .

REM Create commit
echo 💾 Creating commit...
git commit -m "Deploy: Binance Flexible Loan Arbitrage Bot - Features: Real-time monitoring, automated arbitrage, manual controls, Railway ready"

REM Set main branch
git branch -M main

REM Add remote origin
echo 🔗 Adding remote repository...
git remote remove origin 2>nul
git remote add origin "%REPO_URL%"

REM Push to GitHub
echo 🚀 Pushing to GitHub...
git push -u origin main

if %errorlevel% equ 0 (
    echo.
    echo ✅ Successfully deployed to GitHub!
    echo.
    echo Next steps:
    echo 1. Go to https://railway.app
    echo 2. Sign in with your GitHub account
    echo 3. Click 'New Project' → 'Deploy from GitHub repo'
    echo 4. Select your repository
    echo 5. Add environment variables (BINANCE_API_KEY, BINANCE_API_SECRET^)
    echo 6. Deploy and access your bot!
    echo.
    echo 📖 See DEPLOYMENT.md for detailed instructions
) else (
    echo ❌ Failed to push to GitHub. Please check:
    echo - Repository URL is correct
    echo - You have write access to the repository
    echo - Your GitHub credentials are configured
)

pause