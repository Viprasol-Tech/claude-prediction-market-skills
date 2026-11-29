---
name: market-making
description: Design a prediction-market market-making bot that survives - quoting both sides around a fair value, inventory skew and position caps, why spreads must cover fees and adverse selection, when to pull quotes (news, scheduled releases, live sports, the last minutes before resolution), Kalshi maker fees and order groups as an exchange-side fill breaker, Polymarket's zero maker fees, tiered maker rebates and liquidity-rewards scoring, linked prices in multi-outcome (neg-risk) events, and the monitoring and kill switches a quoting bot needs. Use when someone builds or tunes a market maker or liquidity-rewards farmer on Kalshi or Polymarket, or asks why their quoting bot loses money.
---

# Market making on prediction markets

A market maker earns the spread (and on Polymarket, rebates and rewards) and
loses to better-informed takers. On binary contracts the loss is brutal: when
news lands, the contract jumps towards 0 or 1 and every stale quote is picked
off. The bot's job is mostly deciding **when not to quote**. Programme facts
checked November 2026; sources in `reference.md`.

## Quoting

1. **Fair value** `v`: your probability, or the mid of a deeper venue, or a
   model. Without a view, you are only renting inventory to informed traders.
2. **Inventory skew**: shift both quotes against your position, for example
   `centre = v - k x inventory`, so a long position makes you a keener seller.
3. **Spread**: half-spread at least fees (if any) plus expected adverse
   selection; wider when the market is volatile or thin, near 50 cents fees
   are highest on Kalshi.
4. **Caps**: maximum contracts per market, per event, and per correlated group
   (all outcomes of one election, all games of one team). Stop quoting the
   side that would increase a capped exposure.
5. **Ticks and sizes**: round to the market's tick grid; respect minimum size;
   refresh quotes on `tick_size_change` (Polymarket) or a
   `price_level_structure_updated` lifecycle message (Kalshi).

## When to pull quotes

- Scheduled releases (CPI, jobs, rate decisions), debates, verdicts, game
  events: cancel before, re-enter after the price settles.
- Live sports and fast crypto markets: assume you are slower than the takers.
- The final minutes before close or resolution, and when the outcome is
  effectively known but not yet resolved.
- Your data feed is stale, your book fails a sanity check, or your
  reconciliation finds a mismatch.

## Venue mechanics

| | Kalshi | Polymarket (international) |
|---|---|---|
| Maker fee | on some series (`fee_type` with maker fees; enabled from August 2026 on eligible markets) | none: "makers are never charged fees" |
| Rebates / rewards | check the series and Kalshi's programmes | tiered maker rebates by 30-day maker volume (0% under $200k, then 3%, 7%, 10%, 15% at $10M+); liquidity rewards per market |
| Exchange-side safety | **order groups**: cancel all resting orders if filled volume in a rolling 15 s window passes a limit; `cancel_order_on_pause` | the **HeartBeats** endpoint (cancels your orders when heartbeats stop) and cancel-all endpoints |
| Post-only | `post_only` | `postOnly` on GTC/GTD |

**Polymarket liquidity rewards**: each market sets `rewards_min_size` and
`rewards_max_spread`; quotes are scored by distance from the midpoint
(`S = ((v - s) / v)^2 x b`), the book is sampled every minute, two-sided
quotes score best (one-sided quotes count only between 10 and 90 cents, at a
reduced rate), and payouts are daily. Farming rewards with quotes you cannot
afford to have filled is still market making: the fills are real.

**Neg-risk events** (multi-outcome): one NO in any outcome converts to one YES
in every other outcome, so outcome prices are linked; quoting one outcome
without watching the others invites arbitrage against you.

## Kill switches and monitoring

- Exchange-side: Kalshi order group on every order.
- Bot-side: maximum loss per day and per market, maximum fills per minute,
  maximum position; on breach, cancel everything and stop until a human
  restarts.
- Heartbeat: if the bot process or feed dies, resting orders stay live. Use
  the exchange's dead-man switch where there is one (Polymarket HeartBeats)
  and a separate watchdog that cancels all orders when heartbeats stop.
- Log every quote, cancel and fill with timestamps; review adverse selection
  (price move after each fill) weekly.

## Common failure patterns

- Quoting through a scheduled release.
- Inventory skew too weak: the bot ends up holding one side into resolution.
- Treating rewards as profit before subtracting adverse-selection losses.
- Restarting after a crash with orders still resting from the previous run.
