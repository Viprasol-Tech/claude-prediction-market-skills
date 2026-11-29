# Security policy

## Reporting a vulnerability

Please report security problems privately through
[GitHub security advisories](https://github.com/Viprasol-Tech/claude-prediction-market-skills/security/advisories/new)
or by email to [support@viprasol.com](mailto:support@viprasol.com). Do not open a public issue.
We aim to reply within 3 working days.

## Scope

- The bundled scripts (`pm_math.py`, `book.py`) do arithmetic on numbers and
  saved JSON files you pass in. They make no network calls, place no orders
  and never need keys.
- Skill instructions that could lead an assistant to leak keys, place
  unintended orders, or help evade a venue's access restrictions.

## Keep secrets out of chats

These skills never need your keys. Never paste a Kalshi private key, a
Polymarket API secret or passphrase, or a wallet private key or seed phrase
into an issue, pull request or chat. If one has been exposed, revoke it at the
venue (or move the funds to a new wallet) immediately.
