"""
API routes for Triangular Arbitrage Bot
"""

from flask import Blueprint, jsonify, request
import logging
from datetime import datetime
from triangular_arbitrage import initialize_triangular_bot

# Create Blueprint
triangular_api_bp = Blueprint('triangular_api', __name__, url_prefix='/api/triangular')

# Setup logging
logger = logging.getLogger(__name__)

# Global bot instance
triangular_bot = None

@triangular_api_bp.route('/start', methods=['POST'])
def start_triangular_bot():
    """Start the triangular arbitrage bot"""
    global triangular_bot
    
    try:
        request_data = request.get_json() or {}
        
        # Get API credentials from request
        gate_key = request_data.get('gate_api_key')
        gate_secret = request_data.get('gate_api_secret')
        
        # Initialize bot
        triangular_bot = initialize_triangular_bot(gate_key, gate_secret)
        
        # Configure bot settings
        if 'min_profit_percent' in request_data:
            triangular_bot.min_profit_percent = float(request_data['min_profit_percent'])
        if 'update_interval' in request_data:
            triangular_bot.update_interval = int(request_data['update_interval'])
        if 'max_opportunities' in request_data:
            triangular_bot.max_opportunities = int(request_data['max_opportunities'])
        if 'trading_amount' in request_data:
            triangular_bot.trading_amount = float(request_data['trading_amount'])
        
        # Start monitoring
        triangular_bot.start_monitoring()
        
        return jsonify({
            'success': True,
            'message': 'Triangular arbitrage bot started successfully',
            'status': triangular_bot.get_status()
        })
        
    except Exception as e:
        logger.error(f"Error starting triangular bot: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@triangular_api_bp.route('/stop', methods=['POST'])
def stop_triangular_bot():
    """Stop the triangular arbitrage bot"""
    global triangular_bot
    
    try:
        if triangular_bot:
            triangular_bot.stop_monitoring()
            
        return jsonify({
            'success': True,
            'message': 'Triangular arbitrage bot stopped successfully'
        })
        
    except Exception as e:
        logger.error(f"Error stopping triangular bot: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@triangular_api_bp.route('/status', methods=['GET'])
def get_triangular_status():
    """Get triangular arbitrage bot status"""
    global triangular_bot
    
    try:
        if not triangular_bot:
            return jsonify({
                'success': True,
                'status': {
                    'running': False,
                    'initialized': False,
                    'message': 'Bot not initialized'
                }
            })
            
        status = triangular_bot.get_status()
        return jsonify({
            'success': True,
            'status': status
        })
        
    except Exception as e:
        logger.error(f"Error getting triangular status: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@triangular_api_bp.route('/opportunities', methods=['GET'])
def get_triangular_opportunities():
    """Get current triangular arbitrage opportunities"""
    global triangular_bot
    
    try:
        if not triangular_bot:
            return jsonify({
                'success': False,
                'error': 'Bot not initialized'
            }), 400
            
        opportunities = triangular_bot.get_opportunities()
        
        return jsonify({
            'success': True,
            'opportunities': opportunities,
            'count': len(opportunities),
            'timestamp': triangular_bot.opportunities[0].timestamp.isoformat() if triangular_bot.opportunities else None
        })
        
    except Exception as e:
        logger.error(f"Error getting triangular opportunities: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@triangular_api_bp.route('/triangles', methods=['GET'])
def get_triangles():
    """Get available triangular combinations"""
    global triangular_bot
    
    try:
        if not triangular_bot:
            return jsonify({
                'success': False,
                'error': 'Bot not initialized'
            }), 400
            
        return jsonify({
            'success': True,
            'triangles': triangular_bot.triangles,
            'count': len(triangular_bot.triangles)
        })
        
    except Exception as e:
        logger.error(f"Error getting triangles: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@triangular_api_bp.route('/config', methods=['POST'])
def update_triangular_config():
    """Update triangular arbitrage bot configuration"""
    global triangular_bot
    
    try:
        if not triangular_bot:
            return jsonify({
                'success': False,
                'error': 'Bot not initialized'
            }), 400
            
        request_data = request.get_json() or {}
        
        # Update configuration
        if 'min_profit_percent' in request_data:
            triangular_bot.min_profit_percent = float(request_data['min_profit_percent'])
        if 'update_interval' in request_data:
            triangular_bot.update_interval = int(request_data['update_interval'])
        if 'max_opportunities' in request_data:
            triangular_bot.max_opportunities = int(request_data['max_opportunities'])
        if 'trading_amount' in request_data:
            triangular_bot.trading_amount = float(request_data['trading_amount'])
            
        return jsonify({
            'success': True,
            'message': 'Configuration updated successfully',
            'config': {
                'min_profit_percent': triangular_bot.min_profit_percent,
                'update_interval': triangular_bot.update_interval,
                'max_opportunities': triangular_bot.max_opportunities,
                'trading_amount': triangular_bot.trading_amount
            }
        })
        
    except Exception as e:
        logger.error(f"Error updating triangular config: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@triangular_api_bp.route('/manual-scan', methods=['POST'])
def manual_triangular_scan():
    """Manually trigger a triangular arbitrage scan"""
    global triangular_bot
    
    try:
        if not triangular_bot:
            return jsonify({
                'success': False,
                'error': 'Bot not initialized'
            }), 400
            
        triangular_bot.scan_triangular_opportunities()
        opportunities = triangular_bot.get_opportunities()
        
        return jsonify({
            'success': True,
            'message': 'Manual triangular scan completed',
            'opportunities': opportunities,
            'count': len(opportunities)
        })
        
    except Exception as e:
        logger.error(f"Error in manual triangular scan: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@triangular_api_bp.route('/strategy/<triangle_name>', methods=['GET'])
def get_triangle_strategy(triangle_name):
    """Get detailed trading strategy for a specific triangle"""
    global triangular_bot
    
    try:
        if not triangular_bot:
            return jsonify({
                'success': False,
                'error': 'Bot not initialized'
            }), 400
            
        # Find the opportunity
        opportunity = None
        for opp in triangular_bot.opportunities:
            if opp.triangle_name == triangle_name:
                opportunity = opp
                break
                
        if not opportunity:
            return jsonify({
                'success': False,
                'error': f'No opportunity found for triangle {triangle_name}'
            }), 404
            
        strategy = triangular_bot.get_trading_strategy(opportunity)
        
        return jsonify({
            'success': True,
            'triangle_name': triangle_name,
            'strategy': strategy,
            'opportunity': {
                'profit_percent': opportunity.profit_percent,
                'profit_amount': opportunity.profit_amount,
                'actual_price': opportunity.actual_price,
                'theoretical_price': opportunity.theoretical_price
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting triangle strategy: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@triangular_api_bp.route("/execute", methods=["POST"])
def execute_triangular_trade():
    """Execute a triangular arbitrage trade (simulation)"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"success": False, "error": "No data provided"})
        
        triangle_name = data.get("triangle_name")
        trading_pairs = data.get("trading_pairs", [])
        strategy = data.get("strategy")
        expected_profit = data.get("expected_profit", 0)
        
        if not all([triangle_name, trading_pairs, strategy]):
            return jsonify({"success": False, "error": "Missing required parameters"})
        
        # Simulate trade execution with current market prices
        execution_result = simulate_trade_execution(triangle_name, trading_pairs, strategy, expected_profit)
        
        return jsonify({
            "success": True,
            "message": f"Trade executed for {triangle_name}",
            "execution_result": execution_result["summary"],
            "actual_profit": execution_result.get("actual_profit"),
            "execution_details": execution_result.get("details"),
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error executing triangular trade: {e}")
        return jsonify({"success": False, "error": str(e)})

def simulate_trade_execution(triangle_name, trading_pairs, strategy, expected_profit):
    """Simulate the execution of a triangular arbitrage trade"""
    try:
        import requests
        
        # Get current market prices for all pairs
        current_prices = {}
        for pair in trading_pairs:
            try:
                response = requests.get(f"https://api.gateio.ws/api/v4/spot/tickers?currency_pair={pair}", timeout=5)
                if response.status_code == 200:
                    data = response.json()[0]
                    current_prices[pair] = {
                        "bid": float(data["highest_bid"]),
                        "ask": float(data["lowest_ask"]),
                        "last": float(data["last"])
                    }
            except Exception as e:
                logger.warning(f"Could not get price for {pair}: {e}")
        
        if len(current_prices) != len(trading_pairs):
            return {
                "summary": "Execution failed - could not get all market prices",
                "actual_profit": 0,
                "details": "Some trading pairs are unavailable"
            }
        
        # Simulate execution based on strategy
        initial_capital = 50  # Using $50 as configured
        execution_steps = []
        
        if strategy == "buy_base_direct":
            # Direct buy strategy
            pair = trading_pairs[0]  # BTC_USDT
            buy_price = current_prices[pair]["ask"]
            btc_amount = initial_capital / buy_price
            
            # Calculate final value at theoretical price
            theoretical_value = btc_amount * (buy_price + abs(expected_profit))
            actual_profit = theoretical_value - initial_capital
            
            summary = f"Bought {btc_amount:.8f} BTC at ${buy_price:.2f}. Expected convergence profit: ${actual_profit:.4f}"
            execution_steps = [f"Buy {btc_amount:.8f} BTC with ${initial_capital} at ${buy_price:.2f}"]
            
        else:
            # Triangular cycle execution
            current_amount = initial_capital
            
            # Step 1: Buy intermediate currency
            pair1 = trading_pairs[2]  # ETH_USDT or LTC_USDT
            buy_price1 = current_prices[pair1]["ask"]
            intermediate_amount = current_amount / buy_price1
            pair_currency = pair1.split("_")[0]
            execution_steps.append(f"Buy {intermediate_amount:.6f} {pair_currency} at ${buy_price1:.2f}")
            
            # Step 2: Sell intermediate for BTC
            pair2 = trading_pairs[1]  # ETH_BTC or LTC_BTC  
            sell_price2 = current_prices[pair2]["bid"]
            btc_amount = intermediate_amount * sell_price2
            execution_steps.append(f"Sell for {btc_amount:.8f} BTC at {sell_price2:.6f}")
            
            # Step 3: Sell BTC for USDT
            pair3 = trading_pairs[0]  # BTC_USDT
            sell_price3 = current_prices[pair3]["bid"]
            final_amount = btc_amount * sell_price3
            execution_steps.append(f"Sell BTC for ${final_amount:.4f} at ${sell_price3:.2f}")
            
            actual_profit = final_amount - initial_capital
            summary = f"Triangular cycle completed. Initial: ${initial_capital}, Final: ${final_amount:.4f}, Profit: ${actual_profit:.4f}"
        
        return {
            "summary": summary,
            "actual_profit": actual_profit,
            "details": {
                "initial_capital": initial_capital,
                "execution_method": strategy,
                "current_prices": current_prices,
                "steps": execution_steps
            }
        }
        
    except Exception as e:
        logger.error(f"Error in trade simulation: {e}")
        return {
            "summary": f"Execution simulation failed: {str(e)}",
            "actual_profit": 0,
            "details": "Error during simulation"
        }

