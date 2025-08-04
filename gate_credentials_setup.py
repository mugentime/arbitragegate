"""
Gate.io Credentials Setup - REAL API CONNECTION
Setup your Gate.io API credentials to access your wallet
"""

import requests
import json
from datetime import datetime

def setup_gate_credentials():
    """Setup Gate.io API credentials for real wallet access"""
    print("🔑 GATE.IO API CREDENTIALS SETUP")
    print("=" * 50)
    
    print("\n📋 TO ACCESS YOUR GATE.IO WALLET, YOU NEED:")
    print("1. Gate.io API Key")
    print("2. Gate.io API Secret") 
    print("3. API permissions for wallet/spot trading")
    
    print("\n🔧 HOW TO GET API CREDENTIALS:")
    print("1. Login to Gate.io")
    print("2. Go to API Management")
    print("3. Create new API key")
    print("4. Enable 'Spot Trading' and 'Wallet' permissions")
    print("5. Copy API Key and Secret")
    
    print("\n⚠️  SECURITY NOTES:")
    print("• Never share your API credentials")
    print("• Use IP restrictions if possible")
    print("• Only enable required permissions")
    print("• Test with small amounts first")
    
    # Test the current connection status
    try:
        response = requests.get("http://localhost:5000/api/gate/status", timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                status = data.get('status', {})
                print(f"\n📊 CURRENT STATUS:")
                print(f"• Bot Running: {status.get('running', False)}")
                print(f"• API Connected: {status.get('connected', False)}")
                
                if not status.get('connected', False):
                    print(f"\n🚀 TO START THE BOT:")
                    print(f"1. Go to the Gate.io dashboard at: http://localhost:5000")
                    print(f"2. Enter your API credentials")
                    print(f"3. Click 'Start Bot'")
                    print(f"4. Then check your wallet balance")
                else:
                    print(f"\n✅ Bot is connected! You can check your wallet now.")
                    
        else:
            print(f"\n❌ Could not connect to application")
            
    except Exception as e:
        print(f"\n❌ Error checking status: {e}")
    
    print(f"\n🌐 EXAMPLE API REQUEST (after setup):")
    print(f"curl http://localhost:5000/api/gate/wallet")
    
def test_with_demo_call():
    """Test Gate.io public API to verify connectivity"""
    print(f"\n🧪 TESTING GATE.IO CONNECTIVITY:")
    
    try:
        # Test public API
        response = requests.get("https://api.gateio.ws/api/v4/spot/tickers?currency_pair=BTC_USDT", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data and len(data) > 0:
                btc_price = data[0].get('last', 'N/A')
                print(f"✅ Gate.io Public API Working")
                print(f"• Current BTC Price: ${btc_price}")
                print(f"• Connection: Success")
                
                print(f"\n🎯 NEXT STEPS:")
                print(f"• Public API works - Gate.io is accessible")
                print(f"• Now you need private API credentials for wallet access")
                print(f"• Private API requires authentication for your account")
                
                return True
            else:
                print(f"⚠️  Gate.io API returned empty data")
                return False
        else:
            print(f"❌ Gate.io API failed: HTTP {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Gate.io API test failed: {e}")
        return False

if __name__ == "__main__":
    setup_gate_credentials()
    test_with_demo_call()