"""
Check Gate.io Wallet Balance
Quick script to check current wallet balances
"""

import requests
import json
from datetime import datetime

def check_gate_wallet():
    """Check Gate.io wallet balance via API"""
    print("💰 CHECKING GATE.IO WALLET BALANCE")
    print("=" * 50)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # Check if Gate.io API is available
        response = requests.get("http://localhost:5000/api/gate/wallet", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            if data.get('success'):
                wallet_data = data.get('wallet', {})
                
                print(f"\n📊 WALLET SUMMARY:")
                print(f"• Total Balance: ${wallet_data.get('total_balance', 'N/A')}")
                print(f"• Available Balance: ${wallet_data.get('available_balance', 'N/A')}")
                print(f"• Locked Balance: ${wallet_data.get('locked_balance', 'N/A')}")
                
                # Show individual coin balances
                balances = wallet_data.get('balances', [])
                if balances:
                    print(f"\n💎 COIN BALANCES:")
                    for balance in balances:
                        if float(balance.get('available', 0)) > 0 or float(balance.get('locked', 0)) > 0:
                            coin = balance.get('currency', 'Unknown')
                            available = float(balance.get('available', 0))
                            locked = float(balance.get('locked', 0))
                            total = available + locked
                            
                            print(f"• {coin}: {total:.8f} (Available: {available:.8f}, Locked: {locked:.8f})")
                else:
                    print(f"\n📊 No specific coin balances available")
                    
            else:
                error = data.get('error', 'Unknown error')
                print(f"\n❌ Wallet check failed: {error}")
                
                if 'credentials' in error.lower() or 'key' in error.lower():
                    print(f"\n🔑 API CREDENTIALS NEEDED:")
                    print(f"• Gate.io API credentials may not be configured")
                    print(f"• Check if GATE_API_KEY and GATE_API_SECRET are set")
                    print(f"• Ensure API keys have wallet read permissions")
                
        else:
            print(f"\n❌ API request failed with status: {response.status_code}")
            print(f"Response: {response.text[:200]}...")
            
    except requests.RequestException as e:
        print(f"\n❌ Connection error: {e}")
        print(f"\n🔧 TROUBLESHOOTING:")
        print(f"• Ensure the application is running on localhost:5000")
        print(f"• Check if Gate.io API endpoints are configured")
        print(f"• Verify network connectivity")
        
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")

def check_api_status():
    """Check if Gate.io API is configured and working"""
    print(f"\n🔍 CHECKING API STATUS:")
    
    try:
        # Check Gate.io bot status
        response = requests.get("http://localhost:5000/api/gate/status", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                status = data.get('status', {})
                print(f"• Gate.io Bot: {'Running' if status.get('running') else 'Stopped'}")
                print(f"• API Connected: {'Yes' if status.get('api_connected') else 'No'}")
            else:
                print(f"• Gate.io API: Not configured")
        else:
            print(f"• Gate.io API: Service unavailable")
            
    except Exception as e:
        print(f"• Gate.io API: Error checking status")

if __name__ == "__main__":
    check_gate_wallet()
    check_api_status()