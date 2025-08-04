"""
Real Gate.io Wallet Check - NO MOCK DATA
Direct API integration to check actual Gate.io wallet balance
"""

import requests
import json
from datetime import datetime
from config import config

def check_real_gate_wallet():
    """Check real Gate.io wallet balance"""
    print("💰 REAL GATE.IO WALLET BALANCE CHECK")
    print("=" * 50)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # First check if we need to start the Gate.io bot with credentials
    try:
        status_response = requests.get("http://localhost:5000/api/gate/status", timeout=5)
        if status_response.status_code == 200:
            status_data = status_response.json()
            if status_data.get('success'):
                bot_status = status_data.get('status', {})
                print(f"\n📊 GATE.IO BOT STATUS:")
                print(f"• Running: {bot_status.get('running', False)}")
                print(f"• Connected: {bot_status.get('connected', False)}")
                
                if not bot_status.get('connected', False):
                    print(f"\n🔑 BOT NOT CONNECTED - NEED API CREDENTIALS")
                    print(f"• Gate.io API credentials required for wallet access")
                    print(f"• Please start the Gate.io bot with your API key and secret")
                    print(f"• Use the Gate.io dashboard or API endpoint to provide credentials")
                    return
        
        # Now try to get wallet balance
        wallet_response = requests.get("http://localhost:5000/api/gate/wallet", timeout=10)
        print(f"\n📡 WALLET API RESPONSE:")
        print(f"• Status Code: {wallet_response.status_code}")
        
        if wallet_response.status_code == 200:
            data = wallet_response.json()
            print(f"• Response: {json.dumps(data, indent=2)}")
            
            if data.get('success'):
                wallet = data.get('wallet', {})
                
                print(f"\n💎 REAL WALLET BALANCE:")
                print(f"• Total Balance: ${wallet.get('total_balance', '0.00')}")
                print(f"• Available: ${wallet.get('available_balance', '0.00')}")
                print(f"• Locked: ${wallet.get('locked_balance', '0.00')}")
                
                balances = wallet.get('balances', [])
                if balances:
                    print(f"\n📋 INDIVIDUAL COIN BALANCES:")
                    for balance in balances:
                        currency = balance.get('currency')
                        total = balance.get('total')
                        available = balance.get('available')
                        locked = balance.get('locked')
                        print(f"• {currency}: {total} (Available: {available}, Locked: {locked})")
                        
                    # Show market prices used for conversion
                    market_prices = wallet.get('market_prices', {})
                    if market_prices:
                        print(f"\n💹 MARKET PRICES USED:")
                        for currency, price in market_prices.items():
                            print(f"• {currency}/USDT: ${price:.2f}")
                else:
                    print(f"\n📊 No balances found or all balances are zero")
                    
            else:
                error = data.get('error', 'Unknown error')
                print(f"\n❌ WALLET ACCESS FAILED: {error}")
                
                if 'not connected' in error.lower() or 'credentials' in error.lower():
                    print(f"\n🔧 SOLUTION:")
                    print(f"1. Provide your Gate.io API credentials")
                    print(f"2. Start the Gate.io bot via the web dashboard")
                    print(f"3. Ensure API keys have wallet read permissions")
                    print(f"4. Check that you're using the correct API endpoint")
        else:
            print(f"• Error: {wallet_response.text}")
            
    except requests.RequestException as e:
        print(f"\n❌ CONNECTION ERROR: {e}")
        print(f"\n🔧 TROUBLESHOOTING:")
        print(f"• Ensure application is running on localhost:5000")
        print(f"• Check network connectivity")
        print(f"• Verify Gate.io API endpoints are accessible")
        
    except Exception as e:
        print(f"\n❌ UNEXPECTED ERROR: {e}")

def test_gate_api_connection():
    """Test Gate.io API connection without credentials"""
    print(f"\n🔍 TESTING GATE.IO API CONNECTION:")
    
    try:
        # Test public Gate.io API endpoint
        import requests
        response = requests.get("https://api.gateio.ws/api/v4/spot/tickers?currency_pair=BTC_USDT", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data and len(data) > 0:
                btc_price = data[0].get('last', 'N/A')
                print(f"• Gate.io Public API: ✅ Working (BTC Price: ${btc_price})")
            else:
                print(f"• Gate.io Public API: ⚠️ Empty response")
        else:
            print(f"• Gate.io Public API: ❌ Failed ({response.status_code})")
            
    except Exception as e:
        print(f"• Gate.io Public API: ❌ Error ({e})")
        
    print(f"\n🔑 FOR WALLET ACCESS:")
    print(f"• Private API requires authentication")
    print(f"• Need valid Gate.io API key and secret")
    print(f"• Must have wallet read permissions enabled")

if __name__ == "__main__":
    check_real_gate_wallet()
    test_gate_api_connection()