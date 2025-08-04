"""
Bitso-Gate.io Cross-Exchange Arbitrage Bot
Monitors price differences between Bitso.com and Gate.io for profitable arbitrage opportunities
Handles MXN/USD currency conversion to identify real arbitrage opportunities
"""

import logging
import time
import requests
import hmac
import hashlib
import json
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import threading
import gate_api
from gate_api import ApiClient, Configuration

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ArbitrageOpportunity:
    """Represents a profitable arbitrage opportunity"""
    symbol: str
    buy_exchange: str
    sell_exchange: str
    buy_price: float
    sell_price: float
    spread_percent: float
    profit_potential: float
    timestamp: datetime

class BitsoAPI:
    """Bitso API client for price data and trading"""
    
    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = "https://api.bitso.com/v3"
        self.session = requests.Session()
        
    def get_ticker(self, book: str) -> Optional[Dict]:
        """Get ticker data for a trading pair"""
        try:
            response = self.session.get(f"{self.base_url}/ticker/?book={book}")
            response.raise_for_status()
            data = response.json()
            
            if data.get('success'):
                return data['payload']
            return None
            
        except Exception as e:
            logger.error(f"Error getting Bitso ticker for {book}: {e}")
            return None
    
    def get_available_books(self) -> List[str]:
        """Get all available trading pairs"""
        try:
            response = self.session.get(f"{self.base_url}/available_books/")
            response.raise_for_status()
            data = response.json()
            
            if data.get('success'):
                return [book['book'] for book in data['payload']]
            return []
            
        except Exception as e:
            logger.error(f"Error getting Bitso books: {e}")
            return []
    
    def get_order_book(self, book: str) -> Optional[Dict]:
        """Get order book for a trading pair"""
        try:
            response = self.session.get(f"{self.base_url}/order_book/?book={book}")
            response.raise_for_status()
            data = response.json()
            
            if data.get('success'):
                return data['payload']
            return None
            
        except Exception as e:
            logger.error(f"Error getting Bitso order book for {book}: {e}")
            return None

class GateAPI:
    """Gate.io API client for price data and trading"""
    
    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        self.api_key = api_key
        self.api_secret = api_secret
        self.client = None
        self.spot_api = None
        
        if api_key and api_secret:
            config = Configuration(key=api_key, secret=api_secret)
            self.client = ApiClient(config)
            self.spot_api = gate_api.SpotApi(self.client)
    
    def get_ticker(self, currency_pair: str) -> Optional[Dict]:
        """Get ticker data for a trading pair"""
        try:
            if not self.spot_api:
                # Use public API
                response = requests.get(f"https://api.gateio.ws/api/v4/spot/tickers?currency_pair={currency_pair}")
                response.raise_for_status()
                data = response.json()
                
                if data and len(data) > 0:
                    return data[0]
                return None
            else:
                # Use authenticated API
                tickers = self.spot_api.list_tickers(currency_pair=currency_pair)
                if tickers and len(tickers) > 0:
                    return {
                        'currency_pair': tickers[0].currency_pair,
                        'last': tickers[0].last,
                        'lowest_ask': tickers[0].lowest_ask,
                        'highest_bid': tickers[0].highest_bid,
                        'change_percentage': tickers[0].change_percentage,
                        'base_volume': tickers[0].base_volume,
                        'quote_volume': tickers[0].quote_volume
                    }
                return None
                
        except Exception as e:
            logger.error(f"Error getting Gate.io ticker for {currency_pair}: {e}")
            return None
    
    def get_currency_pairs(self) -> List[str]:
        """Get all available trading pairs"""
        try:
            response = requests.get("https://api.gateio.ws/api/v4/spot/currency_pairs")
            response.raise_for_status()
            data = response.json()
            
            return [pair['id'] for pair in data if pair.get('trade_status') == 'tradable']
            
        except Exception as e:
            logger.error(f"Error getting Gate.io currency pairs: {e}")
            return []

class CurrencyConverter:
    """Handles currency conversion between MXN and USD"""
    
    def __init__(self):
        self.usd_mxn_rate = None
        self.last_update = None
        self.update_interval = 300  # Update exchange rate every 5 minutes
        
    def get_usd_mxn_rate(self) -> float:
        """Get current USD/MXN exchange rate"""
        now = datetime.now()
        
        # Update rate if needed
        if (self.usd_mxn_rate is None or 
            self.last_update is None or 
            (now - self.last_update).seconds > self.update_interval):
            
            self._update_exchange_rate()
            
        return self.usd_mxn_rate or 18.0  # Fallback rate
    
    def _update_exchange_rate(self):
        """Update USD/MXN exchange rate from API"""
        try:
            # Try multiple sources for exchange rate
            sources = [
                "https://api.exchangerate-api.com/v4/latest/USD",
                "https://api.fixer.io/latest?base=USD&symbols=MXN",
                "https://api.currencylayer.com/live?access_key=free&currencies=MXN&source=USD"
            ]
            
            for source in sources:
                try:
                    response = requests.get(source, timeout=5)
                    if response.status_code == 200:
                        data = response.json()
                        
                        # Parse different API formats
                        if 'rates' in data and 'MXN' in data['rates']:
                            self.usd_mxn_rate = float(data['rates']['MXN'])
                            self.last_update = datetime.now()
                            logger.info(f"Updated USD/MXN rate: {self.usd_mxn_rate:.4f}")
                            return
                            
                except Exception as e:
                    logger.debug(f"Failed to get rate from {source}: {e}")
                    continue
                    
            # If all sources fail, use a reasonable fallback
            if self.usd_mxn_rate is None:
                self.usd_mxn_rate = 18.0  # Approximate USD/MXN rate
                logger.warning(f"Using fallback USD/MXN rate: {self.usd_mxn_rate}")
                
        except Exception as e:
            logger.error(f"Error updating exchange rate: {e}")
            if self.usd_mxn_rate is None:
                self.usd_mxn_rate = 18.0
    
    def mxn_to_usd(self, mxn_amount: float) -> float:
        """Convert MXN to USD"""
        rate = self.get_usd_mxn_rate()
        return mxn_amount / rate
    
    def usd_to_mxn(self, usd_amount: float) -> float:
        """Convert USD to MXN"""
        rate = self.get_usd_mxn_rate()
        return usd_amount * rate

class CrossExchangeArbitrageBot:
    """Main arbitrage bot class with currency conversion support"""
    
    def __init__(self, bitso_key: Optional[str] = None, bitso_secret: Optional[str] = None,
                 gate_key: Optional[str] = None, gate_secret: Optional[str] = None):
        
        self.bitso = BitsoAPI(bitso_key, bitso_secret)
        self.gate = GateAPI(gate_key, gate_secret)
        self.currency_converter = CurrencyConverter()
        
        self.common_pairs = {}
        self.opportunities = []
        self.running = False
        self.monitor_thread = None
        
        # Configuration
        self.min_spread_percent = 0.5  # Minimum 0.5% spread to consider
        self.max_opportunities = 20
        self.update_interval = 30  # seconds
        self.apply_currency_conversion = True  # Enable currency conversion by default
        
        # Pair mapping between exchanges
        self.pair_mapping = self._initialize_pair_mapping()
        
    def _initialize_pair_mapping(self) -> Dict[str, str]:
        """Map Bitso pairs to Gate.io pairs"""
        mapping = {
            # Bitso format -> Gate.io format
            'btc_mxn': 'BTC_USDT',  # Use USDT as proxy for fiat comparison
            'btc_usd': 'BTC_USDT',
            'eth_mxn': 'ETH_USDT',
            'eth_usd': 'ETH_USDT',
            'eth_btc': 'ETH_BTC',
            'ltc_mxn': 'LTC_USDT',
            'ltc_btc': 'LTC_BTC',
            'xrp_mxn': 'XRP_USDT',
            'xrp_btc': 'XRP_BTC',
            'bch_mxn': 'BCH_USDT',
            'bat_mxn': 'BAT_USDT',
            'mana_mxn': 'MANA_USDT',
            'usdc_mxn': 'USDC_USDT',
            'dai_mxn': 'DAI_USDT',
            'tusd_mxn': 'TUSD_USDT'
        }
        return mapping
    
    def find_common_pairs(self) -> Dict[str, str]:
        """Find trading pairs available on both exchanges"""
        logger.info("Finding common trading pairs...")
        
        bitso_books = self.bitso.get_available_books()
        gate_pairs = self.gate.get_currency_pairs()
        
        common = {}
        for bitso_pair in bitso_books:
            if bitso_pair in self.pair_mapping:
                gate_pair = self.pair_mapping[bitso_pair]
                if gate_pair in gate_pairs:
                    common[bitso_pair] = gate_pair
                    
        logger.info(f"Found {len(common)} common trading pairs")
        return common
    
    def calculate_arbitrage_opportunity(self, bitso_pair: str, gate_pair: str) -> Optional[ArbitrageOpportunity]:
        """Calculate arbitrage opportunity for a pair with currency conversion"""
        
        # Get price data from both exchanges
        bitso_ticker = self.bitso.get_ticker(bitso_pair)
        gate_ticker = self.gate.get_ticker(gate_pair)
        
        if not bitso_ticker or not gate_ticker:
            return None
            
        try:
            # Extract raw prices
            bitso_price_raw = float(bitso_ticker.get('last', 0))
            gate_price_raw = float(gate_ticker.get('last', 0))
            
            if bitso_price_raw <= 0 or gate_price_raw <= 0:
                return None
            
            # Apply currency conversion if needed
            if self.apply_currency_conversion and bitso_pair.endswith('_mxn'):
                # Convert Bitso MXN price to USD for comparison
                bitso_price_usd = self.currency_converter.mxn_to_usd(bitso_price_raw)
                gate_price_usd = gate_price_raw  # Gate.io prices are in USDT (≈ USD)
                
                # Use USD prices for comparison
                bitso_price = bitso_price_usd
                gate_price = gate_price_usd
                
                logger.debug(f"{bitso_pair}: Bitso MXN {bitso_price_raw:.4f} → USD {bitso_price_usd:.4f}, Gate.io USD {gate_price_usd:.4f}")
            else:
                # Use raw prices if no conversion needed
                bitso_price = bitso_price_raw
                gate_price = gate_price_raw
            
            # Calculate spread using converted prices
            if bitso_price > gate_price:
                # Buy on Gate.io, sell on Bitso
                spread_percent = ((bitso_price - gate_price) / gate_price) * 100
                buy_exchange = "Gate.io"
                sell_exchange = "Bitso"
                buy_price = gate_price
                sell_price = bitso_price
            else:
                # Buy on Bitso, sell on Gate.io
                spread_percent = ((gate_price - bitso_price) / bitso_price) * 100
                buy_exchange = "Bitso"
                sell_exchange = "Gate.io"
                buy_price = bitso_price
                sell_price = gate_price
            
            # Only consider opportunities above minimum spread
            if spread_percent >= self.min_spread_percent:
                return ArbitrageOpportunity(
                    symbol=bitso_pair,
                    buy_exchange=buy_exchange,
                    sell_exchange=sell_exchange,
                    buy_price=buy_price,
                    sell_price=sell_price,
                    spread_percent=spread_percent,
                    profit_potential=sell_price - buy_price,
                    timestamp=datetime.now()
                )
                
        except Exception as e:
            logger.error(f"Error calculating arbitrage for {bitso_pair}: {e}")
            
        return None
    
    def scan_opportunities(self):
        """Scan all pairs for arbitrage opportunities"""
        logger.info("Scanning for arbitrage opportunities...")
        
        opportunities = []
        for bitso_pair, gate_pair in self.common_pairs.items():
            opportunity = self.calculate_arbitrage_opportunity(bitso_pair, gate_pair)
            if opportunity:
                opportunities.append(opportunity)
                
        # Sort by spread percentage (highest first)
        opportunities.sort(key=lambda x: x.spread_percent, reverse=True)
        
        # Keep only top opportunities
        self.opportunities = opportunities[:self.max_opportunities]
        
        if self.opportunities:
            logger.info(f"Found {len(self.opportunities)} arbitrage opportunities")
            for opp in self.opportunities[:5]:  # Log top 5
                logger.info(f"{opp.symbol}: {opp.spread_percent:.2f}% spread "
                           f"(Buy on {opp.buy_exchange} @ {opp.buy_price:.4f}, "
                           f"Sell on {opp.sell_exchange} @ {opp.sell_price:.4f})")
        
    def monitor_loop(self):
        """Main monitoring loop"""
        logger.info("Starting arbitrage monitoring...")
        
        while self.running:
            try:
                self.scan_opportunities()
                time.sleep(self.update_interval)
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(10)  # Wait before retrying
                
    def start_monitoring(self):
        """Start the arbitrage monitoring"""
        if self.running:
            logger.warning("Monitoring already running")
            return
            
        # Find common pairs first
        self.common_pairs = self.find_common_pairs()
        
        if not self.common_pairs:
            logger.error("No common trading pairs found between exchanges")
            return
            
        self.running = True
        self.monitor_thread = threading.Thread(target=self.monitor_loop)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        
        logger.info("Arbitrage monitoring started")
        
    def stop_monitoring(self):
        """Stop the arbitrage monitoring"""
        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        logger.info("Arbitrage monitoring stopped")
        
    def get_status(self) -> Dict:
        """Get current bot status"""
        return {
            'running': self.running,
            'common_pairs': len(self.common_pairs),
            'opportunities_found': len(self.opportunities),
            'min_spread_percent': self.min_spread_percent,
            'update_interval': self.update_interval,
            'currency_conversion_enabled': self.apply_currency_conversion,
            'usd_mxn_rate': self.currency_converter.get_usd_mxn_rate(),
            'last_scan': datetime.now().isoformat() if self.opportunities else None
        }
        
    def get_opportunities(self) -> List[Dict]:
        """Get current arbitrage opportunities"""
        return [
            {
                'symbol': opp.symbol,
                'buy_exchange': opp.buy_exchange,
                'sell_exchange': opp.sell_exchange,
                'buy_price': opp.buy_price,
                'sell_price': opp.sell_price,
                'spread_percent': round(opp.spread_percent, 3),
                'profit_potential': round(opp.profit_potential, 6),
                'timestamp': opp.timestamp.isoformat()
            }
            for opp in self.opportunities
        ]

# Global bot instance
arbitrage_bot = None

def initialize_arbitrage_bot(bitso_key=None, bitso_secret=None, gate_key=None, gate_secret=None):
    """Initialize the arbitrage bot"""
    global arbitrage_bot
    arbitrage_bot = CrossExchangeArbitrageBot(bitso_key, bitso_secret, gate_key, gate_secret)
    return arbitrage_bot

if __name__ == "__main__":
    # Test the bot
    bot = CrossExchangeArbitrageBot()
    bot.start_monitoring()
    
    try:
        # Run for 5 minutes as test
        time.sleep(300)
    except KeyboardInterrupt:
        pass
    finally:
        bot.stop_monitoring()