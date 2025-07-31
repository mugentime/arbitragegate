# main.py - Fixed arbitrage bot with proper flexible loan detection
from config import config
from binance.client import Client
import time
import logging
from datetime import datetime
import json

# Setup logging
logging.basicConfig(
    level=getattr(logging, config.log_level),
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config.log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class FlexibleLoanArbitrageBot:
    def __init__(self):
        """Initialize the arbitrage bot with proper configuration"""
        self.client = None
        self.running = False
        self.positions = []
        self.last_update = None
        
        # Risk management settings
        self.max_ltv = 80.0  # Maximum LTV before reducing position
        self.target_ltv = 75.0  # Target LTV for optimal arbitrage
        self.min_ltv = 70.0  # Minimum LTV before considering more borrowing
        
        # Margin call and liquidation thresholds
        self.margin_call_ltv = 85.0
        self.liquidation_ltv = 91.0
        
        self.initialize_client()
    
    def initialize_client(self):
        """Initialize Binance client with config"""
        try:
            if not config.is_configured():
                raise Exception("Bot not configured - check your .env file")
            
            self.client = Client(
                api_key=config.binance_api_key,
                api_secret=config.binance_api_secret,
                testnet=config.use_testnet
            )
            
            # Test connection
            account = self.client.get_account()
            logger.info(f"✅ Bot initialized successfully - Account: {account.get('accountType')}")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize bot: {e}")
            raise
    
    def get_flexible_loan_positions(self):
        """Get active flexible loan positions - CORRECT METHOD"""
        try:
            # ✅ Use the working method from debug output
            response = self.client.margin_v2_get_loan_flexible_ongoing_orders()
            
            if response and 'rows' in response:
                positions = response['rows']
                logger.info(f"✅ Found {len(positions)} active flexible loan positions")
                
                # Process and enrich position data
                processed_positions = []
                for position in positions:
                    processed_pos = self.process_position(position)
                    processed_positions.append(processed_pos)
                
                self.positions = processed_positions
                self.last_update = datetime.now()
                return processed_positions
            else:
                logger.warning("❌ No active flexible loan positions found")
                return []
                
        except AttributeError as e:
            logger.error(f"❌ Method not available: {e}")
            return self.get_positions_fallback()
        except Exception as e:
            logger.error(f"❌ Error fetching flexible loans: {e}")
            return []
    
    def get_positions_fallback(self):
        """Fallback method using Simple Earn data"""
        try:
            logger.info("🔄 Using Simple Earn fallback method...")
            response = self.client.get_simple_earn_flexible_product_position()
            
            if response and 'rows' in response:
                positions = response['rows']
                collateral_positions = [pos for pos in positions if float(pos.get('collateralAmount', 0)) > 0]
                
                logger.info(f"✅ Found {len(collateral_positions)} collateral positions")
                return collateral_positions
            
            return []
        except Exception as e:
            logger.error(f"❌ Fallback method failed: {e}")
            return []
    
    def process_position(self, position):
        """Process and enrich position data with risk metrics"""
        loan_coin = position.get('loanCoin')
        collateral_coin = position.get('collateralCoin')
        total_debt = float(position.get('totalDebt', 0))
        collateral_amount = float(position.get('collateralAmount', 0))
        current_ltv = float(position.get('currentLTV', 0))
        
        # Calculate risk metrics
        ltv_percentage = current_ltv * 100
        margin_call_buffer = self.margin_call_ltv - ltv_percentage
        liquidation_buffer = self.liquidation_ltv - ltv_percentage
        
        # Determine risk level
        if margin_call_buffer < 3:
            risk_level = "CRITICAL"
        elif margin_call_buffer < 8:
            risk_level = "HIGH"
        elif margin_call_buffer < 15:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"
        
        # Generate recommendations
        recommendation = self.generate_recommendation(ltv_percentage, risk_level)
        
        return {
            'loan_coin': loan_coin,
            'collateral_coin': collateral_coin,
            'total_debt': total_debt,
            'collateral_amount': collateral_amount,
            'current_ltv': current_ltv,
            'ltv_percentage': ltv_percentage,
            'margin_call_buffer': margin_call_buffer,
            'liquidation_buffer': liquidation_buffer,
            'risk_level': risk_level,
            'recommendation': recommendation,
            'last_updated': datetime.now().isoformat()
        }
    
    def generate_recommendation(self, ltv_percentage, risk_level):
        """Generate LTV recommendations based on current state"""
        if risk_level == "CRITICAL":
            return {
                'action': 'URGENT_REDUCE_LTV',
                'reason': 'Position near margin call - immediate action required',
                'target_ltv': 70.0,
                'priority': 'CRITICAL'
            }
        elif risk_level == "HIGH":
            return {
                'action': 'REDUCE_LTV',
                'reason': 'Position at high risk - consider adding collateral',
                'target_ltv': 72.0,
                'priority': 'HIGH'
            }
        elif ltv_percentage > self.max_ltv:
            return {
                'action': 'REDUCE_LTV',
                'reason': 'LTV above target threshold',
                'target_ltv': self.target_ltv,
                'priority': 'MEDIUM'
            }
        elif ltv_percentage < self.min_ltv:
            return {
                'action': 'INCREASE_LTV',
                'reason': 'Can borrow more for arbitrage opportunities',
                'target_ltv': self.target_ltv,
                'priority': 'LOW'
            }
        else:
            return {
                'action': 'HOLD',
                'reason': 'LTV in optimal range for arbitrage',
                'target_ltv': ltv_percentage,
                'priority': 'LOW'
            }
    
    def analyze_arbitrage_opportunities(self):
        """Analyze current positions for arbitrage opportunities"""
        if not self.positions:
            return []
        
        opportunities = []
        
        # Group assets
        borrowed_assets = {}
        collateral_assets = {}
        
        for pos in self.positions:
            loan_coin = pos['loan_coin']
            collateral_coin = pos['collateral_coin']
            
            if loan_coin not in borrowed_assets:
                borrowed_assets[loan_coin] = []
            borrowed_assets[loan_coin].append(pos)
            
            if collateral_coin not in collateral_assets:
                collateral_assets[collateral_coin] = []
            collateral_assets[collateral_coin].append(pos)
        
        # Look for circular arbitrage opportunities
        for asset in borrowed_assets:
            if asset in collateral_assets:
                opportunities.append({
                    'type': 'CIRCULAR_ARBITRAGE',
                    'asset': asset,
                    'borrowed_positions': borrowed_assets[asset],
                    'collateral_positions': collateral_assets[asset],
                    'potential': 'HIGH'
                })
        
        # Look for rate spreads
        for pos in self.positions:
            if pos['risk_level'] in ['LOW', 'MEDIUM']:
                opportunities.append({
                    'type': 'RATE_ARBITRAGE',
                    'position': pos,
                    'potential': 'MEDIUM' if pos['risk_level'] == 'LOW' else 'LOW'
                })
        
        return opportunities
    
    def start(self):
        """Start the arbitrage bot"""
        logger.info("🚀 Starting Flexible Loan Arbitrage Bot...")
        self.running = True
        
        try:
            while self.running:
                # Update positions
                logger.info("📊 Updating loan positions...")
                positions = self.get_flexible_loan_positions()
                
                if positions:
                    # Analyze arbitrage opportunities
                    opportunities = self.analyze_arbitrage_opportunities()
                    
                    # Log current status
                    self.log_status(positions, opportunities)
                    
                    # Check for critical situations
                    self.check_critical_positions()
                    
                else:
                    logger.warning("⚠️ No active positions found")
                
                # Wait before next update
                logger.info(f"💤 Sleeping for 60 seconds...")
                time.sleep(60)
                
        except KeyboardInterrupt:
            logger.info("🛑 Bot stopped by user")
        except Exception as e:
            logger.error(f"❌ Bot error: {e}")
        finally:
            self.running = False
            logger.info("🏁 Bot stopped")
    
    def stop(self):
        """Stop the arbitrage bot"""
        logger.info("🛑 Stopping bot...")
        self.running = False
    
    def log_status(self, positions, opportunities):
        """Log current bot status"""
        logger.info(f"📈 Status Update: {len(positions)} positions, {len(opportunities)} opportunities")
        
        for pos in positions:
            logger.info(f"   {pos['loan_coin']}/{pos['collateral_coin']}: "
                       f"{pos['ltv_percentage']:.2f}% LTV, "
                       f"Risk: {pos['risk_level']}, "
                       f"Action: {pos['recommendation']['action']}")
    
    def check_critical_positions(self):
        """Check for positions requiring immediate attention"""
        critical_positions = [pos for pos in self.positions if pos['risk_level'] == 'CRITICAL']
        
        if critical_positions:
            logger.critical(f"🚨 CRITICAL: {len(critical_positions)} positions need immediate attention!")
            for pos in critical_positions:
                logger.critical(f"   {pos['loan_coin']}/{pos['collateral_coin']}: "
                               f"{pos['ltv_percentage']:.2f}% LTV - "
                               f"{pos['margin_call_buffer']:.2f}% to margin call")
    
    def get_status(self):
        """Get current bot status for dashboard"""
        return {
            'running': self.running,
            'positions_count': len(self.positions),
            'last_update': self.last_update.isoformat() if self.last_update else None,
            'positions': self.positions,
            'opportunities': self.analyze_arbitrage_opportunities() if self.positions else []
        }

def main():
    """Main function"""
    if not config.is_configured():
        print("❌ Bot not configured. Please check your .env file.")
        return
    
    # Create and start bot
    bot = FlexibleLoanArbitrageBot()
    
    if config.auto_start_bot:
        logger.info("🤖 Auto-starting bot...")
        bot.start()
    else:
        logger.info("✅ Bot initialized. Call bot.start() to begin.")
        return bot

if __name__ == "__main__":
    main()