---
name: resolution-compliance
description: Handle the parts of prediction-market bots that are not prices - reading market rules (resolution source, timing, edge cases), Kalshi settlement ($1 per contract, outcome verification source, net positions), Polymarket's UMA optimistic oracle (proposal bond, 2-hour challenge period, DVM votes taking days, clarifications), Chainlink-resolved up/down markets, why cross-venue "same event" markets can resolve differently, access rules (Kalshi KYC and country availability, Polymarket geoblocking and close-only regions, the VPN prohibition, Polymarket US), the 2026 state litigation over sports event contracts, tax forms, and testing on demo or paper first. Use when someone asks how a market resolves, whether an arbitrage is safe, whether they may trade a venue from where they are, or how to run a bot responsibly.
---

# Resolution, access and compliance

A forecast can be right and the trade still lose: the market resolves on a
different source, a different time, or after a dispute. And a bot that
trades a venue it may not access is a legal problem, not a technical one.
Facts checked November 2026; sources in `reference.md`. This is engineering
guidance, not legal or tax advice.

## Read the rules before the price

For every market a bot trades, record:

| Question | Why |
|---|---|
| Exact resolution source (agency, site, data series) | the event happening is not enough; the source must report it |
| Cut-off time and time zone | "by December 31" in ET vs UTC |
| What counts ("announced", "signed", "takes effect", first print vs revised) | most disputes are here |
| Edge cases: ties, postponements, cancellations, source unavailable | resolves YES, NO, or something else |
| Who decides and how to challenge | Kalshi's markets team vs UMA voters |

## Kalshi settlement

- Each contract pays $1 to the winning side; only net positions settle;
  settlement fees are zero for yes/no markets.
- Each market's rules name an outcome verification source; Kalshi determines
  the outcome from it.

## Polymarket resolution

- Most markets resolve through the **UMA Optimistic Oracle**: someone
  proposes an outcome with a bond (typically $750 pUSD); if nobody disputes
  within the 2-hour challenge period, it stands.
- A disputed proposal is re-proposed; a second dispute goes to UMA's DVM
  vote (24-48 hours of debate plus about 48 hours of voting), so a disputed
  market can take 4-6 days.
- Clarifications are added as "additional context" and published on-chain.
  A bot should watch for them: they can change what a market means.
- A market can also resolve **50-50** when neither outcome applies: each
  share redeems for $0.50.
- Up/down crypto markets resolve from a Chainlink price, not UMA.

## Cross-venue arbitrage risk

Two markets with similar titles are different contracts. Before treating
Kalshi YES + Polymarket NO as risk-free, compare source, time, wording and
edge-case rules side by side; if any differ, size it as a bet on that
difference, not as an arbitrage.

## Access and accounts

- **Kalshi**: CFTC-designated contract market since 2020; KYC with a
  government ID; available in many countries subject to its Member Agreement
  (no longer US-only). Check the country list for where you live.
- **Polymarket (international)**: check
  `GET https://polymarket.com/api/geoblock`. OFAC jurisdictions are blocked;
  about 40 jurisdictions, including the US, UK, France, Germany, Australia and
  Singapore, are close-only. The Terms prohibit using a VPN to get around
  these restrictions.
- **Polymarket US**: a separate CFTC-regulated exchange with KYC for US users.
- A bot must run from a place where its account may trade. Do not build,
  suggest or debug geo-evasion, account sharing or identity workarounds.

## Legal landscape (sports and state law)

States have challenged sports event contracts on CFTC-regulated venues. In
2026 the Third Circuit upheld an injunction protecting Kalshi from New
Jersey's gambling laws, other circuits went the other way (Nevada, Maryland,
Ohio and Tennessee cases), and New Jersey's petition to the US Supreme Court
(No. 26-299) was pending at the end of November 2026. Market availability by
state can change quickly; check the venue's current list rather than
hard-coding it.

## Tax records

Kalshi issues 1099-INT, 1099-MISC, 1099-B and 1099-DA forms for specific
items (interest, rewards, transfers); it does not state that ordinary
event-contract P&L gets a 1099-B. Keep your own trade-level records (time,
market, side, price, count, fees, settlement) for every venue, and ask a tax
professional where you live.

## Testing before money

1. Kalshi demo environment, separate keys.
2. Paper mode against live books for venues without a sandbox: log the orders
   you would have sent and price them with `orderbook-execution`.
3. Small size live, with kill switches (`market-making`), before scaling.
