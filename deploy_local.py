#!/usr/bin/env python3
"""
Local deployment helper - Creates deployment package without Git
"""
import os
import shutil
import zipfile
from pathlib import Path

def create_deployment_package():
    """Create a deployment package with all necessary files"""
    
    # Files to include in deployment
    deployment_files = [
        'main.py',
        'app.py', 
        'bot_service.py',
        'config.py',
        'api_routes.py',
        'railway.json',
        'Procfile',
        'requirements-deploy.txt',
        'runtime.txt',
        'DEPLOYMENT.md',
        'templates/dashboard.html',
        'static/css/style.css',
        'static/js/dashboard.js',
        'static/js/chart-utils.js'
    ]
    
    # Create deployment directory
    deploy_dir = Path('deployment_package')
    if deploy_dir.exists():
        shutil.rmtree(deploy_dir)
    deploy_dir.mkdir()
    
    # Copy files
    for file_path in deployment_files:
        src = Path(file_path)
        if src.exists():
            dst = deploy_dir / file_path
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            print(f"✅ Copied: {file_path}")
        else:
            print(f"❌ Missing: {file_path}")
    
    # Create zip archive
    zip_path = 'binance_arbitrage_bot_deployment.zip'
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(deploy_dir):
            for file in files:
                file_path = Path(root) / file
                arc_path = file_path.relative_to(deploy_dir)
                zf.write(file_path, arc_path)
    
    print(f"\n🎉 Deployment package created: {zip_path}")
    print(f"📦 Total files: {len(list(deploy_dir.rglob('*')))} files")
    
    # Cleanup
    shutil.rmtree(deploy_dir)
    
    return zip_path

if __name__ == "__main__":
    create_deployment_package()