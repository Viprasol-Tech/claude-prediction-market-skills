# Sources (checked November 2026)

- API environments (production, demo, WebSocket hosts): https://docs.kalshi.com/getting_started/api_environments
- API keys and request signing (RSA-PSS SHA-256, salt = digest length, path without query, 30 s window, Ed25519): https://docs.kalshi.com/getting_started/api_keys
- Fixed-point migration (`*_dollars`, `*_fp`, legacy fields removed March-April 2026, price_ranges tick structures): https://docs.kalshi.com/getting_started/fixed_point_migration
- Create order V2 (`POST /portfolio/events/orders`, side bid/ask, time_in_force, self-trade prevention): https://docs.kalshi.com/api-reference/orders/create-order-v2
- Order groups (rolling 15-second fill limit): https://docs.kalshi.com/getting_started/order_groups
- Rate limits (token buckets since April 2026, tiers): https://docs.kalshi.com/getting_started/rate_limits
- WebSocket order book updates (snapshot, delta, seq, get_snapshot): https://docs.kalshi.com/websockets/orderbook-updates
- Changelog (market orders removed, V1 order endpoints 410, Ed25519, host changes): https://docs.kalshi.com/changelog

The V2 schema defines `count` (FixedPointCount) and `price` (FixedPointDollars)
as strings, for example `"10.00"` and `"0.5600"`; `side` is relative to YES.
