from flask import Blueprint, request, jsonify
from typing import Dict, Any
import logging
from gate_bot_service import gate_bot

logger = logging.getLogger(__name__)

# Create Blueprint for Gate.io API routes
gate_api_bp = Blueprint('gate_api', __name__, url_prefix='/api/gate')

@gate_api_bp.route('/bot/status', methods=['GET'])
def get_bot_status():
    """Get current bot status"""
    try:
        status = gate_bot.get_status()
        return jsonify({
            'success': True,
            **status
        })
    except Exception as e:
        logger.error(f"Error getting bot status: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@gate_api_bp.route('/bot/start', methods=['POST'])
def start_bot():
    """Start the arbitrage bot"""
    try:
        data = request.get_json() or {}
        
        api_key = data.get('api_key')
        api_secret = data.get('api_secret')
        max_ltv = data.get('max_ltv', 0.75)
        min_ltv = data.get('min_ltv', 0.5)
        auto_rebalance = data.get('auto_rebalance', False)
        
        if not api_key or not api_secret:
            return jsonify({
                'success': False,
                'error': 'API key and secret are required'
            }), 400
        
        success = gate_bot.start_bot(
            api_key=api_key,
            api_secret=api_secret,
            max_ltv=max_ltv,
            min_ltv=min_ltv,
            auto_rebalance=auto_rebalance
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Gate.io bot started successfully',
                'status': gate_bot.get_status()
            })
        else:
            return jsonify({
                'success': False,
                'error': gate_bot.error_message or 'Failed to start bot'
            }), 400
            
    except Exception as e:
        logger.error(f"Error starting bot: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@gate_api_bp.route('/bot/stop', methods=['POST'])
def stop_bot():
    """Stop the arbitrage bot"""
    try:
        if gate_bot.stop_bot():
            return jsonify({
                'success': True,
                'message': 'Gate.io bot stopped successfully',
                'status': gate_bot.get_status()
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Bot was not running',
                'status': gate_bot.get_status()
            })
            
    except Exception as e:
        logger.error(f"Error stopping bot: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@gate_api_bp.route('/bot/positions', methods=['GET'])
def get_positions():
    """Get current margin positions"""
    try:
        positions = gate_bot.get_positions()
        return jsonify({
            'success': True,
            'positions': positions,
            'count': len(positions)
        })
    except Exception as e:
        logger.error(f"Error getting positions: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@gate_api_bp.route('/bot/opportunities', methods=['GET'])
def get_opportunities():
    """Get arbitrage opportunities"""
    try:
        opportunities = gate_bot.get_opportunities()
        return jsonify({
            'success': True,
            'opportunities': opportunities,
            'count': len(opportunities)
        })
    except Exception as e:
        logger.error(f"Error getting opportunities: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@gate_api_bp.route('/account/balances', methods=['GET'])
def get_account_balances():
    """Get account balances"""
    try:
        balances = gate_bot.account_balances if hasattr(gate_bot, 'account_balances') else {}
        return jsonify({
            'success': True,
            'balances': balances,
            'count': len(balances)
        })
    except Exception as e:
        logger.error(f"Error getting balances: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@gate_api_bp.route('/account/loans', methods=['GET'])
def get_loan_balances():
    """Get lending and borrowing positions"""
    try:
        lending = gate_bot.lending_positions if hasattr(gate_bot, 'lending_positions') else []
        borrowing = gate_bot.borrowing_positions if hasattr(gate_bot, 'borrowing_positions') else []
        
        return jsonify({
            'success': True,
            'lending_positions': lending,
            'borrowing_positions': borrowing,
            'lending_count': len(lending),
            'borrowing_count': len(borrowing)
        })
    except Exception as e:
        logger.error(f"Error getting loan balances: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@gate_api_bp.route('/bot/trade_history', methods=['GET'])
def get_trade_history():
    """Get trade history"""
    try:
        history = gate_bot.get_trade_history()
        return jsonify({
            'success': True,
            'trades': history,
            'count': len(history)
        })
    except Exception as e:
        logger.error(f"Error getting trade history: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@gate_api_bp.route('/bot/stats', methods=['GET'])
def get_stats():
    """Get bot statistics"""
    try:
        stats = gate_bot.get_stats()
        return jsonify({
            'success': True,
            'stats': stats
        })
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@gate_api_bp.route('/trade/execute', methods=['POST'])
def execute_trade():
    """Execute a manual arbitrage trade"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': 'No trade data provided'
            }), 400
        
        result = gate_bot.execute_manual_trade(data)
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
            
    except Exception as e:
        logger.error(f"Error executing trade: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@gate_api_bp.route('/position/rebalance', methods=['POST'])
def rebalance_position():
    """Rebalance a specific position"""
    try:
        data = request.get_json()
        if not data or not data.get('loan_id'):
            return jsonify({
                'success': False,
                'error': 'loan_id is required'
            }), 400
        
        result = gate_bot.rebalance_position(data['loan_id'])
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
            
    except Exception as e:
        logger.error(f"Error rebalancing position: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@gate_api_bp.route('/loans/available', methods=['GET'])
def get_available_loans():
    """Get available loan products"""
    try:
        loans = gate_bot.available_loans
        return jsonify({
            'success': True,
            'loans': loans,
            'count': len(loans)
        })
    except Exception as e:
        logger.error(f"Error getting available loans: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500