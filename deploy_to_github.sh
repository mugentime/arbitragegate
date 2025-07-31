#!/bin/bash

# GitHub Deployment Script for Binance Arbitrage Bot
# This script helps you quickly push your code to GitHub for Railway deployment

echo "🚀 Binance Arbitrage Bot - GitHub Deployment"
echo "=============================================="

# Check if git is installed
if ! command -v git &> /dev/null; then
    echo "❌ Git is not installed. Please install Git first."
    exit 1
fi

# Get repository URL from user
echo ""
read -p "Enter your GitHub repository URL (e.g., https://github.com/username/repo.git): " REPO_URL

if [ -z "$REPO_URL" ]; then
    echo "❌ Repository URL is required!"
    exit 1
fi

# Initialize git if not already initialized
if [ ! -d ".git" ]; then
    echo "📦 Initializing Git repository..."
    git init
fi

# Add all files
echo "📁 Adding files to Git..."
git add .

# Create commit
echo "💾 Creating commit..."
git commit -m "Deploy: Binance Flexible Loan Arbitrage Bot

Features:
- Real-time loan position monitoring
- Automated arbitrage detection
- Manual trading controls
- Risk management with LTV monitoring
- Professional web dashboard
- Railway deployment ready

Ready for production deployment on Railway.app"

# Set main branch
git branch -M main

# Add remote origin
echo "🔗 Adding remote repository..."
git remote remove origin 2>/dev/null || true
git remote add origin "$REPO_URL"

# Push to GitHub
echo "🚀 Pushing to GitHub..."
if git push -u origin main; then
    echo ""
    echo "✅ Successfully deployed to GitHub!"
    echo ""
    echo "Next steps:"
    echo "1. Go to https://railway.app"
    echo "2. Sign in with your GitHub account"
    echo "3. Click 'New Project' → 'Deploy from GitHub repo'"
    echo "4. Select your repository"
    echo "5. Add environment variables (BINANCE_API_KEY, BINANCE_API_SECRET)"
    echo "6. Deploy and access your bot!"
    echo ""
    echo "📖 See DEPLOYMENT.md for detailed instructions"
else
    echo "❌ Failed to push to GitHub. Please check:"
    echo "- Repository URL is correct"
    echo "- You have write access to the repository"
    echo "- Your GitHub credentials are configured"
fi