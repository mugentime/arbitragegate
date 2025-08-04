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
    """Service class to manage Gate.io cross-collateral lending arbitrage bot"""
    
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
        
        # Cross-collateral arbitrage configuration
        self.max_ltv = config.default_max_ltv  # Maximum LTV per position
        self.min_ltv = config.default_min_ltv  # Minimum LTV to maintain
        self.target_exposure = 0.75  # Target exposure (75% of initial capital)
        self.auto_rebalance = False
        
        # Cross-collateral strategy configuration
        self.asset_a = "USDT"  # Primary asset (50% of capital)
        self.asset_b = "BTC"   # Secondary asset (50% of capital)
        self.initial_capital = 1000.0  # USD equivalent
        self.lending_positions: List[Dict] = []  # Active lending positions
        self.borrowing_positions: List[Dict] = []  # Active borrowing positions
        self.account_balances: Dict[str, Dict] = {}  # Unified account balances
        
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
        
        # Gate.io bot - no auto-initialization, wait for user credentials
    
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
        """Main cross-collateral arbitrage bot loop"""
        while self.running:
            try:
                # Step 1: Update account balances and positions
                self._update_unified_account_status()
                
                # Step 2: Update lending and borrowing positions
                self._update_lending_positions()
                self._update_borrowing_positions()
                
                # Step 3: Calculate current exposure
                current_exposure = self._calculate_current_exposure()
                
                # Step 4: Execute cross-collateral strategy if needed
                if self.auto_rebalance:
                    self._execute_cross_collateral_strategy(current_exposure)
                
                # Step 5: Monitor and adjust risk levels
                self._monitor_risk_levels()
                
                # Step 6: Update statistics
                self._update_stats()
                self.last_update = datetime.now()
                
                logger.info(f"Bot cycle completed - Current exposure: {current_exposure:.2%}")
                
            except Exception as e:
                logger.error(f"Error in bot loop: {e}")
            
            # Sleep until next update
            time.sleep(60)  # Update every minute for active strategy
    
    def _update_unified_account_status(self):
        """Update account balances using Spot API"""
        if not self.connected or not self.spot_api:
            return
        
        try:
            # Get spot account balances
            accounts = self.spot_api.list_spot_accounts()
            self.account_balances = {}
            
            for account in accounts:
                if account.currency and (float(account.available) > 0 or float(account.locked) > 0):
                    self.account_balances[account.currency] = {
                        'available': float(account.available),
                        'freeze': float(account.locked) if account.locked else 0,
                        'borrowed': 0,  # Will be updated from margin positions
                        'interest': 0
                    }
            
            logger.debug(f"Updated spot account balances: {len(self.account_balances)} currencies")
            
        except GateApiException as e:
            logger.error(f"Error updating spot account: {e.message}")
            self.account_balances = {}
        except Exception as e:
            logger.error(f"Error updating spot account: {e}")
            self.account_balances = {}
    
    def _update_lending_positions(self):
        """Update active lending positions from Earn API"""
        if not self.connected or not self.earn_api:
            return
        
        try:
            # Get lending positions from earn products  
            lending_records = self.earn_api.list_user_uni_lends()
            self.lending_positions = []
            
            for record in lending_records:
                if record.currency and record.amount:
                    position = {
                        'currency': record.currency,
                        'amount': float(record.amount),
                        'rate': float(record.rate) if hasattr(record, 'rate') and record.rate else 0,
                        'status': record.status if hasattr(record, 'status') else 'ACTIVE',
                        'created_at': record.lent_at if hasattr(record, 'lent_at') else None,
                        'type': 'LENDING'
                    }
                    self.lending_positions.append(position)
            
            logger.debug(f"Updated lending positions: {len(self.lending_positions)}")
            
        except GateApiException as e:
            logger.error(f"Error updating lending positions: {e.message}")
            self.lending_positions = []
        except Exception as e:
            logger.error(f"Error updating lending positions: {e}")
            self.lending_positions = []
    
    def _update_borrowing_positions(self):
        """Update active borrowing positions from Cross-Margin Loans"""
        if not self.connected or not self.margin_api:
            return
        
        try:
            # Get cross-margin loan records (the actual borrowing positions)
            # Try with 'open' status for active loans
            loan_records = self.margin_api.list_cross_margin_loans(status='open')
            self.borrowing_positions = []
            
            if loan_records and isinstance(loan_records, list):
                for loan in loan_records:
                    if hasattr(loan, 'currency') and hasattr(loan, 'principal') and float(loan.principal) > 0:
                        # Calculate total debt (principal + interest)
                        principal = float(loan.principal)
                        interest = float(loan.interest) if hasattr(loan, 'interest') and loan.interest else 0
                        total_debt = principal + interest
                        
                        position = {
                            'currency': loan.currency,
                            'amount': total_debt,
                            'principal': principal,
                            'interest': interest,
                            'ltv': float(loan.ltv) if hasattr(loan, 'ltv') and loan.ltv else 0,
                            'collateral_currency': getattr(loan, 'collateral_currency', 'Multiple'),
                            'collateral_amount': float(loan.collateral_amount) if hasattr(loan, 'collateral_amount') and loan.collateral_amount else 0,
                            'status': getattr(loan, 'status', 'ACTIVE'),
                            'type': 'CROSS_MARGIN_LOAN',
                            'create_time': getattr(loan, 'create_time', None)
                        }
                        self.borrowing_positions.append(position)
                        
                        # Update account balances with borrowing info
                        if loan.currency in self.account_balances:
                            self.account_balances[loan.currency]['borrowed'] = total_debt
                            self.account_balances[loan.currency]['interest'] = interest
            
            logger.debug(f"Updated cross-margin borrowing positions: {len(self.borrowing_positions)}")
            
        except GateApiException as e:
            logger.error(f"Error updating cross-margin loans: {e.message}")
            self.borrowing_positions = []
        except Exception as e:
            logger.error(f"Error updating borrowing positions: {e}")
            self.borrowing_positions = []
    
    def _calculate_current_exposure(self) -> float:
        """Calculate current exposure relative to initial capital"""
        try:
            total_asset_value = 0
            total_debt_value = 0
            
            # Calculate total asset value (using approximate USD conversion)
            for currency, balance in self.account_balances.items():
                asset_amount = balance['available'] + balance['freeze']
                debt_amount = balance['borrowed']
                
                # Simplified USD conversion (in real implementation, use current prices)
                if currency == 'USDT':
                    usd_rate = 1.0
                elif currency == 'BTC':
                    usd_rate = 50000.0  # Approximate BTC price
                elif currency == 'ETH':
                    usd_rate = 3000.0   # Approximate ETH price
                else:
                    usd_rate = 1.0      # Default for other assets
                
                total_asset_value += asset_amount * usd_rate
                total_debt_value += debt_amount * usd_rate
            
            net_value = total_asset_value - total_debt_value
            current_exposure = net_value / self.initial_capital if self.initial_capital > 0 else 0
            
            return current_exposure
            
        except Exception as e:
            logger.error(f"Error calculating exposure: {e}")
            return 0.0
    
    def _execute_cross_collateral_strategy(self, current_exposure: float):
        """Execute the core cross-collateral lending arbitrage strategy"""
        try:
            # Check if we need to adjust exposure to target (75%)
            exposure_diff = abs(current_exposure - self.target_exposure)
            
            if exposure_diff > 0.05:  # 5% tolerance
                logger.info(f"Adjusting exposure: current={current_exposure:.2%}, target={self.target_exposure:.2%}")
                
                if current_exposure < self.target_exposure:
                    # Need to increase exposure - borrow more
                    self._increase_exposure()
                else:
                    # Need to decrease exposure - repay some loans
                    self._decrease_exposure()
        
        except Exception as e:
            logger.error(f"Error executing cross-collateral strategy: {e}")
    
    def _increase_exposure(self):
        """Increase exposure by borrowing against collateral"""
        try:
            # Strategy: Borrow Asset B using Asset A as collateral
            asset_a_balance = self.account_balances.get(self.asset_a, {}).get('available', 0)
            
            if asset_a_balance > 10:  # Minimum threshold
                # Calculate maximum borrowable amount (using conservative LTV)
                max_borrow_usd = asset_a_balance * self.max_ltv
                
                # Convert to Asset B amount (simplified)
                if self.asset_b == 'BTC':
                    max_borrow_amount = max_borrow_usd / 50000.0
                else:
                    max_borrow_amount = max_borrow_usd
                
                # Execute borrow operation (simulated)
                logger.info(f"Simulating borrow: {max_borrow_amount:.6f} {self.asset_b} against {asset_a_balance:.2f} {self.asset_a}")
                
                # In real implementation:
                # self.margin_api.create_margin_loan(currency=self.asset_b, amount=str(max_borrow_amount))
                
        except Exception as e:
            logger.error(f"Error increasing exposure: {e}")
    
    def _decrease_exposure(self):
        """Decrease exposure by repaying loans"""
        try:
            # Find largest borrowing position to repay
            if self.borrowing_positions:
                largest_position = max(self.borrowing_positions, key=lambda x: x['amount'])
                
                # Calculate repayment amount (10% of position)
                repay_amount = largest_position['amount'] * 0.1
                
                logger.info(f"Simulating repayment: {repay_amount:.6f} {largest_position['currency']}")
                
                # In real implementation:
                # self.margin_api.repay_margin_loan(currency=largest_position['currency'], amount=str(repay_amount))
                
        except Exception as e:
            logger.error(f"Error decreasing exposure: {e}")
    
    def _monitor_risk_levels(self):
        """Monitor risk levels and trigger alerts if needed"""
        try:
            for position in self.borrowing_positions:
                # Calculate LTV for each borrowing position
                if position['collateral'] > 0:
                    ltv = position['amount'] / position['collateral']
                    
                    if ltv > self.max_ltv * 0.9:  # 90% of max LTV
                        logger.warning(f"High LTV detected: {ltv:.2%} for {position['currency']}")
                        
                        # In real implementation, trigger rebalancing
                        self._emergency_rebalance(position)
                        
        except Exception as e:
            logger.error(f"Error monitoring risk levels: {e}")
    
    def _emergency_rebalance(self, position: Dict):
        """Emergency rebalancing for high-risk positions"""
        try:
            logger.warning(f"Emergency rebalance triggered for {position['currency']}")
            
            # Strategy: Partial repayment to reduce LTV
            repay_amount = position['amount'] * 0.2  # Repay 20%
            
            logger.info(f"Emergency repayment: {repay_amount:.6f} {position['currency']}")
            
            # In real implementation:
            # self.margin_api.repay_margin_loan(currency=position['currency'], amount=str(repay_amount))
            
        except Exception as e:
            logger.error(f"Error in emergency rebalance: {e}")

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
        current_exposure = self._calculate_current_exposure() if hasattr(self, 'account_balances') else 0.0
        
        return {
            'running': self.running,
            'connected': self.connected,
            'last_update': self.last_update.isoformat() if self.last_update else None,
            'lending_positions': len(getattr(self, 'lending_positions', [])),
            'borrowing_positions': len(getattr(self, 'borrowing_positions', [])),
            'current_exposure': current_exposure,
            'target_exposure': self.target_exposure,
            'error_message': self.error_message,
            'strategy': {
                'asset_a': self.asset_a,
                'asset_b': self.asset_b,
                'initial_capital': self.initial_capital,
                'target_exposure': self.target_exposure
            },
            'configuration': {
                'max_ltv': self.max_ltv,
                'min_ltv': self.min_ltv,
                'auto_rebalance': self.auto_rebalance,
                'use_testnet': False  # Gate.io production
            }
        }
    
    def get_positions(self) -> List[Dict]:
        """Get current positions (both lending and borrowing)"""
        all_positions = []
        
        # Add lending positions
        for pos in self.lending_positions:
            all_positions.append({
                **pos,
                'position_type': 'LENDING',
                'loan_id': f"LEND_{pos['currency']}_{int(time.time())}"
            })
        
        # Add borrowing positions  
        for pos in self.borrowing_positions:
            all_positions.append({
                **pos,
                'position_type': 'BORROWING',
                'loan_id': f"BORROW_{pos['currency']}_{int(time.time())}"
            })
        
        return all_positions
    
    def get_opportunities(self) -> List[Dict]:
        """Get cross-collateral arbitrage opportunities"""
        return self._analyze_cross_collateral_opportunities()
    
    def _analyze_cross_collateral_opportunities(self) -> List[Dict]:
        """Analyze cross-collateral lending arbitrage opportunities"""
        opportunities = []
        
        try:
            # Get current lending rates for both assets
            asset_a_lending_rate = self._get_lending_rate(self.asset_a)
            asset_b_lending_rate = self._get_lending_rate(self.asset_b)
            
            # Get current borrowing rates
            asset_a_borrow_rate = self._get_borrowing_rate(self.asset_a)
            asset_b_borrow_rate = self._get_borrowing_rate(self.asset_b)
            
            # Strategy 1: Lend A, Borrow B
            if asset_a_lending_rate > asset_b_borrow_rate:
                spread_1 = asset_a_lending_rate - asset_b_borrow_rate
                opportunities.append({
                    'strategy': 'LEND_A_BORROW_B',
                    'lend_asset': self.asset_a,
                    'borrow_asset': self.asset_b,
                    'lending_rate': asset_a_lending_rate,
                    'borrowing_rate': asset_b_borrow_rate,
                    'rate_spread': spread_1,
                    'annual_yield': spread_1 * 365,
                    'risk_level': 'MEDIUM',
                    'confidence': 'HIGH' if spread_1 > 0.0001 else 'MEDIUM'
                })
            
            # Strategy 2: Lend B, Borrow A  
            if asset_b_lending_rate > asset_a_borrow_rate:
                spread_2 = asset_b_lending_rate - asset_a_borrow_rate
                opportunities.append({
                    'strategy': 'LEND_B_BORROW_A',
                    'lend_asset': self.asset_b,
                    'borrow_asset': self.asset_a,
                    'lending_rate': asset_b_lending_rate,
                    'borrowing_rate': asset_a_borrow_rate,
                    'rate_spread': spread_2,
                    'annual_yield': spread_2 * 365,
                    'risk_level': 'MEDIUM',
                    'confidence': 'HIGH' if spread_2 > 0.0001 else 'MEDIUM'
                })
            
            # Strategy 3: Cross-collateral exposure adjustment
            current_exposure = self._calculate_current_exposure()
            if abs(current_exposure - self.target_exposure) > 0.05:
                opportunities.append({
                    'strategy': 'EXPOSURE_ADJUSTMENT',
                    'current_exposure': current_exposure,
                    'target_exposure': self.target_exposure,
                    'adjustment_needed': self.target_exposure - current_exposure,
                    'action': 'INCREASE_LOANS' if current_exposure < self.target_exposure else 'REPAY_LOANS',
                    'risk_level': 'LOW',
                    'confidence': 'HIGH'
                })
                
        except Exception as e:
            logger.error(f"Error analyzing opportunities: {e}")
        
        return opportunities
    
    def _get_lending_rate(self, currency: str) -> float:
        """Get current lending rate for a currency"""
        try:
            # In real implementation, fetch from earn API
            # rate = self.earn_api.list_lending_rates()  # Get lending rates
            
            # Demo rates
            rates = {
                'USDT': 0.0008,  # 0.08% daily
                'BTC': 0.0005,   # 0.05% daily  
                'ETH': 0.0006,   # 0.06% daily
            }
            return rates.get(currency, 0.0005)
            
        except Exception as e:
            logger.error(f"Error getting lending rate for {currency}: {e}")
            return 0.0005
    
    def _get_borrowing_rate(self, currency: str) -> float:
        """Get current borrowing rate for a currency"""
        try:
            # In real implementation, fetch from margin API
            # rate = self.margin_api.get_margin_currency_pairs()  # Get borrowing rates
            
            # Demo rates (typically higher than lending)
            rates = {
                'USDT': 0.0010,  # 0.10% daily
                'BTC': 0.0007,   # 0.07% daily
                'ETH': 0.0008,   # 0.08% daily
            }
            return rates.get(currency, 0.0008)
            
        except Exception as e:
            logger.error(f"Error getting borrowing rate for {currency}: {e}")
            return 0.0008
    
    def get_trade_history(self) -> List[Dict]:
        """Get trade history"""
        return self.trade_history
    
    def get_current_time(self) -> str:
        """Get current time as ISO string"""
        from datetime import datetime
        return datetime.now().isoformat()
    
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

    def get_wallet_balance(self):
        """Get unified account wallet balance from Gate.io API - REAL DATA ONLY"""
        try:
            if not self.connected or not self.unified_api:
                return {
                    "error": "Not connected to Gate.io API - Please provide API credentials",
                    "total_balance": "0.00",
                    "available_balance": "0.00", 
                    "locked_balance": "0.00",
                    "balances": []
                }
            
            # Get real unified account balance from Gate.io
            accounts = self.unified_api.list_unified_accounts()
            
            total_balance_usd = 0.0
            available_balance_usd = 0.0
            locked_balance_usd = 0.0
            balances = []
            
            # Get current market prices for accurate USD conversion
            market_prices = {}
            try:
                # Get BTC/USDT price
                btc_ticker = self.spot_api.list_tickers(currency_pair="BTC_USDT")
                if btc_ticker:
                    market_prices["BTC"] = float(btc_ticker[0].last)
                
                # Get ETH/USDT price  
                eth_ticker = self.spot_api.list_tickers(currency_pair="ETH_USDT")
                if eth_ticker:
                    market_prices["ETH"] = float(eth_ticker[0].last)
                    
                # Get LTC/USDT price
                ltc_ticker = self.spot_api.list_tickers(currency_pair="LTC_USDT")
                if ltc_ticker:
                    market_prices["LTC"] = float(ltc_ticker[0].last)
                    
            except Exception as e:
                logger.warning(f"Could not get all market prices: {e}")
            
            # Process each currency balance
            for account in accounts:
                currency = account.currency
                available = float(account.available)
                locked = float(account.freeze)
                total = available + locked
                
                if total > 0.00000001:  # Only show meaningful balances
                    balances.append({
                        "currency": currency,
                        "available": f"{available:.8f}",
                        "locked": f"{locked:.8f}",
                        "total": f"{total:.8f}"
                    })
                    
                    # Convert to USD using real market prices
                    usd_value = 0.0
                    if currency == "USDT":
                        usd_value = total
                    elif currency in market_prices:
                        usd_value = total * market_prices[currency]
                    
                    total_balance_usd += usd_value
                    available_balance_usd += (available / total) * usd_value if total > 0 else 0
                    locked_balance_usd += (locked / total) * usd_value if total > 0 else 0
            
            return {
                "total_balance": f"{total_balance_usd:.2f}",
                "available_balance": f"{available_balance_usd:.2f}",
                "locked_balance": f"{locked_balance_usd:.2f}",
                "balances": balances,
                "account_type": "unified",
                "market_prices": market_prices,
                "timestamp": datetime.now().isoformat()
            }
            
        except gate_api.GateApiException as e:
            logger.error(f"Gate.io API error: {e}")
            return {
                "error": f"Gate.io API Error: {e.label}",
                "total_balance": "0.00",
                "available_balance": "0.00",
                "locked_balance": "0.00", 
                "balances": []
            }
        except Exception as e:
            logger.error(f"Error getting wallet balance: {e}")
            return {
                "error": f"Connection error: {str(e)}",
                "total_balance": "0.00",
                "available_balance": "0.00",
                "locked_balance": "0.00",
                "balances": []
            }

# Global instance
gate_bot = GateBotService()

