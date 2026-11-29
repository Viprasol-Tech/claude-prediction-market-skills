---
name: kalshi-api
description: Build against the Kalshi Trade API v2 correctly as it works in late 2026 - production and demo hosts, RSA-PSS or Ed25519 request signing (timestamp + method + path without the query string), fixed-point dollar prices and fractional counts after the legacy integer fields were removed, per-market tick grids (price_ranges), the V2 order endpoint (bid/ask side, time_in_force, self-trade prevention, client_order_id, post_only, reduce_only), order groups as a fill-rate breaker, token-based rate limits, WebSocket snapshots, deltas and sequence gaps. Use when someone writes or debugs a Kalshi bot, gets 401/410/off-grid errors, or migrates old Kalshi code.
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/../orderbook-execution/scripts/book.py *)
---

# Kalshi Trade API v2

Kalshi is a CFTC-designated exchange; every contract pays $1 if it resolves
YES. The API changed a lot in 2026, and code or tutorials from 2025 break in
predictable ways. Facts checked November 2026 on docs.kalshi.com; sources in
`reference.md`.

## Hosts

| | REST | WebSocket |
|---|---|---|
| Production | `https://external-api.kalshi.com/trade-api/v2` | `wss://external-api-ws.kalshi.com/trade-api/ws/v2` |
| Demo | `https://external-api.demo.kalshi.co/trade-api/v2` | `wss://external-api-ws.demo.kalshi.co/trade-api/ws/v2` |

`api.elections.kalshi.com` still works; the `warp-ws` hosts are deprecated.
Build and test against **demo** first: separate account, separate keys.

## Signing requests

Headers: `KALSHI-ACCESS-KEY` (key id), `KALSHI-ACCESS-TIMESTAMP` (milliseconds,
within 30 s of Kalshi's clock), `KALSHI-ACCESS-SIGNATURE` (base64). The signed
message is `timestamp + METHOD + path`, where path is the URL path **without
the query string**.

```python
import base64, time
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

def kalshi_headers(key_id: str, private_key, method: str, path: str) -> dict:
    ts = str(int(time.time() * 1000))
    msg = (ts + method.upper() + path.split("?", 1)[0]).encode()
    if isinstance(private_key, Ed25519PrivateKey):        # Ed25519: data only, no padding or hash
        sig = private_key.sign(msg)
    else:                                                 # RSA: PSS, MGF1-SHA256, salt = digest length
        sig = private_key.sign(msg, padding.PSS(mgf=padding.MGF1(hashes.SHA256()),
                                                salt_length=padding.PSS.DIGEST_LENGTH), hashes.SHA256())
    return {"KALSHI-ACCESS-KEY": key_id, "KALSHI-ACCESS-TIMESTAMP": ts,
            "KALSHI-ACCESS-SIGNATURE": base64.b64encode(sig).decode()}
```

- Sign the full path as sent (for example `/trade-api/v2/portfolio/balance`),
  not the host and not `?limit=100`.
- Ed25519 keys are also supported and are the web app's default since October
  2026; the snippet handles both key types.
- Usual 401 causes: query string signed, PSS salt length not the digest
  length, clock drift over 30 s, demo key on production.
- Keep the private key in a secret store, never in the repo or the prompt.

## Prices, counts and ticks

- Prices are dollar strings (`*_dollars`, up to 4 decimals); counts are
  fixed-point strings (`*_fp`, 2 decimals, minimum 0.01 contract). The old
  integer cent and count fields were removed in March-April 2026: code that
  reads `yes_bid` or `count` as integers is reading fields that are gone.
- Parse with `Decimal`, never `float`.
- Each market has a `price_ranges` grid of `{start, end, step}`: steps of one
  cent, half a cent, a fifth of a cent, a tenth or a hundredth of a cent,
  sometimes finer near 0 and 1.
  Off-grid prices are rejected. A `price_level_structure_updated` lifecycle
  message announces a change. Check a price against a saved market response:
  `python ${CLAUDE_SKILL_DIR}/../orderbook-execution/scripts/book.py book.json --check-price 0.415 --ranges market.json`.

## Orders (V2)

`POST /portfolio/events/orders`. The old `/portfolio/orders` write endpoints
return **410 Gone** since June 2026.

| Field | Notes |
|---|---|
| `ticker`, `count`, `price` | required; fixed-point strings, e.g. `"10.00"` and `"0.5600"` (always the YES price) |
| `side` | `bid` buys YES, `ask` sells YES (replaces the old action + side pair). There is no NO side: **buy NO at x = `ask` at `1 - x`**, sell NO at x = `bid` at `1 - x` |
| `time_in_force` | `good_till_canceled`, `immediate_or_cancel`, `fill_or_kill` (required) |
| `self_trade_prevention_type` | `taker_at_cross` or `maker` (required) |
| `client_order_id` | up to 64 chars; generate once per intended order and reuse it on retry |
| `post_only`, `reduce_only` | `reduce_only` only with IOC |
| `expiration_time` | GTC only |
| `order_group_id`, `cancel_order_on_pause`, `subaccount` | optional |

- **Limit orders only**: market orders were removed. To take liquidity, send
  IOC at your worst acceptable price.
- `buy_max_cost` is not part of V2.
- **Order groups**: if filled volume in a rolling 15-second window exceeds the
  group's limit, Kalshi cancels its resting orders and rejects new ones until
  you reset it. Put every bot order in a group: a cheap exchange-side breaker.

## Rate limits

Token buckets since April 2026: most requests cost 10 tokens, batches are
billed per item. Basic tier: 200 read / 100 write tokens per second; Advanced
(self-serve after one API order) 300 / 300; higher tiers by 30-day volume.
Back off on 429 with jitter; never retry order writes blindly (reuse the
`client_order_id` and check the order first).

## WebSocket

Channels include `orderbook_delta`, `ticker`, `trade`, `fill`,
`market_positions`, `user_orders`, lifecycle and `order_group_updates`.

1. Subscribe; you get an `orderbook_snapshot`, then `orderbook_delta` messages.
2. `seq` increases per subscription (`sid`). On any gap, request a snapshot
   (`get_snapshot`) or unsubscribe and resubscribe; subscribing again on its
   own does not resync.
3. The book has **bids only** for YES and NO; derive asks
   (`orderbook-execution`).

## Checklist for a Kalshi bot

- [ ] Demo first, production keys only in a secret store.
- [ ] Decimal prices on the market's tick grid; fractional counts handled.
- [ ] V2 order endpoint, `client_order_id` on every order, order group set.
- [ ] Sequence-gap handling and a periodic REST reconciliation of orders and
      positions.
- [ ] Fees included in every edge calculation (`binary-odds-math`).
- [ ] Rules and settlement source of each market read (`resolution-compliance`).
