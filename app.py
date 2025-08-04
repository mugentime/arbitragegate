import os
import logging
from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix
from gate_bot_service import gate_bot
from gate_api_routes import gate_api_bp
from arbitrage_api_routes import arbitrage_api_bp
from triangular_api_routes import triangular_api_bp

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Enable CORS for API endpoints
CORS(app)

# Register Gate.io API blueprint only
app.register_blueprint(gate_api_bp)
app.register_blueprint(arbitrage_api_bp)
app.register_blueprint(triangular_api_bp)

@app.route('/')
def index():
    """Main index page with navigation to different arbitrage strategies"""
    return render_template('index.html')

@app.route('/arbitrage')
def arbitrage_dashboard():
    """Cross-exchange arbitrage dashboard"""
    return render_template('arbitrage_dashboard.html')

@app.route('/triangular')
def triangular_dashboard():
    """Triangular arbitrage dashboard"""
    return render_template('triangular_dashboard.html')

@app.route('/gate')
def gate_dashboard():
    """Gate.io cross-collateral arbitrage dashboard"""
    return render_template('gate_dashboard.html')

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'gate_bot_status': gate_bot.get_status(),
        'timestamp': gate_bot.get_current_time()
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logger.info("Starting Gate.io Cross-Collateral Lending Arbitrage Bot")
    app.run(host='0.0.0.0', port=5000, debug=True)
