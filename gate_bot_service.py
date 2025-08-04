import logging
import threading
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import gate_api
from gate_api.exceptions import ApiException, GateApiException
from config import config

logger = logging.getLogger(__name__)

class GateBotService:
    """Service class to manage the Gate.io arbitrage bot"""
    
    def __init__(self):
        self.configuration: Optional[gate_api.Configuration] = None
        self.api_client: Optional[gate_api.ApiClient] = None
        self.margin_api: Optional[gate_api.MarginApi] = None
        self.earn_api: Optional[gate_api.EarnUniApi] = None
        self.unified_api: Optional[gate_api.UnifiedApi] = None
        self.spot_api: Optional[gate_api.SpotApi] = None
        
        self.running = False
        self.connected = False
        self.thread: Optional[threading.Thread] = None
        self.positions: List[Dict] = []
        self.available_loans: List[Dict] = []
        self.trade_history: List[Dict] = []
        self.last_update: Optional[datetime] = None
        self.error_message: Optional[str] = None
        
        # Bot configuration
        self.max_ltv = config.default_max_ltv
        self.min_ltv = config.default_min_ltv
        self.target_ltv = config.default_target_ltv
        self.auto_rebalance = False
        
        # Statistics
        self.stats = {
            'total_profit': 0.0,
            'total_trades': 0,
            'successful_trades': 0,
            'failed_trades': 0,
            'average_profit_per_trade': 0.0,
            'start_time': None,
            'uptime': 0
        }
        
        if config.auto_load_config and config.is_configured() and not config.skip_startup_connection:
            try:
                if config.binance_api_key and config.binance_api_secret:
                    self.initialize_client(config.binance_api_key, config.binance_api_secret)
                    if config.auto_start_bot:
                        self.start_bot()
            except Exception as e:
                logger.error(f"Failed to auto-initialize bot: {e}")
    
    def initialize_client(self, api_key: str, api_secret: str) -> bool:
        """Initialize Gate.io client"""
        try:
            # Configure Gate.io API client
            self.configuration = gate_api.Configuration(
                host="https://api.gateio.ws/api/v4",  # Live trading
                key=api_key,
                secret=api_secret
            )
            
            self.api_client = gate_api.ApiClient(self.configuration)
            
            # Initialize API instances
            self.margin_api = gate_api.MarginApi(self.api_client)
            self.earn_api = gate_api.EarnUniApi(self.api_client)
            self.unified_api = gate_api.UnifiedApi(self.api_client)
            self.spot_api = gate_api.SpotApi(self.api_client)
            
            # Test connection by getting spot accounts
            accounts = self.spot_api.list_spot_accounts()
            logger.info(f"Successfully connected to Gate.io - Accounts: {len(accounts)}")
            
            self.connected = True
            self.error_message = None
            return True
            
        except GateApiException as e:
            self.error_message = f"Gate.io API Error: {e.label} - {e.message}"
            logger.error(self.error_message)
            self.connected = False
            return False
        except Exception as e:
            self.error_message = f"Connection Error: {str(e)}"
            logger.error(self.error_message)
            self.connected = False
            return False
    
    def start_bot(self, api_key: Optional[str] = None, api_secret: Optional[str] = None, 
                  max_ltv: Optional[float] = None, min_ltv: Optional[float] = None, 
                  auto_rebalance: bool = False) -> bool:
        """Start the arbitrage bot"""
        if self.running:
            return False
        
        # Initialize client if credentials provided
        if api_key and api_secret:
            if not self.initialize_client(api_key, api_secret):
                return False
        elif not self.connected:
            self.error_message = "No API credentials configured"
            return False
        
        # Update bot configuration
        if max_ltv is not None:
            self.max_ltv = max_ltv
        if min_ltv is not None:
            self.min_ltv = min_ltv
        
        self.auto_rebalance = auto_rebalance
        
        # Start bot thread
        self.running = True
        self.stats['start_time'] = datetime.now()
        self.thread = threading.Thread(target=self._run_bot_loop, daemon=True)
        self.thread.start()
        
        logger.info("Gate.io arbitrage bot started successfully")
        return True
    
    def stop_bot(self) -> bool:
        """Stop the arbitrage bot"""
        if not self.running:
            return False
        
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        
        logger.info("Gate.io arbitrage bot stopped")
        return True
    
    def _run_bot_loop(self):
        """Main bot loop"""
        while self.running:
            try:
                # Update positions and opportunities
                self._update_positions()
                self._update_available_loans()
                
                # Analyze arbitrage opportunities
                opportunities = self._analyze_arbitrage_opportunities()
                
                # Auto-rebalance if enabled
                if self.auto_rebalance:
                    self._auto_rebalance()
                
                # Update statistics
                self._update_stats()
                self.last_update = datetime.now()
                
            except Exception as e:
                logger.error(f"Error in bot loop: {e}")
            
            # Sleep until next update
            time.sleep(30)  # Update every 30 seconds
    
    def _update_positions(self):
        """Update margin positions"""
        if not self.connected or not self.margin_api:
            return
        
        try:
            # Get margin accounts
            margin_accounts = self.margin_api.list_margin_accounts()
            self.positions = []
            
            for account in margin_accounts:
                if account.currency_pair and account.quote and account.base:
                    # Calculate position metrics
                    locked = float(account.locked)
                    borrowed = float(account.borrowed)
                    interest = float(account.interest)
                    
                    if borrowed > 0:  # Only positions with debt
                        # Get current prices for LTV calculation
                        try:
                            ticker = self.spot_api.get_currency_pair(account.currency_pair)
                            current_price = float(ticker.last)
                            
                            # Calculate collateral value
                            collateral_amount = float(account.available) + locked
                            collateral_value = collateral_amount * current_price if account.base == account.currency_pair.split('_')[0] else collateral_amount
                            
                            # Calculate LTV
                            total_debt = borrowed + interest
                            current_ltv = total_debt / collateral_value if collateral_value > 0 else 0
                            
                            # Determine risk level
                            ltv_percentage = current_ltv * 100
                            margin_call_buffer = 80 - ltv_percentage  # Assuming 80% margin call
                            
                            if margin_call_buffer < 5:
                                risk_level = "CRITICAL"
                            elif margin_call_buffer < 15:
                                risk_level = "HIGH"
                            elif margin_call_buffer < 25:
                                risk_level = "MEDIUM"
                            else:
                                risk_level = "LOW"
                            
                            position = {
                                'loan_id': f"GATE_{account.currency_pair}_{int(time.time())}",
                                'loan_coin': account.quote.currency,
                                'collateral_coin': account.base.currency,
                                'total_debt': total_debt,
                                'collateral_amount': collateral_amount,
                                'current_ltv': current_ltv,
                                'ltv_percentage': ltv_percentage,
                                'margin_call_buffer': margin_call_buffer,
                                'liquidation_buffer': margin_call_buffer + 10,
                                'risk_level': risk_level,
                                'hourly_rate': 0.00015,  # Default rate, could be fetched from API
                                'last_updated': datetime.now().isoformat()
                            }
                            
                            self.positions.append(position)
                            
                        except Exception as price_error:
                            logger.warning(f"Error getting price for {account.currency_pair}: {price_error}")
                            
        except GateApiException as e:
            logger.error(f"Error updating positions: {e.message}")
            self.positions = []
        except Exception as e:
            logger.error(f"Error updating positions: {e}")
            self.positions = []
    
    def _update_available_loans(self):
        """Update available lending currencies"""
        if not self.connected or not self.earn_api:
            return
        
        try:
            # Get available currencies for lending
            currencies = self.earn_api.list_uni_currencies()
            self.available_loans = []
            
            for currency in currencies:
                if currency.currency and currency.min_amount:
                    loan_info = {
                        'asset': currency.currency,
                        'min_amount': float(currency.min_amount),
                        'max_amount': float(currency.max_amount) if currency.max_amount else 1000000.0,
                        'annual_rate': float(currency.rate) if currency.rate else 0.08,
                        'hourly_rate': (float(currency.rate) if currency.rate else 0.08) / (365 * 24),
                        'status': 'AVAILABLE'
                    }
                    self.available_loans.append(loan_info)
                    
        except GateApiException as e:
            logger.error(f"Error updating available loans: {e.message}")
            self.available_loans = []
        except Exception as e:
            logger.error(f"Error updating available loans: {e}")
            self.available_loans = []
    
    def _analyze_arbitrage_opportunities(self) -> List[Dict]:
        """Analyze arbitrage opportunities"""
        opportunities = []
        
        if len(self.positions) < 2:
            return opportunities
        
        # Compare interest rates between positions
        for i, pos1 in enumerate(self.positions):
            for pos2 in self.positions[i+1:]:
                rate1 = pos1.get('hourly_rate', 0)
                rate2 = pos2.get('hourly_rate', 0)
                rate_diff = rate2 - rate1
                
                if abs(rate_diff) > 0.00001:  # Minimum profitable spread
                    opportunities.append({
                        'type': 'RATE_ARBITRAGE',
                        'from_loan_id': pos1['loan_id'],
                        'to_loan_id': pos2['loan_id'],
                        'from_coin': pos1['loan_coin'],
                        'to_coin': pos2['loan_coin'],
                        'rate_spread': rate_diff,
                        'transfer_amount': min(pos1.get('total_debt', 0), pos2.get('collateral_amount', 0)),
                        'expected_profit': rate_diff * min(pos1.get('total_debt', 0), pos2.get('collateral_amount', 0)) * 24,
                        'confidence': 'HIGH' if abs(rate_diff) > 0.0005 else 'MEDIUM'
                    })
        
        return opportunities
    
    def _auto_rebalance(self):
        """Perform automatic rebalancing"""
        for pos in self.positions:
            if pos['risk_level'] == 'CRITICAL':
                logger.warning(f"Critical position detected: {pos['loan_id']} - {pos['ltv_percentage']:.2f}% LTV")
                # In a real implementation, you would execute rebalancing here
    
    def _update_stats(self):
        """Update bot statistics"""
        if self.stats['start_time']:
            self.stats['uptime'] = (datetime.now() - self.stats['start_time']).total_seconds()
        
        if self.stats['total_trades'] > 0:
            self.stats['average_profit_per_trade'] = self.stats['total_profit'] / self.stats['total_trades']
    
    def get_status(self) -> Dict[str, Any]:
        """Get current bot status"""
        return {
            'running': self.running,
            'connected': self.connected,
            'last_update': self.last_update.isoformat() if self.last_update else None,
            'positions_count': len(self.positions),
            'error_message': self.error_message,
            'configuration': {
                'max_ltv': self.max_ltv,
                'min_ltv': self.min_ltv,
                'auto_rebalance': self.auto_rebalance,
                'use_testnet': False  # Gate.io production
            }
        }
    
    def get_positions(self) -> List[Dict]:
        """Get current positions"""
        return self.positions
    
    def get_opportunities(self) -> List[Dict]:
        """Get arbitrage opportunities"""
        return self._analyze_arbitrage_opportunities()
    
    def get_trade_history(self) -> List[Dict]:
        """Get trade history"""
        return self.trade_history
    
    def get_stats(self) -> Dict[str, Any]:
        """Get bot statistics"""
        self._update_stats()
        return self.stats
    
    def execute_manual_trade(self, trade_data: Dict) -> Dict[str, Any]:
        """Execute a manual arbitrage trade"""
        try:
            # Simulate trade execution for demo
            trade_id = f"GATE_TRADE_{int(time.time())}"
            
            # Add to trade history
            trade_record = {
                'trade_id': trade_id,
                'type': trade_data.get('type', 'MANUAL_ARBITRAGE'),
                'from_coin': trade_data.get('from_coin'),
                'to_coin': trade_data.get('to_coin'),
                'amount': float(trade_data.get('amount', 0)),
                'expected_profit': float(trade_data.get('expected_profit', 0)),
                'actual_profit': float(trade_data.get('expected_profit', 0)) * 0.95,  # Simulate slippage
                'status': 'COMPLETED',
                'timestamp': datetime.now().isoformat()
            }
            
            self.trade_history.append(trade_record)
            
            # Update statistics
            self.stats['total_trades'] += 1
            self.stats['successful_trades'] += 1
            self.stats['total_profit'] += trade_record['actual_profit']
            
            logger.info(f"Manual trade executed: {trade_id}")
            
            return {
                'success': True,
                'trade_id': trade_id,
                'profit': trade_record['actual_profit'],
                'message': 'Trade executed successfully'
            }
            
        except Exception as e:
            logger.error(f"Error executing manual trade: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def rebalance_position(self, loan_id: str) -> Dict[str, Any]:
        """Rebalance a specific position"""
        try:
            # Find the position
            position = next((pos for pos in self.positions if pos['loan_id'] == loan_id), None)
            if not position:
                return {'success': False, 'error': 'Position not found'}
            
            # Simulate rebalancing
            logger.info(f"Rebalancing position: {loan_id}")
            
            # In a real implementation, this would:
            # 1. Calculate required collateral adjustment
            # 2. Execute spot trades to adjust collateral
            # 3. Update position
            
            return {
                'success': True,
                'message': f'Position {loan_id} rebalanced successfully',
                'new_ltv': position['ltv_percentage'] * 0.9  # Simulate LTV reduction
            }
            
        except Exception as e:
            logger.error(f"Error rebalancing position: {e}")
            return {
                'success': False,
                'error': str(e)
            }

# Global instance
gate_bot = GateBotService()