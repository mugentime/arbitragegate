"""
High-Profit Triangular Arbitrage Monitor
Monitors for opportunities with minimum $50 profit potential
"""

import requests
import time
from datetime import datetime

def check_large_opportunities():
    """Check for triangular arbitrage opportunities with $50+ profit potential"""
    print(f"🔍 SCANNING FOR HIGH-PROFIT TRIANGULAR ARBITRAGE OPPORTUNITIES")
    print(f"Minimum Profit Threshold: $50.00")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    
    try:
        # Get current opportunities
        response = requests.get("http://localhost:5000/api/triangular/opportunities")
        data = response.json()
        
        if not data['success']:
            print(f"❌ Error getting opportunities: {data.get('error', 'Unknown error')}")
            return
        
        opportunities = data.get('opportunities', [])
        
        if not opportunities:
            print("📊 No triangular arbitrage opportunities found with $50+ profit potential")
            print("\nThis is expected because:")
            print("• Triangular arbitrage profits are typically 0.01-0.5% in efficient markets")
            print("• $50 profit requires 5%+ price discrepancies (extremely rare)")
            print("• Such large opportunities are quickly eliminated by high-frequency traders")
            
            # Show what smaller opportunities exist
            print(f"\n🔎 Checking for smaller opportunities...")
            
            # Manually scan with lower threshold to show realistic opportunities
            scan_response = requests.post("http://localhost:5000/api/triangular/manual-scan")
            if scan_response.status_code == 200:
                scan_data = scan_response.json()
                if scan_data.get('success'):
                    small_opps = scan_data.get('opportunities', [])
                    if small_opps:
                        print(f"\n📈 Current smaller opportunities detected:")
                        for opp in small_opps[:3]:
                            profit_usd = abs(opp['profit_amount'])
                            print(f"• {opp['triangle_name']}: {abs(opp['profit_percent']):.4f}% (${profit_usd:.2f} profit)")
                    else:
                        print("• No opportunities currently detected")
            
            return
        
        print(f"🎯 FOUND {len(opportunities)} HIGH-PROFIT OPPORTUNITIES:")
        
        for i, opp in enumerate(opportunities, 1):
            profit_usd = abs(opp['profit_amount'])
            profit_pct = abs(opp['profit_percent'])
            
            print(f"\n--- Opportunity #{i} ---")
            print(f"Triangle: {opp['triangle_name']}")
            print(f"Profit: ${profit_usd:.2f} ({profit_pct:.2f}%)")
            print(f"Strategy: {opp['strategy']['description']}")
            print(f"Trading Pairs: {' → '.join(opp['trading_pairs'])}")
            print(f"Prices: {[f'{p:.6f}' for p in opp['prices']]}")
            
            # Calculate required trade size for this profit level
            required_trade_size = (profit_usd / profit_pct) * 100
            print(f"Trade size used: ${opp.get('trading_amount', 1000):.0f}")
            
            if profit_usd >= 50:
                print("✅ MEETS $50 MINIMUM THRESHOLD!")
            else:
                print(f"⚠️  Below $50 threshold (${50 - profit_usd:.2f} short)")
    
    except Exception as e:
        print(f"❌ Error checking opportunities: {e}")

def simulate_larger_trade_sizes():
    """Show how profit scales with larger trade sizes"""
    print(f"\n💰 PROFIT SCALING WITH TRADE SIZE:")
    print("=" * 70)
    
    # Get bot status to see current opportunities
    try:
        response = requests.get("http://localhost:5000/api/triangular/status")
        data = response.json()
        
        if data['success']:
            status = data['status']
            print(f"Bot Status: {'Running' if status.get('running') else 'Stopped'}")
            print(f"Opportunities Found: {status.get('opportunities_found', 0)}")
            print(f"Current Min Threshold: {status.get('min_profit_percent', 'N/A')}%")
        
        # Show profit scaling example
        print(f"\n📊 EXAMPLE: If we found a 0.1% triangular arbitrage opportunity:")
        
        trade_sizes = [1000, 5000, 10000, 50000, 100000]
        for size in trade_sizes:
            profit = size * 0.001  # 0.1% profit
            meets_threshold = "✅" if profit >= 50 else "❌"
            print(f"• ${size:,} trade → ${profit:.2f} profit {meets_threshold}")
        
        print(f"\n💡 To achieve $50 profit with 0.1% arbitrage:")
        required_size = 50 / 0.001
        print(f"   Required trade size: ${required_size:,}")
        
    except Exception as e:
        print(f"❌ Error getting status: {e}")

def continuous_high_profit_monitoring():
    """Monitor continuously for high-profit opportunities"""
    print(f"\n🔄 STARTING CONTINUOUS HIGH-PROFIT MONITORING")
    print("Monitoring for opportunities with $50+ profit potential...")
    print("Press Ctrl+C to stop\n")
    
    scan_count = 0
    opportunities_found = 0
    
    try:
        while True:
            scan_count += 1
            print(f"--- Scan #{scan_count} at {datetime.now().strftime('%H:%M:%S')} ---")
            
            response = requests.get("http://localhost:5000/api/triangular/opportunities")
            if response.status_code == 200:
                data = response.json()
                if data['success'] and data.get('opportunities'):
                    opportunities_found += len(data['opportunities'])
                    print(f"🎯 ALERT: {len(data['opportunities'])} high-profit opportunities detected!")
                    
                    for opp in data['opportunities']:
                        profit = abs(opp['profit_amount'])
                        print(f"   • {opp['triangle_name']}: ${profit:.2f} profit")
                else:
                    print("⏳ No $50+ opportunities detected")
            else:
                print("❌ Error checking opportunities")
            
            time.sleep(30)  # Check every 30 seconds
            
    except KeyboardInterrupt:
        print(f"\n📊 MONITORING SUMMARY:")
        print(f"Total scans: {scan_count}")
        print(f"High-profit opportunities found: {opportunities_found}")

if __name__ == "__main__":
    check_large_opportunities()
    simulate_larger_trade_sizes()
    
    # Uncomment to run continuous monitoring
    # continuous_high_profit_monitoring()