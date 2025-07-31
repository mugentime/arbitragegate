# Binance Flexible Loan Arbitrage Bot

A Flask-based web application for monitoring and managing Binance flexible loan arbitrage operations with real-time dashboard and manual controls.

## Features

- **Real-time Monitoring**: Live dashboard showing loan positions, LTV ratios, and performance metrics
- **Automated Arbitrage**: Bot identifies and executes profitable arbitrage opportunities
- **Manual Controls**: Manual arbitrage execution and position rebalancing
- **Risk Management**: Automatic LTV monitoring with configurable thresholds
- **Geographic Handling**: Automatically switches to demo mode if Binance API is restricted
- **Professional UI**: Responsive Bootstrap-based interface with real-time updates

## Local Deployment

### Prerequisites

- Python 3.8 or higher
- Binance API credentials (optional - will run in demo mode without them)

### Installation

1. **Clone or download the project files**

2. **Install dependencies**:
   ```bash
   pip install flask flask-cors python-binance psutil gunicorn requests cryptography
   ```

3. **Set up environment variables** (optional):
   ```bash
   export BINANCE_API_KEY="your_api_key_here"
   export BINANCE_API_SECRET="your_api_secret_here"
   export USE_TESTNET="false"
   ```

4. **Run the application**:
   ```bash
   # Using Gunicorn (recommended for production)
   gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app

   # Or using Flask development server
   python main.py
   ```

5. **Access the dashboard**:
   Open your browser and go to `http://localhost:5000`

### Configuration Options

You can configure the bot using environment variables:

- `BINANCE_API_KEY`: Your Binance API key
- `BINANCE_API_SECRET`: Your Binance API secret
- `USE_TESTNET`: Set to "true" to use Binance testnet
- `AUTO_START_BOT`: Set to "true" to automatically start the bot on startup
- `DEFAULT_MAX_LTV`: Maximum LTV threshold (default: 0.75)
- `DEFAULT_MIN_LTV`: Minimum LTV threshold (default: 0.50)
- `UPDATE_INTERVAL`: Bot update interval in seconds (default: 60)

### Docker Deployment (Optional)

Create a `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "main:app"]
```

Create `requirements.txt`:
```
flask==2.3.3
flask-cors==4.0.0
python-binance==1.0.19
psutil==5.9.6
gunicorn==21.2.0
requests==2.31.0
cryptography==41.0.7
```

Build and run:
```bash
docker build -t binance-arbitrage-bot .
docker run -p 5000:5000 -e BINANCE_API_KEY=your_key -e BINANCE_API_SECRET=your_secret binance-arbitrage-bot
```

## API Endpoints

### Bot Control
- `POST /api/bot/start` - Start the arbitrage bot
- `POST /api/bot/stop` - Stop the arbitrage bot
- `GET /api/bot/status` - Get bot status

### Data Endpoints
- `GET /api/flexible-loans/positions` - Get current loan positions
- `GET /api/flexible-loans/available` - Get available loan products
- `GET /api/flexible-loans/collaterals` - Get collateral data

### Strategy Endpoints
- `GET /api/strategy/analysis` - Get strategy analysis
- `GET /api/strategy/opportunities` - Get arbitrage opportunities
- `POST /api/strategy/manual-arbitrage` - Execute manual arbitrage
- `POST /api/strategy/manual-rebalance` - Execute manual rebalance

## Security Considerations

- Store API credentials securely using environment variables
- Use HTTPS in production
- Implement proper authentication for the web interface
- Regular security audits of dependencies

## Troubleshooting

### Geographic Restrictions
If you see "Geographic restriction detected", the bot will automatically switch to demo mode. To use with real data, deploy to a server in a region where Binance is available.

### API Permission Errors
Ensure your Binance API key has the following permissions:
- Enable Spot & Margin Trading
- Enable Futures (if using futures arbitrage)

### Connection Issues
- Check your internet connection
- Verify API credentials are correct
- Ensure Binance services are not under maintenance

## License

This project is for educational purposes. Use at your own risk when trading with real funds.