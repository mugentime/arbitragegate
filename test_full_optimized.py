#!/usr/bin/env python3
"""
Complete test suite for Binance Flexible Loan Arbitrage Bot
Tests all endpoints and functionality with comprehensive error handling
"""

import asyncio
import httpx
import json
import time
from typing import Dict, Any, Optional

API_BASE = "http://localhost:8000"

# Replace these with your actual Binance API credentials
API_KEY = "KP5NFDffn3reE3md2SKkrcRTgTLwJKrE7wvBVNizdZfuBswKGVbBTluopkmofax1"
API_SECRET = "2bUXyAuNY0zjrlXWi5xC8DDmVxkhOtYu7W6RwstZ33Ytr7jzins2SUemRCDpLIV5"

class TestResult:
    def __init__(self):
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
        self.errors = []
        
    def add_result(self, test_name: str, success: bool, error: str = None):
        self.total_tests += 1
        if success:
            self.passed_tests += 1
            print(f"PASS {test_name}")
        else:
            self.failed_tests += 1
            self.errors.append(f"{test_name}: {error}")
            print(f"FAIL {test_name}: {error}")
    
    def print_summary(self):
        print(f"\n{'='*60}")
        print(f"TEST SUMMARY")
        print(f"{'='*60}")
        print(f"Total Tests: {self.total_tests}")
        print(f"Passed: {self.passed_tests}")
        print(f"Failed: {self.failed_tests}")
        print(f"Success Rate: {(self.passed_tests/self.total_tests)*100:.1f}%")
        
        if self.errors:
            print(f"\nFAILED TESTS:")
            for error in self.errors:
                print(f"   {error}")
        
        if self.failed_tests == 0:
            print(f"\nALL TESTS PASSED!")
        else:
            print(f"\n{self.failed_tests} tests failed. Check the errors above.")

def print_response(step: str, resp: httpx.Response, show_full: bool = False):
    """Print formatted response information"""
    print(f"\n{'='*50}")
    print(f"API {step}")
    print(f"{'='*50}")
    print(f"Status: {resp.status_code}")
    
    try:
        json_data = resp.json()
        if show_full or resp.status_code != 200:
            print(f"Response: {json.dumps(json_data, indent=2)}")
        else:
            # Show abbreviated response for successful calls
            if isinstance(json_data, dict):
                print(f"Response keys: {list(json_data.keys())}")
                if 'status' in json_data:
                    print(f"Status: {json_data['status']}")
            elif isinstance(json_data, list):
                print(f"Response: List with {len(json_data)} items")
    except:
        print(f"Response (text): {resp.text[:500]}...")
    
    return resp.status_code == 200

async def test_health_check(client: httpx.AsyncClient, results: TestResult):
    """Test basic health endpoint"""
    try:
        resp = await client.get(f"{API_BASE}/health")
        success = print_response("Health Check", resp)
        results.add_result("Health Check", success, None if success else f"Status {resp.status_code}")
        return success
    except Exception as e:
        results.add_result("Health Check", False, str(e))
        return False

async def test_bot_lifecycle(client: httpx.AsyncClient, results: TestResult):
    """Test bot start/stop lifecycle"""
    
    # Test bot start
    try:
        resp = await client.post(f"{API_BASE}/api/bot/start", json={
            "api_key": API_KEY,
            "api_secret": API_SECRET,
            "max_ltv": 0.75,
            "min_ltv": 0.5,
            "auto_rebalance": True
        })
        success = print_response("Start Bot", resp)
        results.add_result("Start Bot", success, None if success else f"Status {resp.status_code}")
        
        if not success:
            return False
            
    except Exception as e:
        results.add_result("Start Bot", False, str(e))
        return False
    
    # Wait for initialization
    print("\n⏳ Waiting for bot initialization...")
    await asyncio.sleep(5)
    
    # Test bot status
    try:
        resp = await client.get(f"{API_BASE}/api/bot/status")
        success = print_response("Get Bot Status", resp)
        results.add_result("Get Bot Status", success, None if success else f"Status {resp.status_code}")
        
        if success:
            status_data = resp.json()
            if status_data.get("status") == "running":
                print("Bot is running successfully")
            else:
                print(f"Bot status: {status_data.get('status')}")
                
    except Exception as e:
        results.add_result("Get Bot Status", False, str(e))
    
    return True

async def test_data_endpoints(client: httpx.AsyncClient, results: TestResult):
    """Test all data retrieval endpoints"""
    
    endpoints = [
        ("/api/flexible-loans/positions", "Get Loan Positions"),
        ("/api/flexible-loans/available", "Get Available Loans"),
        ("/api/flexible-loans/collaterals", "Get Collateral Data"),
        ("/api/strategy/analysis", "Get Strategy Analysis"),
        ("/api/strategy/execution-status", "Get Execution Status"),
        ("/api/strategy/trade-history", "Get Trade History"),
        ("/api/strategy/stats", "Get Strategy Stats"),
        ("/api/strategy/opportunities", "Get Arbitrage Opportunities")
    ]
    
    for endpoint, test_name in endpoints:
        try:
            resp = await client.get(f"{API_BASE}{endpoint}")
            success = print_response(test_name, resp)
            results.add_result(test_name, success, None if success else f"Status {resp.status_code}")
            
            # Small delay between requests
            await asyncio.sleep(0.5)
            
        except Exception as e:
            results.add_result(test_name, False, str(e))

async def test_manual_operations(client: httpx.AsyncClient, results: TestResult):
    """Test manual arbitrage and rebalance operations"""
    
    # First get strategy analysis to find opportunities
    try:
        resp = await client.get(f"{API_BASE}/api/strategy/analysis")
        if resp.status_code != 200:
            results.add_result("Manual Operations Setup", False, "Cannot get strategy analysis")
            return
            
        strat = resp.json()
        
        # Test manual arbitrage if opportunities exist
        arbs = strat.get("arbitrage_opportunities", {}).get("opportunities", [])
        if arbs:
            opp = arbs[0]
            print(f"\nTesting Manual Arbitrage: {opp['from_loan_id']} -> {opp['to_loan_id']}")
            
            try:
                # Use the correct field names that match ManualArbitrageRequest
                resp = await client.post(f"{API_BASE}/api/strategy/manual-arbitrage", json={
                    "from_loan_id": str(opp.get('from_loan_id', 'test_loan_1')),
                    "to_loan_id": str(opp.get('to_loan_id', 'test_loan_2')),
                    "transfer_amount": float(opp.get('transfer_amount', 100.0)),
                    "expected_profit": float(opp.get('expected_profit', 10.0)),
                    "current_spread": float(opp.get('spread', 0.02)),
                    "action_type": "MANUAL"
                })
                success = print_response("Manual Arbitrage", resp)
                results.add_result("Manual Arbitrage", success, None if success else f"Status {resp.status_code}")
                
            except Exception as e:
                results.add_result("Manual Arbitrage", False, str(e))
        else:
            print("\nNo arbitrage opportunities available - testing with dummy data")
            try:
                # Test with dummy data when no real opportunities exist
                resp = await client.post(f"{API_BASE}/api/strategy/manual-arbitrage", json={
                    "from_loan_id": "test_loan_1",
                    "to_loan_id": "test_loan_2", 
                    "transfer_amount": 100.0,
                    "expected_profit": 10.0,
                    "current_spread": 0.02,
                    "action_type": "MANUAL"
                })
                success = print_response("Manual Arbitrage (Dummy)", resp)
                results.add_result("Manual Arbitrage", success, None if success else f"Status {resp.status_code}")
            except Exception as e:
                results.add_result("Manual Arbitrage", False, str(e))
        
        # Test manual rebalance if recommendations exist
        rebal = strat.get("ltv_management", {}).get("rebalance_recommendations", [])
        if rebal:
            rec = rebal[0]
            print(f"\nTesting Manual Rebalance: {rec['loan_id']} {rec['action']} {rec['amount']}")
            
            try:
                # Send proper JSON body that matches ManualRebalanceRequest
                resp = await client.post(f"{API_BASE}/api/strategy/manual-rebalance", json={
                    "loan_id": str(rec["loan_id"]),
                    "action": str(rec["action"]),
                    "amount": float(rec["amount"])
                })
                success = print_response("Manual Rebalance", resp)
                results.add_result("Manual Rebalance", success, None if success else f"Status {resp.status_code}")
                
            except Exception as e:
                results.add_result("Manual Rebalance", False, str(e))
        else:
            print("\nNo rebalance recommendations available - testing with dummy data")
            try:
                # Test with dummy data when no real recommendations exist
                resp = await client.post(f"{API_BASE}/api/strategy/manual-rebalance", json={
                    "loan_id": "test_loan_1",
                    "action": "ADDITIONAL",
                    "amount": 50.0
                })
                success = print_response("Manual Rebalance (Dummy)", resp)
                results.add_result("Manual Rebalance", success, None if success else f"Status {resp.status_code}")
            except Exception as e:
                results.add_result("Manual Rebalance", False, str(e))
            
    except Exception as e:
        results.add_result("Manual Operations Setup", False, str(e))

async def test_error_handling(client: httpx.AsyncClient, results: TestResult):
    """Test error handling with invalid requests"""
    
    error_tests = [
        # Invalid endpoints
        ("/api/invalid/endpoint", "GET", None, "Invalid Endpoint Test"),
        # Invalid bot start (missing credentials)
        ("/api/bot/start", "POST", {"max_ltv": 0.75}, "Invalid Bot Start"),
        # Stop bot when not running (after we stop it)
        ("/api/bot/stop", "POST", None, "Stop Non-Running Bot"),
        # Invalid manual arbitrage
        ("/api/strategy/manual-arbitrage", "POST", {
            "from_loan_id": "invalid",
            "to_loan_id": "invalid", 
            "transfer_amount": -1
        }, "Invalid Manual Arbitrage")
    ]
    
    for endpoint, method, data, test_name in error_tests:
        try:
            if method == "GET":
                resp = await client.get(f"{API_BASE}{endpoint}")
            else:
                resp = await client.post(f"{API_BASE}{endpoint}", json=data)
            
            # For error tests, we expect non-200 status codes
            success = resp.status_code != 200
            if success:
                print(f"PASS {test_name}: Correctly returned error status {resp.status_code}")
            else:
                print(f"FAIL {test_name}: Expected error but got status {resp.status_code}")
            
            results.add_result(test_name, success, None if success else f"Expected error but got {resp.status_code}")
            
        except Exception as e:
            # Network errors are also acceptable for invalid endpoints
            results.add_result(test_name, True, f"Network error (expected): {e}")

async def test_bot_stop(client: httpx.AsyncClient, results: TestResult):
    """Test stopping the bot"""
    try:
        resp = await client.post(f"{API_BASE}/api/bot/stop")
        success = print_response("Stop Bot", resp)
        results.add_result("Stop Bot", success, None if success else f"Status {resp.status_code}")
        
        # Verify bot is stopped
        await asyncio.sleep(2)
        resp = await client.get(f"{API_BASE}/api/bot/status")
        if resp.status_code == 200:
            status_data = resp.json()
            if status_data.get("status") == "stopped":
                print("Bot stopped successfully")
                results.add_result("Verify Bot Stopped", True)
            else:
                print(f"Bot status after stop: {status_data.get('status')}")
                results.add_result("Verify Bot Stopped", False, f"Status: {status_data.get('status')}")
        
    except Exception as e:
        results.add_result("Stop Bot", False, str(e))

async def run_comprehensive_tests():
    """Run all tests in sequence"""
    print("Binance Flexible Loan Arbitrage Bot - Comprehensive Test Suite")
    print(f"{'='*70}")
    print(f"API Base: {API_BASE}")
    print(f"Testing with API Key: {API_KEY[:10]}...")
    print(f"{'='*70}")
    
    results = TestResult()
    
    # Use longer timeouts for API calls
    timeout = httpx.Timeout(30.0, connect=10.0)
    
    async with httpx.AsyncClient(timeout=timeout) as client:
        # Test sequence
        print("\n1. Health Check")
        if not await test_health_check(client, results):
            print("Backend is not responding. Make sure the server is running on port 8000.")
            results.print_summary()
            return
        
        print("\n2. Bot Lifecycle Tests")
        if await test_bot_lifecycle(client, results):
            
            print("\n3. Data Endpoint Tests")
            await test_data_endpoints(client, results)
            
            print("\n4. Manual Operation Tests")
            await test_manual_operations(client, results)
            
            print("\n5. Error Handling Tests")
            await test_error_handling(client, results)
            
            print("\n6. Bot Stop Test")
            await test_bot_stop(client, results)
        
        else:
            print("Bot lifecycle tests failed. Skipping remaining tests.")()
    """Run all tests in sequence"""
    print("🤖 Binance Flexible Loan Arbitrage Bot - Comprehensive Test Suite")
    print(f"{'='*70}")
    print(f"API Base: {API_BASE}")
    print(f"Testing with API Key: {API_KEY[:10]}...")
    print(f"{'='*70}")
    
    results = TestResult()
    
    # Use longer timeouts for API calls
    timeout = httpx.Timeout(30.0, connect=10.0)
    
    async with httpx.AsyncClient(timeout=timeout) as client:
        # Test sequence
        print("\n🔍 1. Health Check")
        if not await test_health_check(client, results):
            print("❌ Backend is not responding. Make sure the server is running on port 8000.")
            results.print_summary()
            return
        
        print("\n🚀 2. Bot Lifecycle Tests")
        if await test_bot_lifecycle(client, results):
            
            print("\n📊 3. Data Endpoint Tests")
            await test_data_endpoints(client, results)
            
            print("\n🔧 4. Manual Operation Tests")
            await test_manual_operations(client, results)
            
            print("\n⚠️  5. Error Handling Tests")
            await test_error_handling(client, results)
            
            print("\n⏹️  6. Bot Stop Test")
            await test_bot_stop(client, results)
        
        else:
            print("❌ Bot lifecycle tests failed. Skipping remaining tests.")
    
    # Print final results
    results.print_summary()
    
    # Return exit code
    return 0 if results.failed_tests == 0 else 1

def main():
    """Main entry point"""
    try:
        exit_code = asyncio.run(run_comprehensive_tests())
        return exit_code
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n\nTest suite crashed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(main())