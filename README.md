# Backtesting Research Pipeline

## Project Goal
Built a modular backtesting research pipeline using Python, Pandas and SQL to test multiple forex strategies across instruments.

## Workflow

Price Data
↓
Strategy
↓
Trade Engine
↓
SQL Storage
↓
In-sample testing
↓
Out-of-sample validation
↓
Robust pair selection

## Features

- Stateful trade simulation
- Multi-pair testing
- SQL database storage
- In-sample / out-of-sample testing
- Equity curve generation
- Strategy filtering workflow

## Tools Used

- Python
- Pandas
- SQLite
- Matplotlib
- SciPy

## Results

Found 4 pairs that remained positive in both in-sample and out-of-sample testing:

- EUR_JPY
- CHF_JPY
- NZD_JPY
- AUD_NZD

These were identified as candidates for future forward testing.

## Run Project

pip install -r requirements.txt

python main.py