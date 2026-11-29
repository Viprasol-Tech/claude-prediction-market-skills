# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-11-29

### Added
- `prediction-markets` Claude Code plugin with 6 skills: `kalshi-api`,
  `polymarket-clob`, `binary-odds-math`, `orderbook-execution`,
  `market-making`, `resolution-compliance`.
- `pm_math.py`: Kalshi, Polymarket and Polymarket US fees, EV and break-even,
  Kelly sizing, cross-venue arbitrage, odds conversion and de-vig (Decimal).
- `book.py`: Kalshi bids-only and Polymarket books, walk-the-book fill pricing,
  tick-grid checks.
