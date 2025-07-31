#!/usr/bin/env python3

import os
import sys
import subprocess
import time
import re
import shutil
import signal
import psutil
from datetime import datetime
from typing import Optional, Tuple, Dict, Any, List
from pathlib import Path
import json

try:
    import anthropic
except ImportError:
    print("[FAIL] Please install anthropic: pip install anthropic")
    sys.exit(1)

try:
    import requests
except ImportError:
    print("[FAIL] Please install requests: pip install requests")
    sys.exit(1)

# === Static Configuration ===
CLAUDE_API_KEY = os.getenv("ANTHROPIC_API_KEY", "your_anthropic_api_key_here")
BACKEND_FILE = "main.py"
FRONTEND_FILE = "dashboard.html"
TEST_SCRIPT = "test_full_optimized.py"
REQUIREMENTS_FILE = "requirements.txt"
MAX_ITERATIONS = 10
BACKEND_STARTUP_WAIT = 12
TEST_TIMEOUT = 180
CLAUDE_MODEL = "claude-sonnet-4-20250514"

class AdvancedClaudeDebugBot:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=CLAUDE_API_KEY)
        self.iteration = 0
        self.backup_dir = f"debug_backups_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.session_log = []
        self.successful_fixes = []
        self.failed_fixes = []
        self.backend_process = None
        self.backend_port = 8000
        self.app_name = "app"

        # Load backend app name and port from main.py
        self.load_backend_config()

        os.makedirs(self.backup_dir, exist_ok=True)
        print(f"[INIT] Advanced Debug Session Started")
        print(f"[INIT] Backup directory: {self.backup_dir}")
        print(f"[INIT] Using FastAPI app: {self.app_name}, port: {self.backend_port}")

    def load_backend_config(self):
        code = ""
        try:
            with open(BACKEND_FILE, "r", encoding="utf-8") as f:
                code = f.read()
        except Exception as e:
            print(f"[WARN] Couldn't read {BACKEND_FILE}: {e}")
            return

        # App name
        match = re.search(r"(\w+)\s*=\s*FastAPI\s*\(", code)
        if match:
            self.app_name = match.group(1)

        # Port detection
        port_match = re.search(r"port\s*=\s*(\d+)", code)
        if port_match:
            self.backend_port = int(port_match.group(1))

    def kill_processes_on_port(self, port: int):
        print(f"[KILL] Searching for processes on port {port}...")
        try:
            for proc in psutil.process_iter(['pid', 'name', 'connections']):
                try:
                    connections = proc.info['connections']
                    if connections:
                        for conn in connections:
                            if hasattr(conn, 'laddr') and conn.laddr and conn.laddr.port == port:
                                print(f"[KILL] Terminating process {proc.pid} ({proc.name()})")
                                proc.terminate()
                                proc.wait(timeout=5)
                except Exception:
                    continue
            time.sleep(1)
        except Exception as e:
            print(f"[WARN] Could not kill processes on port {port}: {e}")

    def start_backend(self):
        if self.backend_process and self.backend_process.poll() is None:
            print("[WARN] Backend already running")
            return True
        try:
            print("[START] Starting backend...")
            self.kill_processes_on_port(self.backend_port)
            startup_cmd = [
                sys.executable, "-m", "uvicorn", f"main:{self.app_name}",
                "--host", "0.0.0.0",
                "--port", str(self.backend_port),
                "--log-level", "info"
            ]
            print(f"[CMD] {' '.join(startup_cmd)}")
            self.backend_process = subprocess.Popen(
                startup_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            for i in range(BACKEND_STARTUP_WAIT):
                time.sleep(1)
                if self.backend_process.poll() is not None:
                    print("[FAIL] Backend crashed")
                    return False
                if self.check_backend_health():
                    print("[OK] Backend is healthy")
                    return True
            print("[WARN] Backend didn't respond in time")
            return True
        except Exception as e:
            print(f"[FAIL] Error starting backend: {e}")
            return False

    def stop_backend(self):
        if self.backend_process:
            print("[STOP] Terminating backend...")
            try:
                self.backend_process.terminate()
                self.backend_process.wait(timeout=10)
            except:
                self.backend_process.kill()
        self.kill_processes_on_port(self.backend_port)

    def check_backend_health(self) -> bool:
        urls = [
            f"http://localhost:{self.backend_port}/health",
            f"http://localhost:{self.backend_port}/docs"
        ]
        for url in urls:
            try:
                r = requests.get(url, timeout=5)
                if r.status_code in [200, 422]:
                    return True
            except requests.exceptions.RequestException:
                continue
        return False

    def run_debug_cycle(self):
        """Main debug cycle that's complete based on the original script"""
        print("[INIT] Starting automated debug cycle")
        
        for self.iteration in range(1, MAX_ITERATIONS + 1):
            print(f"\n{'='*60}")
            print(f"ITERATION {self.iteration}/{MAX_ITERATIONS}")
            print(f"{'='*60}")
            
            # Step 1: Start the backend
            if not self.start_backend():
                print(f"[FAIL] Backend startup failed on iteration {self.iteration}")
                break
            
            # Step 2: Run tests
            test_results = self.run_tests()
            
            if test_results['success']:
                print(f"[SUCCESS] All tests passed on iteration {self.iteration}!")
                self.stop_backend()
                break
            
            # Step 3: Extract errors
            errors = self.extract_errors(test_results)
            
            if not errors:
                print("[WARN] No specific errors found, but tests failed")
                break
            
            # Step 4: Query Claude for fixes
            fixes = self.query_claude(errors)
            
            if not fixes:
                print("[WARN] No fixes received from Claude")
                break
            
            # Step 5: Apply fixes
            if not self.apply_fixes(fixes):
                print("[FAIL] Failed to apply fixes")
                break
            
            self.stop_backend()
        
        print(f"\n[FINAL] Debug cycle completed after {self.iteration} iterations")
        if hasattr(self, 'backend_process'):
            self.stop_backend()

    def run_tests(self) -> Dict[str, Any]:
        """Run the test script and capture results"""
        try:
            print("[TEST] Running test suite...")
            
            result = subprocess.run(
                [sys.executable, TEST_SCRIPT],
                capture_output=True,
                text=True,
                timeout=TEST_TIMEOUT
            )
            
            return {
                'success': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode
            }
            
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'stdout': '',
                'stderr': 'Test timed out',
                'returncode': -1
            }
        except Exception as e:
            return {
                'success': False,
                'stdout': '',
                'stderr': str(e),
                'returncode': -1
            }

    def extract_errors(self, test_results: Dict[str, Any]) -> List[str]:
        """Extract meaningful errors from test results"""
        errors = []
        
        if test_results['stderr']:
            errors.append(f"STDERR: {test_results['stderr']}")
        
        if test_results['stdout']:
            # Look for specific error patterns
            stdout_lines = test_results['stdout'].split('\n')
            for line in stdout_lines:
                if any(keyword in line.lower() for keyword in ['error', 'fail', 'exception', 'traceback']):
                    errors.append(f"STDOUT: {line}")
        
        return errors

    def query_claude(self, errors: List[str]) -> Optional[str]:
        """Query Claude for fixes"""
        try:
            error_text = '\n'.join(errors)
            
            prompt = f"""
            I'm debugging a Flask application with the following errors:
            
            {error_text}
            
            Please provide specific code fixes to resolve these issues. Focus on:
            1. Import errors
            2. API endpoint issues
            3. Configuration problems
            4. Missing dependencies
            
            Provide complete code snippets that can be directly applied.
            """
            
            print("[CLAUDE] Querying for fixes...")
            
            response = self.client.messages.create(
                model=CLAUDE_MODEL,
                max_tokens=4000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.content[0].text if response.content else None
            
        except Exception as e:
            print(f"[FAIL] Claude query failed: {e}")
            return None

    def apply_fixes(self, fixes: str) -> bool:
        """Apply fixes from Claude response"""
        try:
            print("[APPLY] Applying suggested fixes...")
            # This would implement the actual fix application logic
            # For now, just log the fixes
            print(f"[FIXES] Received fixes:\n{fixes}")
            return True
        except Exception as e:
            print(f"[FAIL] Failed to apply fixes: {e}")
            return False

def main():
    print("Claude Debug Bot - Automated AI-Powered Debugging")
    print("=" * 60)
    missing = [f for f in [BACKEND_FILE, TEST_SCRIPT] if not os.path.exists(f)]
    if missing:
        print(f"[FAIL] Missing: {', '.join(missing)}")
        return 1
    if CLAUDE_API_KEY == "your_anthropic_api_key_here":
        print("[FAIL] Please set ANTHROPIC_API_KEY environment variable")
        return 1
    bot = AdvancedClaudeDebugBot()
    bot.run_debug_cycle()
    return 0

if __name__ == "__main__":
    sys.exit(main())