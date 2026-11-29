# Sources (checked November 2026)

- API overview, endpoints, L1/L2 authentication and headers: https://docs.polymarket.com/getting-started/api
- Wallets and signature types (EOA, POLY_PROXY, GNOSIS_SAFE, DEPOSIT_WALLET): https://docs.polymarket.com/trading/wallets-auth
- Contract addresses and required approvals: https://docs.polymarket.com/resources/contracts
- pUSD collateral: https://docs.polymarket.com/concepts/pusd
- Placing orders (GTC, GTD expiry rules, FOK, FAK, postOnly, tick sizes, min size): https://docs.polymarket.com/trading/place-orders
- Negative risk markets: https://docs.polymarket.com/concepts/negative-risk
- Protocol V2 migration: https://docs.polymarket.com/migrate/polymarket-v2/overview
- SDK migration (py-clob-client to the unified SDK): https://docs.polymarket.com/migrate/clob-sdk-to-unified-sdk
- py-clob-client (archived): https://github.com/Polymarket/py-clob-client
- Unified SDKs: https://github.com/Polymarket/py-sdk and https://github.com/Polymarket/ts-sdk
- Geoblock endpoint and restricted regions: https://docs.polymarket.com/api-reference/geoblock
- Terms of Service (VPN clause): https://polymarket.com/tos
- Polymarket US: https://docs.polymarket.us/getting-started/what-is-polymarket-us

Not verified: whether the L2 signed path includes the query string. The
July 2026 changelog retired *relayer* calls to the V1 neg-risk adapter; the
wallets page still requires CLOB approvals for it on neg-risk markets.
