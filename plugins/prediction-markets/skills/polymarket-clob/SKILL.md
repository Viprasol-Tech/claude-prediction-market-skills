---
name: polymarket-clob
description: Build against Polymarket's CLOB correctly as it works in late 2026 - CLOB, Gamma, Data and WebSocket endpoints, L1 (EIP-712 wallet signature) and L2 (API key HMAC) authentication, signature types including Deposit Wallets, pUSD collateral and the token approvals each exchange contract needs, order types (GTC, GTD, FOK, FAK, post-only), per-market tick sizes and minimum sizes, negative-risk markets, the Protocol V2 migration, the current SDKs (the old py-clob-client is archived), geoblocking and Polymarket US. Use when someone writes or debugs a Polymarket bot, gets auth or allowance errors, or ports code from py-clob-client.
---

# Polymarket CLOB

Polymarket's international venue matches orders off-chain (the CLOB) and
settles on Polygon. Much of the 2024-25 tutorial code no longer works:
collateral, SDK and contracts all changed in 2026. Facts checked November 2026
on docs.polymarket.com; sources in `reference.md`.

## Endpoints

| Service | URL |
|---|---|
| CLOB (orders, books) | `https://clob.polymarket.com` |
| Gamma (markets, events metadata) | `https://gamma-api.polymarket.com` |
| Data (positions, activity) | `https://data-api.polymarket.com` |
| Market WebSocket | `wss://ws-subscriptions-clob.polymarket.com/ws/market` |
| User WebSocket | `wss://ws-subscriptions-clob.polymarket.com/ws/user` |

## SDKs

`Polymarket/py-clob-client` is **archived and no longer functional**, and
`py-clob-client-v2` is deprecated. Use the unified SDKs: `polymarket-client`
on PyPI (`Polymarket/py-sdk`) or `@polymarket/client` (`Polymarket/ts-sdk`),
and follow the official migration guide when porting `create_or_derive_api_key`
/ `create_and_post_order` code. Check method names against the current docs
rather than older examples.

## Authentication

- **L1** (wallet): sign an EIP-712 `ClobAuth` message (domain
  `ClobAuthDomain`, version 1, chain id 137) to create (`POST /auth/api-key`)
  or derive (`GET /auth/derive-api-key`) API credentials. Headers
  `POLY_ADDRESS`, `POLY_SIGNATURE`, `POLY_TIMESTAMP`, `POLY_NONCE`.
- **L2** (API key): HMAC-SHA256 over `timestamp + METHOD + path + body`, keyed
  with the base64-decoded secret, sent urlsafe-base64. Timestamp in seconds.
  Headers `POLY_ADDRESS`, `POLY_SIGNATURE`, `POLY_TIMESTAMP`, `POLY_API_KEY`,
  `POLY_PASSPHRASE`.

```python
import base64, hashlib, hmac, time

def l2_signature(secret: str, method: str, path: str, body: str = "") -> tuple[str, str]:
    ts = str(int(time.time()))
    s = secret.replace("+", "-").replace("/", "_")             # accept either base64 alphabet
    key = base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))     # and missing padding
    mac = hmac.new(key, (ts + method.upper() + path + body).encode(),
                   hashlib.sha256).digest()
    return ts, base64.urlsafe_b64encode(mac).decode()
```

The body must be byte-for-byte the JSON you send (same separators). The SDK
does this for you; hand-roll it only to debug.

## Wallets, collateral and approvals

| Signature type | Value | Notes |
|---|---|---|
| EOA | 0 | your key signs and holds funds; needs POL for gas; trading only if the EOA is allowlisted |
| POLY_PROXY | 1 | Magic/email accounts |
| GNOSIS_SAFE | 2 | browser-wallet proxy accounts |
| DEPOSIT_WALLET | 3 | default for accounts created since 4 May 2026; signs as itself |

- The order's `maker` is the funding wallet; the signer is the EOA (except
  Deposit Wallets).
- Collateral is **pUSD** since the CLOB V2 upgrade (28 April 2026), not
  USDC.e.
- Every wallet type needs approvals (gasless for smart wallets): pUSD
  `approve` for each exchange it trades through, CTF `setApprovalForAll` for
  the exchanges, and PositionManager approval for the V2 exchange. Take the
  addresses from the official contracts page, never from a blog or a chat.
- **Neg-risk markets also need pUSD and outcome-token approvals for the Neg
  Risk Adapter** (`0xd91E80cF2E7be2e162c6513ceD06f1dD0dA35296` on the contracts
  page); without them the CLOB rejects buys (pUSD) and sells (outcome
  tokens). The SDK's approvals helper (`setupTradingApprovals` in
  TypeScript) does not grant these, so add them yourself and check
  `allowance` / `isApprovedForAll` on-chain before trading.
- Protocol V2 markets started trading on 23 November 2026, in phases; a bot
  must handle both CTF and V2 order books (V2 books report `version: "v2"`).

## Orders

| Type | Behaviour |
|---|---|
| GTC | rests until cancelled |
| GTD | rests until a time; expires one minute before the stated time; must be at least 3 minutes out |
| FOK | fill completely now or cancel |
| FAK | fill what you can now, cancel the rest (the SDK's market-order default) |

- `postOnly` on GTC/GTD rejects an order that would take.
- Tick size is per market (0.1 down to 0.0001) and can change during the
  market's life: listen for `tick_size_change` and re-round open quotes.
- `min_order_size` is per market.
- `neg_risk` markets (multi-outcome events): one NO share can be converted
  into one YES share in every other outcome, so prices across outcomes are
  linked; they use the neg-risk exchange.

## Access rules

- Check `GET https://polymarket.com/api/geoblock` before trading. OFAC
  jurisdictions are blocked; many others (including the US, UK, France,
  Germany, Australia, Singapore and several Canadian provinces) are
  close-only on the international venue.
- The Terms prohibit using a VPN to get around these restrictions. Never build
  or suggest geo-evasion.
- US users trade on **Polymarket US**, a separate CFTC-regulated exchange
  (DCM and DCO) with KYC, its own API (`api.polymarket.us`), keys from its
  developer portal and its own fees.

## Checklist for a Polymarket bot

- [ ] Current SDK, not py-clob-client.
- [ ] The account holder's own location is permitted (not just the server's
      IP: a VPS abroad does not change where you are), and the geoblock check
      passes.
- [ ] pUSD funded, approvals verified on-chain for the exchanges you use.
- [ ] Tick size and minimum size read per market, `tick_size_change` handled.
- [ ] Taker fees by category included in edge (`binary-odds-math`).
- [ ] Resolution source and UMA dispute risk understood (`resolution-compliance`).
