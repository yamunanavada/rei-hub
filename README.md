# Real Estate Investment Intelligence Dashboard

A Streamlit-based dashboard that evaluates real estate properties using the RentCast API against Market Vital Signs with a traffic light system (Green/Yellow/Red).

## Features

- **Traffic Light System**: Visual indicators for Market Grade, Cap Rate, and Rent-to-Price ratios
- **Market Analysis**: Population and job growth data for multiple cities
- **Stress Testing**: Adjustable vacancy rates and maintenance/CapEx percentages
- **Financial Calculations**: Automated cap rate and cash flow calculations
- **Interactive Charts**: Visual comparison of job growth vs national average

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
streamlit run app.py
```

## Usage

1. Enter your RentCast API Key in the sidebar (password field)
2. Enter a property address (full address format recommended)
3. Adjust stress testing parameters:
   - Vacancy Rate (default: 8%)
   - Maintenance & CapEx (default: 15%)
4. Click "Analyze Property" to evaluate the investment

## Market Vital Signs (2026 Benchmarks)

- **Market Grade**: 
  - Green: Population Growth > 1.5% AND Job Growth > 2.0%
  - Yellow: One condition met
  - Red: Neither condition met

- **Property Cap Rate**: 
  - Green: > 6.5%
  - Yellow: 5.0-6.5%
  - Red: < 5.0%

- **Rent-to-Price Ratio**: 
  - Green: > 0.7%
  - Red: ≤ 0.7%

## Financial Calculations

**Cap Rate Formula:**
```
Cap Rate = (Monthly Rent × 12 × (1 - Stress Test %)) / Property Value
```

Where Stress Test % = Vacancy Rate + Maintenance & CapEx

**Net Monthly Cash Flow:**
```
Net Cash Flow = Monthly Rent × (1 - Stress Test %)
```

## Market Data

The dashboard includes pre-loaded market data for:
- Austin, TX
- Tampa, FL
- Raleigh, NC
- Phoenix, AZ
- Nashville, TN

## API Requirements

You'll need a RentCast API key to use this application. Sign up at [RentCast](https://rentcast.io) to get your API key.

## Notes

- The application makes calls to RentCast's `/properties` and `/avm/value` endpoints
- Error handling is implemented for API failures and missing data
- All financial calculations include detailed comments in the code
