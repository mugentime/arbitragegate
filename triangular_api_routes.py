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

@triangular_api_bp.route('/execute/<int:opportunity_index>', methods=['POST'])
def execute_real_triangular_trade(opportunity_index):
    """Execute REAL triangular arbitrage trade - NO SIMULATION"""
    global triangular_bot
    
    try:
        if not triangular_bot:
            return jsonify({
                'success': False,
                'error': 'Triangular bot not initialized'
            }), 400
            
        if not triangular_bot.spot_api:
            return jsonify({
                'success': False,
                'error': 'Gate.io API credentials required for real trading'
            }), 400
        
        logger.info(f"EXECUTING REAL TRIANGULAR ARBITRAGE for opportunity index: {opportunity_index}")
        
        result = triangular_bot.execute_triangular_arbitrage(opportunity_index)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error executing real triangular trade: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
