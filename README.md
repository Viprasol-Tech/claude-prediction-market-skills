<div align="center">

<img src=".github/social-preview.png" alt="Claude Prediction Market Skills: Claude Code skills for building Kalshi and Polymarket bots." width="100%">

# Claude Prediction Market Skills: Kalshi and Polymarket Bots

Claude Code skills for Kalshi and Polymarket bots, current to late 2026.

**Kalshi API v2 · Polymarket CLOB · fees, EV and Kelly · order books · market making · resolution and access rules**<br>
Built for the 2026 APIs: Kalshi's V2 orders and fixed-point prices, Polymarket's new SDK, pUSD and V2 markets.

[![Stars](https://img.shields.io/github/stars/Viprasol-Tech/claude-prediction-market-skills?style=for-the-badge&logo=github&color=d9ae58)](https://github.com/Viprasol-Tech/claude-prediction-market-skills/stargazers)
[![License: MIT](https://img.shields.io/badge/license-MIT-25342f?style=for-the-badge)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude_Code-skills_%2B_plugin-d97757?style=for-the-badge)](https://code.claude.com/docs/en/skills)
[![Skills](https://img.shields.io/badge/skills-6-765820?style=for-the-badge)](#-whats-inside)
[![CI](https://img.shields.io/github/actions/workflow/status/Viprasol-Tech/claude-prediction-market-skills/ci.yml?branch=main&style=for-the-badge&label=tests)](https://github.com/Viprasol-Tech/claude-prediction-market-skills/actions/workflows/ci.yml)

[Quick start](#-quick-start) · [What's inside](#-whats-inside) · [Examples](#-just-ask) · [Scripts](#-bundled-scripts) · [Questions](#-questions-people-ask) · [Changelog](CHANGELOG.md)

</div>

---

## 💬 Just ask

Install once, then talk to Claude Code normally. The right skill loads by itself.

```text
> My Kalshi bot gets 410 Gone on every order since June. Fix it.
> Port this py-clob-client bot to the current Polymarket SDK.
> YES at 41 cents on Kalshi, NO at 55 on Polymarket: is that a real arbitrage after fees?
> I think this market is 47%, it trades at 40. How many contracts with $5,000?
> Build a local Kalshi order book from the WebSocket with gap handling.
> Design a Polymarket market maker that farms rewards without getting picked off.
```

## 📦 What's inside

| Skill | What it does |
| --- | --- |
| 🟢 **`kalshi-api`** | Hosts, **RSA-PSS / Ed25519 signing**, fixed-point prices and fractional counts, tick grids, the **V2 order endpoint** (the old one returns 410), order groups, token rate limits, WebSocket gaps. |
| 🔷 **`polymarket-clob`** | L1/L2 auth, signature types incl. **Deposit Wallets**, **pUSD** and approvals, GTC/GTD/FOK/FAK, tick and size rules, neg-risk, Protocol V2, the **new SDK** (py-clob-client is archived), geoblock. |
| 🧮 **`binary-odds-math`** | Fees on both venues, EV and break-even, **Kelly** for $1 contracts, odds conversion and de-vig, **cross-venue arbitrage** after fees. Ships a **calculator**. |
| 📖 **`orderbook-execution`** | Kalshi's **bids-only** book (YES ask = 1 - NO bid), walking the book, order type choice, idempotent retries, local books from WebSocket. Ships a **fill pricer**. |
| ⚖️ **`market-making`** | Fair value, inventory skew, when to pull quotes, Kalshi maker fees and order groups, Polymarket rebates and **liquidity rewards**, kill switches. |
| 📜 **`resolution-compliance`** | Reading rules, Kalshi settlement, **UMA disputes**, why "same event" markets resolve differently, access rules (no VPN workarounds), 2026 litigation, tax records. |

Venue facts link to Kalshi's and Polymarket's own docs in each skill's
`reference.md`; the few that could not be confirmed are listed there.
Engineering guidance only, not investment, legal or tax advice.

## ⚡ Quick start

**Option A: Claude Code plugin (recommended)**

```bash
claude plugin marketplace add Viprasol-Tech/claude-prediction-market-skills
claude plugin install prediction-markets@claude-prediction-market-skills
```

Skills are then available as `/prediction-markets:<skill>` and load
automatically when your request matches.

Want every Viprasol plugin? Add the [Viprasol marketplace](https://github.com/Viprasol-Tech/claude-plugins) once:
`claude plugin marketplace add Viprasol-Tech/claude-plugins`, then
`claude plugin install <plugin>@viprasol`.

**Option B: the open `skills` installer** ([skills.sh](https://skills.sh), needs Node.js)

```bash
npx skills add Viprasol-Tech/claude-prediction-market-skills --agent claude-code
```

Choose all skills when it asks: some of them share a script.

**Option C: installer** (copies the skills to `~/.claude/skills`, replacing
any existing skills with the same names)

```bash
git clone https://github.com/Viprasol-Tech/claude-prediction-market-skills
cd claude-prediction-market-skills
bash install.sh                                        # macOS / Linux
powershell -ExecutionPolicy Bypass -File install.ps1   # Windows
```

No API keys, no accounts, no network calls. The scripts need only Python 3.10+.

## 🧰 Bundled scripts

**`pm_math.py`** - is the edge still there after fees?

```text
$ python pm_math.py ev --price 0.40 --prob 0.47 --count 100 --venue kalshi
EV 5.3200 on 100 YES at 0.40 (prob 0.47, fees 1.6800); break-even prob 0.4168

$ python pm_math.py arb --yes 0.41 --no 0.55 --count 200 --venue-yes kalshi --venue-no polymarket --rate-no 0.05
LOCKED: cost 197.8616 for payout 200 -> profit 2.1384 (1.08%)
only if both markets resolve on the same event, source and time; read both rule sets (a Polymarket 50-50 resolution pays $0.50 a share and breaks the hedge)
```

A 4-cent gap shrinks to about 1 cent a contract after fees, and it is only
an arbitrage if both rule sets agree.

**`book.py`** - what a 250-contract order really costs:

```text
$ python book.py kalshi_book.json --buy yes --count 250
kalshi book
YES bid 0.4100 x 50.0000  ask 0.4300 x 80.0000  spread 0.0200  mid 0.4200  depth bid 500.0000 ask 580.0000
NO  bid 0.5700 x 80.0000  ask 0.5900 x 50.0000  spread 0.0200  mid 0.5800  depth bid 580.0000 ask 500.0000
buy YES 250: filled 250.0000 over 3 levels, avg 0.4492, worst 0.4700, slippage 0.0192 vs best, cost 112.3000 before fees
```

Kalshi sends bids only, best last; the YES asks above are derived from the
NO bids.

## ❓ Questions people ask

### Why does the Kalshi API return 410 Gone on the old /portfolio/orders endpoints?

As of November 2026, the old `/portfolio/orders` write endpoints return 410 Gone since June 2026. Use `POST /portfolio/events/orders` instead. Market orders were removed, so to take liquidity send IOC at your worst acceptable price. The `side` field is `bid` to buy YES and `ask` to sell YES.
[More on this](plugins/prediction-markets/skills/kalshi-api/SKILL.md)

### In the Kalshi order book response, which element is the best bid?

The last element. Kalshi returns bids only, as `yes_dollars` and `no_dollars` lists of `[price, count]`, in ascending order, so the best bid is the last element. Taking `yes_dollars[0]` as the best bid is a classic bug because it is the worst. The YES ask is `1 - best NO bid`.
[More on this](plugins/prediction-markets/skills/orderbook-execution/SKILL.md)

### Does Polymarket's py-clob-client still work?

As of November 2026, no. `Polymarket/py-clob-client` is archived and no longer functional, and `py-clob-client-v2` is deprecated. Use the unified SDK `polymarket-client` on PyPI or `@polymarket/client`. Collateral is also pUSD since the CLOB V2 upgrade (28 April 2026), not USDC.e.
[More on this](plugins/prediction-markets/skills/polymarket-clob/SKILL.md)

### Why does Polymarket reject my buys and sells on a neg-risk market?

Neg-risk markets also need pUSD and outcome-token approvals for the Neg Risk Adapter. Without them the CLOB rejects buys (pUSD) and sells (outcome tokens). The SDK's approvals helper `setupTradingApprovals` does not grant these, so add them yourself and check `allowance` and `isApprovedForAll` on-chain before trading.
[More on this](plugins/prediction-markets/skills/polymarket-clob/SKILL.md)

Answers come from the linked skills, checked in November and December 2026. Rules, fees and limits change, so confirm one before you rely on it.

## 🗂️ Repository layout

```text
.claude-plugin/marketplace.json          marketplace manifest
plugins/prediction-markets/
  .claude-plugin/plugin.json             plugin manifest
  skills/<skill>/SKILL.md                one folder per skill
  skills/<skill>/reference.md            sources
  skills/binary-odds-math/scripts/pm_math.py
  skills/orderbook-execution/scripts/book.py
tests/validate_repo.py                   CI: manifests, frontmatter, links, scripts
```

## ⚠️ Disclaimer

This project is for **educational and engineering purposes only** and is
**not investment, legal or tax advice**. Event contracts can lose your whole
stake. Check that you may legally use a venue from where you are; these
skills never help get around access restrictions. Viprasol Tech is not
affiliated with Kalshi, Polymarket, UMA or the CFTC.

## 🤝 Contributing

Corrections that link the venue's own docs are the most valuable
contribution: these APIs changed several times in 2026. See
[CONTRIBUTING.md](CONTRIBUTING.md) and run `python tests/validate_repo.py`
before opening a PR. More free Claude Code packs from Viprasol:
[claude-youtube-analytics-skills](https://github.com/Viprasol-Tech/claude-youtube-analytics-skills) ·
[claude-mt5-skills](https://github.com/Viprasol-Tech/claude-mt5-skills) ·
[claude-trading-risk-skills](https://github.com/Viprasol-Tech/claude-trading-risk-skills) ·
[claude-execution-tca-skills](https://github.com/Viprasol-Tech/claude-execution-tca-skills) ·
[claude-discord-bot-skills](https://github.com/Viprasol-Tech/claude-discord-bot-skills) ·
[claude-freqtrade-skills](https://github.com/Viprasol-Tech/claude-freqtrade-skills) ·
[claude-whatsapp-business-skills](https://github.com/Viprasol-Tech/claude-whatsapp-business-skills) ·
[claude-telegram-bot-skills](https://github.com/Viprasol-Tech/claude-telegram-bot-skills) ·
[claude-broker-api-skills](https://github.com/Viprasol-Tech/claude-broker-api-skills) ·
[claude-backtesting-skills](https://github.com/Viprasol-Tech/claude-backtesting-skills) ·
[claude-trading-skills](https://github.com/Viprasol-Tech/claude-trading-skills) ·
[claude-ai-trading-agent-skills](https://github.com/Viprasol-Tech/claude-ai-trading-agent-skills) ·
[claude-ml-trading-skills](https://github.com/Viprasol-Tech/claude-ml-trading-skills) ·
[claude-crypto-bot-skills](https://github.com/Viprasol-Tech/claude-crypto-bot-skills) ·
[claude-options-trading-skills](https://github.com/Viprasol-Tech/claude-options-trading-skills) ·
[claude-prop-firm-skills](https://github.com/Viprasol-Tech/claude-prop-firm-skills) ·
[claude-market-data-skills](https://github.com/Viprasol-Tech/claude-market-data-skills) ·
[claude-tradingview-automation-skills](https://github.com/Viprasol-Tech/claude-tradingview-automation-skills) ·
[claude-fintech-skills](https://github.com/Viprasol-Tech/claude-fintech-skills) ·
[claude-india-stack-skills](https://github.com/Viprasol-Tech/claude-india-stack-skills) ·
[claude-voice-agent-skills](https://github.com/Viprasol-Tech/claude-voice-agent-skills) ·
[claude-video-editing-skills](https://github.com/Viprasol-Tech/claude-video-editing-skills) ·
[claude-audio-editing-skills](https://github.com/Viprasol-Tech/claude-audio-editing-skills).

## 📬 Contact — Viprasol Tech Private Limited

Need a Kalshi or Polymarket bot built with proper risk controls? We build them.

- 🌐 Website: [viprasol.com](https://viprasol.com)
- ✉️ Email: [support@viprasol.com](mailto:support@viprasol.com)
- 💬 Telegram: [t.me/viprasol_help](https://t.me/viprasol_help) · 📱 WhatsApp: +91 96336 52112
- 🐙 GitHub: [@Viprasol-Tech](https://github.com/Viprasol-Tech) · 💼 [LinkedIn](https://www.linkedin.com/in/viprasol/) · 𝕏 [@viprasol](https://twitter.com/viprasol)

## License

[MIT](LICENSE) © 2026 Viprasol Tech Private Limited
