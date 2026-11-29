# Contributing

Thanks for helping people build prediction-market bots that are correct and safe. Fixes, new skills, better
checklists and corrections are all welcome.

## Ways to help

- **Fix a fact.** Venue APIs, fees and rules change often; link the venue's own docs page for every fact. If a rule, limit
  or header is out of date, open a PR with a link to the official source.
- **Improve a skill.** Each skill is a folder in `plugins/prediction-markets/skills/`
  with a `SKILL.md` (YAML frontmatter `name` + `description`, then instructions).
- **Add a skill.** Same layout. Keep `SKILL.md` under 500 lines; put long
  reference material in a separate file linked from it.
- **Improve the scripts** in `binary-odds-math/scripts` and `orderbook-execution/scripts`.
  They must stay standard-library only and keep their `--self-test` passing.

## Before you open a PR

```bash
python tests/validate_repo.py
python plugins/prediction-markets/skills/binary-odds-math/scripts/pm_math.py --self-test
python plugins/prediction-markets/skills/orderbook-execution/scripts/book.py --self-test
```

Code must run as written against a demo environment or saved responses; never
use live API keys, private keys or funded wallets in examples or tests.

## Ground rules

- Accuracy over volume: cite official docs for platform facts.
- Legal and tax notes are general information, not advice; cite the venue's docs or rulebook.
- Never include personal data, account ids or keys. No geo-evasion, VPN or
  identity workarounds.
