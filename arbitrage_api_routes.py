"""
API routes for Bitso-Gate.io Cross-Exchange Arbitrage Bot
"""

from flask import Blueprint, jsonify, request
import logging
from bitso_gate_arbitrage import initialize_arbitrage_bot

# Create Blueprint
arbitrage_api_bp = Blueprint('arbitrage_api', __name__, url_prefix='/api/arbitrage')

# Setup logging
logger = logging.getLogger(__name__)

# Global bot instance
arbitrage_bot = None

@arbitrage_api_bp.route('/start', methods=['POST'])
def start_arbitrage_bot():
    """Start the cross-exchange arbitrage bot"""
    global arbitrage_bot
    
    try:
        request_data = request.get_json() or {}
        
        # Get API credentials from request
        bitso_key = request_data.get('bitso_api_key')
        bitso_secret = request_data.get('bitso_api_secret')
        gate_key = request_data.get('gate_api_key')
        gate_secret = request_data.get('gate_api_secret')
        
        # Initialize bot
        arbitrage_bot = initialize_arbitrage_bot(bitso_key, bitso_secret, gate_key, gate_secret)
        
        # Configure bot settings
        if 'min_spread_percent' in request_data:
            arbitrage_bot.min_spread_percent = float(request_data['min_spread_percent'])
        if 'update_interval' in request_data:
            arbitrage_bot.update_interval = int(request_data['update_interval'])
        if 'max_opportunities' in request_data:
            arbitrage_bot.max_opportunities = int(request_data['max_opportunities'])
        if 'apply_currency_conversion' in request_data:
            arbitrage_bot.apply_currency_conversion = bool(request_data['apply_currency_conversion'])
        
        # Start monitoring
        arbitrage_bot.start_monitoring()
        
        return jsonify({
            'success': True,
            'message': 'Cross-exchange arbitrage bot started successfully',
            'status': arbitrage_bot.get_status()
        })
        
    except Exception as e:
        logger.error(f"Error starting arbitrage bot: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@arbitrage_api_bp.route('/stop', methods=['POST'])
def stop_arbitrage_bot():
    """Stop the arbitrage bot"""
    global arbitrage_bot
    
    try:
        if arbitrage_bot:
            arbitrage_bot.stop_monitoring()
            
        return jsonify({
            'success': True,
            'message': 'Arbitrage bot stopped successfully'
        })
        
    except Exception as e:
        logger.error(f"Error stopping arbitrage bot: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@arbitrage_api_bp.route('/status', methods=['GET'])
def get_arbitrage_status():
    """Get arbitrage bot status"""
    global arbitrage_bot
    
    try:
        if not arbitrage_bot:
            return jsonify({
                'success': True,
                'status': {
                    'running': False,
                    'initialized': False,
                    'message': 'Bot not initialized'
                }
            })
            
        status = arbitrage_bot.get_status()
        return jsonify({
            'success': True,
            'status': status
        })
        
    except Exception as e:
        logger.error(f"Error getting arbitrage status: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@arbitrage_api_bp.route('/opportunities', methods=['GET'])
def get_arbitrage_opportunities():
    """Get current arbitrage opportunities"""
    global arbitrage_bot
    
    try:
        if not arbitrage_bot:
            return jsonify({
                'success': False,
                'error': 'Bot not initialized'
            }), 400
            
        opportunities = arbitrage_bot.get_opportunities()
        
        return jsonify({
            'success': True,
            'opportunities': opportunities,
            'count': len(opportunities),
            'timestamp': arbitrage_bot.opportunities[0].timestamp.isoformat() if arbitrage_bot.opportunities else None
        })
        
    except Exception as e:
        logger.error(f"Error getting opportunities: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@arbitrage_api_bp.route('/pairs', methods=['GET'])
def get_common_pairs():
    """Get common trading pairs between exchanges"""
    global arbitrage_bot
    
    try:
        if not arbitrage_bot:
            return jsonify({
                'success': False,
                'error': 'Bot not initialized'
            }), 400
            
        return jsonify({
            'success': True,
            'common_pairs': arbitrage_bot.common_pairs,
            'count': len(arbitrage_bot.common_pairs)
        })
        
    except Exception as e:
        logger.error(f"Error getting common pairs: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@arbitrage_api_bp.route('/config', methods=['POST'])
def update_arbitrage_config():
    """Update arbitrage bot configuration"""
    global arbitrage_bot
    
    try:
        if not arbitrage_bot:
            return jsonify({
                'success': False,
                'error': 'Bot not initialized'
            }), 400
            
        request_data = request.get_json() or {}
        
        # Update configuration
        if 'min_spread_percent' in request_data:
            arbitrage_bot.min_spread_percent = float(request_data['min_spread_percent'])
        if 'update_interval' in request_data:
            arbitrage_bot.update_interval = int(request_data['update_interval'])
        if 'max_opportunities' in request_data:
            arbitrage_bot.max_opportunities = int(request_data['max_opportunities'])
        if 'apply_currency_conversion' in request_data:
            arbitrage_bot.apply_currency_conversion = bool(request_data['apply_currency_conversion'])
            
        return jsonify({
            'success': True,
            'message': 'Configuration updated successfully',
            'config': {
                'min_spread_percent': arbitrage_bot.min_spread_percent,
                'update_interval': arbitrage_bot.update_interval,
                'max_opportunities': arbitrage_bot.max_opportunities,
                'apply_currency_conversion': arbitrage_bot.apply_currency_conversion
            }
        })
        
    except Exception as e:
        logger.error(f"Error updating config: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@arbitrage_api_bp.route('/exchanges/bitso/ticker/<book>', methods=['GET'])
def get_bitso_ticker(book):
    """Get Bitso ticker data for a specific book"""
    global arbitrage_bot
    
    try:
        if not arbitrage_bot:
            return jsonify({
                'success': False,
                'error': 'Bot not initialized'
            }), 400
            
        ticker = arbitrage_bot.bitso.get_ticker(book)
        
        if ticker:
            return jsonify({
                'success': True,
                'exchange': 'Bitso',
                'book': book,
                'ticker': ticker
            })
        else:
            return jsonify({
                'success': False,
                'error': f'No ticker data found for {book}'
            }), 404
            
    except Exception as e:
        logger.error(f"Error getting Bitso ticker: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@arbitrage_api_bp.route('/exchanges/gate/ticker/<pair>', methods=['GET'])
def get_gate_ticker(pair):
    """Get Gate.io ticker data for a specific pair"""
    global arbitrage_bot
    
    try:
        if not arbitrage_bot:
            return jsonify({
                'success': False,
                'error': 'Bot not initialized'
            }), 400
            
        ticker = arbitrage_bot.gate.get_ticker(pair)
        
        if ticker:
            return jsonify({
                'success': True,
                'exchange': 'Gate.io',
                'pair': pair,
                'ticker': ticker
            })
        else:
            return jsonify({
                'success': False,
                'error': f'No ticker data found for {pair}'
            }), 404
            
    except Exception as e:
        logger.error(f"Error getting Gate.io ticker: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@arbitrage_api_bp.route('/manual-scan', methods=['POST'])
def manual_scan():
    """Manually trigger an opportunity scan"""
    global arbitrage_bot
    
    try:
        if not arbitrage_bot:
            return jsonify({
                'success': False,
                'error': 'Bot not initialized'
            }), 400
            
        arbitrage_bot.scan_opportunities()
        opportunities = arbitrage_bot.get_opportunities()
        
        return jsonify({
            'success': True,
            'message': 'Manual scan completed',
            'opportunities': opportunities,
            'count': len(opportunities)
        })
        
    except Exception as e:
        logger.error(f"Error in manual scan: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500