# replit.md

## Overview

This is a Binance Flexible Loan Arbitrage Bot - a Flask-based web application that automates cryptocurrency loan arbitrage operations on Binance. The bot monitors flexible loan positions, manages LTV (Loan-to-Value) ratios, and executes profitable arbitrage opportunities through optimal collateral management.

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

- **Flask Application** (`app.py`): Main application entry point with route definitions and middleware setup
- **Bot Service** (`bot_service.py`): Core business logic for arbitrage operations, position management, and Binance API integration
- **API Routes** (`api_routes.py`): RESTful endpoints for bot control and status
- **Configuration** (`config.py`): Environment-based configuration management
- **Main Entry** (`main.py`): Application startup script

### Frontend Components

- **Dashboard Template** (`templates/dashboard.html`): Bootstrap-based responsive web interface
- **Static Assets**: CSS styling and JavaScript for real-time updates
- **Chart Utilities** (`static/js/chart-utils.js`): Performance visualization components
- **Dashboard Logic** (`static/js/dashboard.js`): Frontend state management and API interactions

### External Integration

- **Binance API**: Integration through the `python-binance` library for:
  - Flexible loan position monitoring
  - LTV ratio tracking
  - Arbitrage execution
  - Account balance management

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