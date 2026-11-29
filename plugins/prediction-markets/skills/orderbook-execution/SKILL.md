---
name: orderbook-execution
description: Read prediction-market order books and execute without surprises - Kalshi's bids-only book (YES ask = 1 - best NO bid, arrays sorted ascending so the best bid is last), Polymarket's per-token bids and asks, walking the book to get average and worst fill price before sending, tick grids and minimum sizes, choosing GTC vs IOC/FAK vs FOK, idempotent retries with client order ids, partial fills, keeping a local book in sync from WebSocket snapshots and deltas with sequence checks, and reconciling with REST. Includes a tested book reader and fill pricer. Use when someone builds order placement or a local order book for Kalshi or Polymarket, sees fills worse than expected, or gets rejected for price or size.
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/scripts/book.py *)
---

# Order books and execution

Most prediction-market bot losses that are not forecasting errors come from
execution: the wrong side of the book, a thin book, an off-grid price or a
duplicated order after a timeout. Facts checked November 2026; sources in
`reference.md`.

## Tool

```bash
python ${CLAUDE_SKILL_DIR}/scripts/book.py kalshi_book.json
python ${CLAUDE_SKILL_DIR}/scripts/book.py kalshi_book.json --buy yes --count 250
python ${CLAUDE_SKILL_DIR}/scripts/book.py pm_book.json --sell yes --count 40 --limit 0.38
python ${CLAUDE_SKILL_DIR}/scripts/book.py kalshi_book.json --check-price 0.415 --ranges market.json
```

It reads a saved order-book response (Kalshi `orderbook_fp` or Polymarket
`bids`/`asks`), prints both sides for YES and NO, and walks the book for a
size: average and worst price, slippage against the best price, unfilled
remainder at your limit. It rejects cent-style prices and limits, and locked
or crossed snapshots: in a REST snapshot those orders would already have
matched, so the file is stale or mis-parsed.

## Reading the books

| | Kalshi | Polymarket |
|---|---|---|
| What you get | **bids only**: `yes_dollars` and `no_dollars`, `[price, count]` | `bids` and `asks` for one outcome token |
| Order | ascending: the **best bid is the last element** | sort it yourself; never rely on wire order |
| YES ask | `1 - best NO bid` | best ask |
| NO side | its own bids | the other outcome's token (or `1 - YES` prices); `--pm-token no` when the saved file is the NO token |
| Sending a NO order | `side: ask` at `1 - x` buys NO at x (prices are always YES prices) | order on the NO token |

The classic bugs: taking `yes_dollars[0]` as the best bid (it is the worst),
and quoting a YES ask from YES bids.

## Before every order

1. Price on the market's tick grid (Kalshi `price_ranges`, Polymarket
   `tick_size`, which can change mid-market) and size at least the minimum.
2. Walk the book for your size; if average or worst price breaks your edge
   after fees (`binary-odds-math`), shrink or skip.
3. Choose the order type:

| Intent | Kalshi | Polymarket |
|---|---|---|
| Rest and provide liquidity | GTC + `post_only` | GTC/GTD + `postOnly` |
| Take now, accept partial | IOC at your worst price | FAK |
| All or nothing | FOK | FOK |

Neither venue offers true market orders now: every take is a limit at a price
you chose.

## Retries and idempotency

- Generate a `client_order_id` once per intended order (Kalshi) and store it
  before sending. After a timeout, look the order up by that id before
  resending; a blind retry can double your position.
- Treat partial fills as normal: track filled and remaining quantity per
  order from fill events, not from what you asked for.
- Reconcile open orders and positions over REST on start-up and every few
  minutes; WebSocket state can drift.

## Local book from WebSocket

1. Subscribe, wait for the snapshot, apply deltas in order.
2. Kalshi: `seq` per subscription; on a gap, send `get_snapshot`, or
   unsubscribe, wait for `unsubscribed`, then subscribe again (subscribing
   again alone does not resync).
3. Polymarket: rebuild from the `book` message; apply `price_change`; handle
   `tick_size_change`.
4. Sanity checks on every update: no negative sizes, prices inside (0, 1),
   no crossed book. Exception: Kalshi subscriptions with `update_interval_ms`
   are conflated, and the book can look locked or crossed between flushes;
   check those after each flush, not each message, or you will resync in a
   loop. On a real failure, drop the book and resync; never trade on it.
5. Stop quoting when the feed is stale (no update for N seconds while the
   market is open).
