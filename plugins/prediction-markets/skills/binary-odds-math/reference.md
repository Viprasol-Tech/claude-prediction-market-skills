# Sources (checked November 2026)

- Polymarket fees (formula, category rates, makers never charged): https://docs.polymarket.com/trading/fees
- Polymarket maker rebates: https://docs.polymarket.com/programs/maker-rebates
- Polymarket US fees (0.0695 API taker coefficient, 70% rebate to 2026-12-31): https://docs.polymarket.us/fees
- Kalshi fee rounding (up to $0.000001, fee accumulator): https://docs.kalshi.com/getting_started/fee_rounding
- Kalshi series fee changes (`fee_type`, `fee_multiplier`): https://docs.kalshi.com/api-reference/exchange/get-series-fee-changes
- Kalshi fees help article and fee schedule: https://help.kalshi.com/en/articles/13823805-fees and https://kalshi.com/docs/kalshi-fee-schedule.pdf
- Kelly, J. L. (1956). A New Interpretation of Information Rate. *Bell System Technical Journal* 35(4).

Not verified: Kalshi's taker coefficient 0.07 (and maker 0.0175) come from
widely published secondary sources; the fee-schedule PDF could not be
fetched for this check. `pm_math.py` takes `--rate` so you can use the
current figure.
