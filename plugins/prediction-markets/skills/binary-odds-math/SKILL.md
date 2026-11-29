---
name: binary-odds-math
description: Get the money maths of binary prediction-market contracts right - price as implied probability, Kalshi and Polymarket taker fees (quadratic in price, Polymarket rates by market category, maker fees and rebates), expected value and break-even probability after fees, Kelly sizing for a contract that costs p and pays $1 (and why to use a fraction of it), converting sportsbook odds and removing the bookmaker's margin, and cross-venue arbitrage that only counts after fees and only if both markets resolve the same way. Includes a tested Decimal calculator. Use when someone asks whether a trade has edge, how big to bet, what fees cost, or whether a Kalshi-Polymarket price gap is a real arbitrage.
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/scripts/pm_math.py *)
---

# Binary contract maths

A YES contract costs `p` dollars and pays $1 if the event happens, so `p` is
the market's implied probability. Edge is your probability minus the price
**minus fees**, and fees are largest at 50 cents. Fee facts checked November
2026; sources in `reference.md`.

## Tool

```bash
python ${CLAUDE_SKILL_DIR}/scripts/pm_math.py fee --venue kalshi --price 0.40 --count 100
python ${CLAUDE_SKILL_DIR}/scripts/pm_math.py fee --venue polymarket --category sports --price 0.50 --count 100
python ${CLAUDE_SKILL_DIR}/scripts/pm_math.py ev --price 0.40 --prob 0.47 --count 100 --venue kalshi
python ${CLAUDE_SKILL_DIR}/scripts/pm_math.py kelly --price 0.40 --prob 0.47 --bankroll 5000 --fraction 0.25 --venue kalshi --count 100
python ${CLAUDE_SKILL_DIR}/scripts/pm_math.py arb --yes 0.41 --no 0.55 --count 200 --venue-yes kalshi --venue-no polymarket --rate-no 0.05
python ${CLAUDE_SKILL_DIR}/scripts/pm_math.py odds --american -150
python ${CLAUDE_SKILL_DIR}/scripts/pm_math.py devig 0.55 0.50
```

Prices in dollars (`0.40`, not `40`); counts may be fractional (Kalshi trades
in 0.01-contract steps). `--venue` is required (`none` for no fees);
`--category` applies to Polymarket only. Decimal arithmetic, input checks,
no network.

## Fees

| Venue | Taker fee per fill | Notes |
|---|---|---|
| Kalshi | `rate x C x P x (1 - P)`, rounded up to $0.000001, then your balance is rounded to its precision ($0.01 for most users, $0.0001 for direct members) with a per-order accumulator rebating the excess | 0.07 is the widely published taker rate (Kalshi's fee-schedule PDF could not be fetched for this check); each series has a `fee_type` (quadratic, with or without maker fees, flat) and a `fee_multiplier` from the series fee endpoint; maker fees apply on some series |
| Polymarket | `C x feeRate x p x (1 - p)`, 5 decimals | 0.05 for sports, finance, tech, election politics, combos, other and BTC 5/15-minute markets; 0.01 for other crypto, other politics, economics, culture, weather, mentions; 0 for geopolitics. Makers are never charged |
| Polymarket US | `0.0695 x C x P x (1 - P)` for API takers, to the cent (banker's rounding) | 70% rebated until 31 Dec 2026 |

- Read the fee parameters from the market or series endpoint when you trade;
  categories and multipliers change.
- The `P x (1 - P)` shape means the fee per contract peaks at 50 cents
  (Kalshi at 0.07: 1.75 cents) and is symmetric (30 and 70 cents cost the
  same).

## Edge and size

- **EV per contract** = `q - p - fee/C`. Break-even probability = `p + fee/C`.
  A 3-cent "edge" at 50 cents is mostly eaten by a 1.75-cent fee each way.
- **Kelly** for a contract costing `c` (price plus fee per contract) that pays
  $1: `f* = (q - c) / (1 - c)` of bankroll. Full Kelly assumes your `q` is
  exactly right; it never is. Use a quarter to a half, and cap exposure per
  event and per correlated group (one election, one game).
- Selling YES at `p` is buying NO at `1 - p`; run the same maths on the NO
  side with `1 - q`.
- **Calibration first**: if your 70% calls happen 60% of the time, every
  number above is wrong. Keep a forecast log with outcomes and check it.

## Odds from other sources

- American odds -150 means 60% implied, +150 means 40%; decimal 2.50 means 40%.
- A sportsbook's prices for one event add up to more than 100% (the
  overround). `devig` scales them to sum to 1 (proportional method); other
  methods (power, Shin) shift probability towards longshots differently.

## Cross-venue arbitrage

Buying YES on one venue and NO on another for less than $1 combined, after
both fees, locks a profit **only if both markets resolve the same way**.

- Rules differ: source, time zone, cut-off time, what counts (for example
  "announced" vs "takes effect"), and how ties or cancellations resolve.
  Read both rule sets in full (`resolution-compliance`).
- Money is locked until both settle; a disputed Polymarket resolution can take
  days. Count the cost of capital.
- A Polymarket market can resolve **50-50** (each share redeems for $0.50),
  which turns a hedged pair into a loss or a windfall.
- Both legs must fill: price each leg against its book (`orderbook-execution`)
  and plan for one leg filling and the other not.
- Check you may legally access both venues from where you are.
