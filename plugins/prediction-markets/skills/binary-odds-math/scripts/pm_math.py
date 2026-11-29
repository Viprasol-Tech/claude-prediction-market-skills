#!/usr/bin/env python3
"""Money maths for binary prediction-market contracts (pay $1 if YES, $0 if NO).

Part of claude-prediction-market-skills by Viprasol Tech Private Limited.

Prices are in dollars per contract (0.01-0.99), probabilities in 0-1. Decimal
arithmetic throughout; nothing here talks to an exchange.

  python pm_math.py fee --venue kalshi --price 0.40 --count 100            # taker fee for one order
  python pm_math.py ev --price 0.40 --prob 0.47 --count 100 --venue kalshi  # expected value after fees
  python pm_math.py kelly --price 0.40 --prob 0.47 --bankroll 5000 --fraction 0.25
  python pm_math.py arb --yes 0.41 --no 0.55 --count 200 --venue-yes kalshi --venue-no polymarket
  python pm_math.py odds --american -150                                     # sportsbook odds -> probability
  python pm_math.py devig 0.55 0.50                                          # strip the overround
  python pm_math.py --self-test

Fee models (taker side; see the skill's reference.md and re-check the venue's page):
  kalshi         rate * count * P * (1 - P), rounded UP to $0.000001 (Kalshi's fee-rounding doc).
                 Default rate 0.07 is the widely published taker coefficient; Kalshi's fee
                 schedule PDF could not be fetched to confirm it. Use --rate for maker fees
                 or a series' fee_multiplier. Kalshi then rounds your balance to its precision
                 ($0.01 for most users, $0.0001 for direct members) and rebates part of that
                 through a per-order fee accumulator, so small orders can cost up to a cent more.
  polymarket     count * feeRate * p * (1 - p), rounded to 5 decimals; feeRate by category
                 (--category) or --rate. Makers are never charged.
  polymarket-us  API taker coefficient 0.0695, rounded to the cent with banker's rounding
                 (70% of it rebated until 2026-12-31).
  none           zero fees
Counts may be fractional (Kalshi trades in 0.01-contract steps). Fees are estimates;
the exchange's fill report is the truth.
"""

from __future__ import annotations

import argparse
import sys
from decimal import (
    ROUND_CEILING,
    ROUND_HALF_EVEN,
    ROUND_HALF_UP,
    Decimal,
    DecimalException,
    InvalidOperation,
)

CENT = Decimal("0.01")
ONE = Decimal(1)
FEE_RATES = {"kalshi": Decimal("0.07"), "polymarket": None, "polymarket-us": Decimal("0.0695"), "none": Decimal(0)}
# Polymarket taker fee rates by market category (docs.polymarket.com/trading/fees, November 2026)
PM_CATEGORY = {
    "crypto-btc-5m-15m": "0.05", "crypto": "0.01", "sports": "0.05", "finance": "0.05", "tech": "0.05",
    "politics-elections": "0.05", "politics": "0.01", "economics": "0.01", "culture": "0.01",
    "weather": "0.01", "mentions": "0.01", "combos": "0.05", "other": "0.05", "geopolitics": "0",
}
MICRO = Decimal("0.000001")
MAX_COUNT = Decimal(10) ** 9        # sanity bound: no real order is a billion contracts
MAX_MONEY = Decimal(10) ** 12
FIVE = Decimal("0.00001")


def D(x) -> Decimal:
    try:
        d = Decimal(str(x))
    except InvalidOperation as exc:
        raise ValueError(f"not a number: {x!r}") from exc
    if not d.is_finite():
        raise ValueError(f"not a finite number: {x!r}")
    return d


def check_price(p: Decimal, name: str = "price") -> Decimal:
    if not Decimal(0) < p < ONE:
        raise ValueError(f"{name} must be between 0 and 1 dollar exclusive (got {p}); use 0.40, not 40")
    return p


def check_count(c: Decimal) -> Decimal:
    if c <= 0 or c > MAX_COUNT or c != c.quantize(CENT):
        raise ValueError(f"count must be 0.01..1e9, in steps of 0.01 (got {c})")
    return c


def check_prob(q: Decimal) -> Decimal:
    if not Decimal(0) <= q <= ONE:
        raise ValueError(f"probability must be 0..1 (got {q})")
    return q


def fee(venue: str, price: Decimal, count: Decimal, rate: Decimal | None = None) -> Decimal:
    """Taker fee for one fill of `count` contracts at `price`."""
    check_price(price)
    if count < 0:
        raise ValueError("count must be >= 0")
    r = FEE_RATES[venue] if rate is None else rate
    if r is None:
        raise ValueError("polymarket fees depend on the market: pass --category or --rate")
    if r < 0:
        raise ValueError("fee rate must be >= 0")
    raw = r * Decimal(count) * price * (ONE - price)
    if venue == "kalshi":
        return raw.quantize(MICRO, rounding=ROUND_CEILING)
    if venue == "polymarket-us":
        return raw.quantize(CENT, rounding=ROUND_HALF_EVEN)
    if venue == "polymarket":
        return raw.quantize(FIVE, rounding=ROUND_HALF_UP)
    return raw


def expected_value(price: Decimal, prob: Decimal, count: Decimal, fee_total: Decimal) -> Decimal:
    """EV of buying `count` YES at `price` if YES has probability `prob` (NO: pass 1-price, 1-prob)."""
    return (prob - check_price(price)) * count - fee_total


def kelly_fraction(price: Decimal, prob: Decimal, fee_per_contract: Decimal = Decimal(0)) -> Decimal:
    """Full-Kelly share of bankroll to spend on YES at `price` (cost incl. fee), 0 if no edge.

    A contract costs c and pays 1, so the net odds are b = (1-c)/c and f* = (q*b - (1-q))/b = (q - c)/(1 - c).
    """
    c = check_price(price) + fee_per_contract
    if c >= ONE:
        return Decimal(0)
    f = (check_prob(prob) - c) / (ONE - c)
    return max(f, Decimal(0))


def arbitrage(yes: Decimal, no: Decimal, count: Decimal, fee_yes: Decimal, fee_no: Decimal) -> dict:
    """Buy YES on one venue and NO on another: guaranteed payout `count` dollars IF both resolve the same way."""
    cost = (check_price(yes, "yes") + check_price(no, "no")) * count + fee_yes + fee_no
    return {"cost": cost, "payout": Decimal(count), "profit": Decimal(count) - cost,
            "return_pct": ((Decimal(count) - cost) / cost * 100) if cost else Decimal(0)}


def american_to_prob(odds: Decimal) -> Decimal:
    if odds == 0 or -100 < odds < 100:
        raise ValueError("American odds are <= -100 or >= +100")
    return (-odds / (-odds + 100)) if odds < 0 else (Decimal(100) / (odds + 100))


def decimal_to_prob(odds: Decimal) -> Decimal:
    if odds <= ONE:
        raise ValueError("decimal odds must be above 1.0")
    return ONE / odds


def devig(prices: list[Decimal]) -> list[Decimal]:
    """Proportional (multiplicative) de-vig: scale prices of mutually exclusive outcomes to sum to 1."""
    if len(prices) < 2:
        raise ValueError("de-vig needs the prices of at least two mutually exclusive outcomes")
    for p in prices:
        check_price(p)
    total = sum(prices)
    return [p / total for p in prices]


def fmt(d: Decimal, places: str = "0.0001") -> str:
    return str(d.quantize(Decimal(places), rounding=ROUND_HALF_UP))


def plain(d: Decimal) -> str:
    """Echo a user number without exponent notation (1E+2 -> 100)."""
    return format(d, "f")


def _self_test() -> None:
    # Kalshi: 100 contracts at $0.50 -> 0.07*100*0.25 = 1.75; at $0.40 -> 1.68
    assert fee("kalshi", D("0.50"), D(100)) == D("1.75")
    assert fee("kalshi", D("0.40"), D(100)) == D("1.68")
    # rounding is UP to $0.000001: 0.07 * 0.33 * 0.333 * 0.667 = 0.005130...
    assert fee("kalshi", D("0.333"), D("0.33")) == D("0.005131"), fee("kalshi", D("0.333"), D("0.33"))
    assert fee("none", D("0.50"), D(100)) == 0
    # Polymarket docs table: 100 shares at $0.01, rate 0.05 -> 0.0495 (shown as $0.05); peak $1.25 at 0.50
    assert fee("polymarket", D("0.01"), D(100), D("0.05")) == D("0.0495")
    assert fee("polymarket", D("0.50"), D(100), D(PM_CATEGORY["sports"])) == D("1.25")
    assert fee("polymarket", D("0.50"), D(100), D(PM_CATEGORY["politics"])) == D("0.25")
    assert fee("polymarket", D("0.30"), D(10), D("0.05")) == fee("polymarket", D("0.70"), D(10), D("0.05"))
    try:
        fee("polymarket", D("0.5"), D(1))
    except ValueError:
        pass
    else:
        raise AssertionError("polymarket fee without a rate accepted")
    # Polymarket US: nearest cent, banker's rounding (0.0695*100*0.25 = 1.7375 -> 1.74)
    assert fee("polymarket-us", D("0.50"), D(100)) == D("1.74")
    assert fee("polymarket-us", D("0.50"), D("1.8")) == D("0.03")   # 0.031275 -> 0.03
    ev = expected_value(D("0.40"), D("0.47"), 100, D("1.68"))
    assert ev == D("5.32"), ev
    assert kelly_fraction(D("0.40"), D("0.50")) == D("0.5") / D("3")
    assert kelly_fraction(D("0.60"), D("0.50")) == 0
    a = arbitrage(D("0.41"), D("0.55"), 100, D("0"), D("0"))
    assert a["profit"] == D("4.00"), a
    assert american_to_prob(D("-150")) == D("0.6")
    assert american_to_prob(D("150")) == D("0.4")
    assert decimal_to_prob(D("2.5")) == D("0.4")
    dv = devig([D("0.55"), D("0.50")])
    assert abs(sum(dv) - ONE) < D("1e-20") and dv[0] > dv[1]
    for bad in ("40", "0", "1", "nan", "-0.1"):
        try:
            check_price(D(bad))
        except ValueError:
            continue
        raise AssertionError(f"bad price accepted: {bad}")
    for args in (["devig", "55", "50"], ["devig", "0.5"], ["fee", "--venue", "kalshi", "--price", "0.5", "--category", "sports"],
                 ["fee", "--venue", "kalshi", "--price", "0.5", "--count", "1e30"],
                 ["kelly", "--venue", "none", "--price", "0.4", "--prob", "0.5", "--bankroll", "1e40"],
                 ["fee", "--venue", "polymarket", "--price", "0.5", "--rate", "-1"]):
        assert main(args) == 2, args
    print("pm_math self-test passed")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Binary prediction-market contract maths")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    for name in ("fee", "ev", "kelly"):
        s = sub.add_parser(name)
        s.add_argument("--price", required=True, help="dollars per contract, e.g. 0.40")
        s.add_argument("--venue", choices=sorted(FEE_RATES), required=True, help="fee model; 'none' for no fees")
        s.add_argument("--rate", help="override the fee rate")
        s.add_argument("--category", choices=sorted(PM_CATEGORY), help="Polymarket market category (sets --rate)")
        s.add_argument("--count", default="1", help="contracts (fractions allowed, e.g. 2.5)")
        if name != "fee":
            s.add_argument("--prob", required=True, help="your probability for YES, 0-1")
        if name == "kelly":
            s.add_argument("--bankroll", required=True)
            s.add_argument("--fraction", default="0.25", help="fraction of Kelly to use (default 0.25)")
    s = sub.add_parser("arb")
    s.add_argument("--yes", required=True)
    s.add_argument("--no", required=True)
    s.add_argument("--count", default="100")
    s.add_argument("--venue-yes", choices=sorted(FEE_RATES), default="none")
    s.add_argument("--venue-no", choices=sorted(FEE_RATES), default="none")
    s.add_argument("--rate-yes", help="fee rate on the YES venue (needed for polymarket)")
    s.add_argument("--rate-no", help="fee rate on the NO venue (needed for polymarket)")
    s = sub.add_parser("odds")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--american")
    g.add_argument("--decimal")
    s = sub.add_parser("devig")
    s.add_argument("prices", nargs="+")
    a = ap.parse_args(argv)
    if a.self_test:
        _self_test()
        return 0
    if not a.cmd:
        ap.print_help()
        return 2
    try:
        if a.cmd in ("fee", "ev", "kelly"):
            p = check_price(D(a.price))
            a.count = check_count(D(a.count))
            if a.category and a.venue != "polymarket":
                raise ValueError("--category is a Polymarket fee category; use it with --venue polymarket")
            rate = D(a.rate) if a.rate else (D(PM_CATEGORY[a.category]) if a.category else None)
            f = fee(a.venue, p, a.count, rate)
            if a.cmd == "fee":
                print(f"fee {fmt(f)} for {plain(a.count)} at {plain(p)} ({fmt(f / a.count)} per contract)")
            elif a.cmd == "ev":
                q = check_prob(D(a.prob))
                ev = expected_value(p, q, a.count, f)
                print(f"EV {fmt(ev)} on {plain(a.count)} YES at {plain(p)} (prob {plain(q)}, fees {fmt(f)}); "
                      f"break-even prob {fmt(p + f / a.count)}")
            else:
                q = check_prob(D(a.prob))
                frac, bank = D(a.fraction), D(a.bankroll)
                if not (0 < frac <= 1 and 0 < bank <= MAX_MONEY):
                    raise ValueError("--fraction must be in (0, 1] and --bankroll in (0, 1e12]")
                k = kelly_fraction(p, q, f / a.count)
                stake = (k * frac * bank).quantize(CENT, rounding=ROUND_HALF_UP)
                n = int(stake / (p + f / a.count))
                print(f"full Kelly {fmt(k * 100, '0.01')}% of bankroll; at {plain(frac)} Kelly spend {stake} "
                      f"= about {n} contracts (fees: {a.venue})")
        elif a.cmd == "arb":
            y, n = check_price(D(a.yes), "yes"), check_price(D(a.no), "no")
            c = check_count(D(a.count))
            fy = fee(a.venue_yes, y, c, D(a.rate_yes) if a.rate_yes else None)
            fn = fee(a.venue_no, n, c, D(a.rate_no) if a.rate_no else None)
            r = arbitrage(y, n, c, fy, fn)
            word = "LOCKED" if r["profit"] > 0 else "NO ARB"
            print(f"{word}: cost {fmt(r['cost'])} for payout {plain(r['payout'])} -> profit {fmt(r['profit'])} "
                  f"({fmt(r['return_pct'], '0.01')}%)")
            print("only if both markets resolve on the same event, source and time; read both rule sets "
                  "(a Polymarket 50-50 resolution pays $0.50 a share and breaks the hedge)")
        elif a.cmd == "odds":
            q = american_to_prob(D(a.american)) if a.american else decimal_to_prob(D(a.decimal))
            print(f"implied probability {fmt(q)} (includes the bookmaker's margin)")
        elif a.cmd == "devig":
            ps = [D(x) for x in a.prices]
            print(f"overround {fmt((sum(ps) - 1) * 100, '0.01')}%; fair: " + " ".join(fmt(x) for x in devig(ps)))
    except (ValueError, DecimalException) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
