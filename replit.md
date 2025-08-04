# replit.md

## Overview

This is a comprehensive cryptocurrency arbitrage platform featuring three distinct strategies:

1. **Triangular Arbitrage Bot** (Primary) - Exploits price differences across three currency pairs in triangular cycles (e.g., BTC/USDT → ETH/BTC → ETH/USDT) to generate profit from pricing inefficiencies within a single exchange.

2. **Cross-Exchange Arbitrage Bot** (Secondary) - Monitors price differences between Bitso.com and Gate.io exchanges to identify profitable arbitrage opportunities with proper MXN/USD currency conversion handling.

3. **Gate.io Cross-Collateral Lending Bot** (Tertiary) - Originally designed for internal Gate.io lending arbitrage but limited by API restrictions requiring manual loan management through web interface.

The platform now prioritizes triangular arbitrage due to its ability to exploit intra-exchange inefficiencies without cross-exchange transfer delays or currency conversion complexities.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

The application follows a traditional web application architecture with a Flask backend serving both API endpoints and a web dashboard. The system is designed as a single-node application with the following key architectural patterns:

1. **MVC Pattern**: Flask app with clear separation between routes, business logic, and templates
2. **Service Layer**: Bot operations are encapsulated in a dedicated `BotService` class
3. **RESTful API**: Clean API endpoints for bot control and data retrieval
4. **Real-time Updates**: JavaScript-based dashboard with periodic data refresh
5. **Configuration Management**: Environment-based configuration system

## Key Components

### Backend Components

- **Flask Application** (`app.py`): Main application entry point with dual-arbitrage support
- **Triangular Arbitrage Bot** (`triangular_arbitrage.py`): Primary arbitrage logic for intra-exchange triangular opportunities
- **Triangular API Routes** (`triangular_api_routes.py`): RESTful endpoints for triangular arbitrage control
- **Cross-Exchange Arbitrage Bot** (`bitso_gate_arbitrage.py`): Secondary arbitrage logic between Bitso and Gate.io with currency conversion
- **Arbitrage API Routes** (`arbitrage_api_routes.py`): RESTful endpoints for cross-exchange arbitrage control
- **Gate.io Bot Service** (`gate_bot_service.py`): Secondary cross-collateral lending arbitrage (API-limited)
- **Gate.io API Routes** (`gate_api_routes.py`): RESTful endpoints for Gate.io lending bot
- **Currency Converter**: Real-time USD/MXN exchange rate handling for accurate arbitrage detection
- **Configuration** (`config.py`): Environment-based configuration management
- **Main Entry** (`main.py`): Application startup script

### Frontend Components

- **Triangular Arbitrage Dashboard** (`templates/triangular_dashboard.html`): Primary interface for triangular arbitrage monitoring
- **Cross-Exchange Arbitrage Dashboard** (`templates/arbitrage_dashboard.html`): Secondary interface for Bitso-Gate.io arbitrage monitoring
- **Gate.io Dashboard** (`templates/gate_dashboard.html`): Secondary interface for lending arbitrage (limited functionality)
- **Static Assets**: CSS styling and JavaScript for real-time updates
- **Chart Utilities** (`static/js/chart-utils.js`): Performance visualization components
- **Dashboard Logic**: Frontend state management with currency conversion controls

### External Integration

- **Bitso API**: Primary exchange integration for Mexican market with MXN pairs
  - Public market data access (no authentication required for price monitoring)
  - Support for BTC, ETH, LTC, XRP, BCH, BAT, MANA, DAI, USDC trading pairs
  - MXN-denominated pricing requiring currency conversion

- **Gate.io API**: Secondary exchange integration through the `gate-api` library for:
  - USDT-based trading pairs for price comparison
  - Cross-collateral lending and borrowing (limited API access)
  - Unified account management
  - No geographic restrictions

- **Currency Conversion APIs**: Real-time USD/MXN exchange rates from multiple sources:
  - ExchangeRate-API
  - Fixer.io
  - Fallback rate protection

## Data Flow

1. **Configuration Loading**: App loads settings from environment variables or defaults
2. **Bot Initialization**: BotService initializes Binance client with API credentials
3. **Real-time Monitoring**: Background thread monitors loan positions and calculates LTV ratios
4. **Arbitrage Detection**: Bot identifies profitable opportunities based on configurable thresholds
5. **Risk Management**: Automatic position adjustments when LTV approaches danger zones
6. **Web Interface**: Dashboard provides real-time status, controls, and performance metrics

## External Dependencies

### Core Dependencies
- **Flask**: Web framework for API and dashboard
- **python-binance**: Official Binance API client
- **Flask-CORS**: Cross-origin resource sharing support

### Frontend Dependencies
- **Bootstrap 5**: UI framework for responsive design
- **Chart.js**: Performance visualization
- **Font Awesome**: Icon library

### Infrastructure Dependencies
- **Environment Variables**: For API credentials and configuration
- **Threading**: For background bot operations
- **Logging**: Comprehensive error tracking and debugging

## Deployment Strategy

The application is designed for simple deployment with the following characteristics:

1. **Single Process**: All components run in one Flask application
2. **Environment Configuration**: Uses environment variables for sensitive data
3. **Development Mode**: Built-in Flask development server for testing
4. **Production Ready**: Includes proper error handling, logging, and security measures

### Key Configuration Options
- **Binance API Credentials**: Required for live trading
- **LTV Thresholds**: Configurable risk management parameters
- **Auto-start Options**: Can automatically initialize and start bot
- **Testnet Support**: Can run against Binance testnet for development

### Security Considerations
- API credentials stored in environment variables
- CORS protection for web interface
- Input validation on all API endpoints
- Error handling prevents credential exposure

The architecture prioritizes simplicity and reliability while providing comprehensive arbitrage functionality and real-time monitoring capabilities.