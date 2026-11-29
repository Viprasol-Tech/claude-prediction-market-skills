#!/usr/bin/env python3
"""Read a Kalshi or Polymarket order book and price a fill before you send an order.

Part of claude-prediction-market-skills by Viprasol Tech Private Limited.

Kalshi returns BIDS ONLY: `orderbook_fp.yes_dollars` and `orderbook_fp.no_dollars`,
each [[price_dollars, count_fp], ...] sorted ascending (best bid last). A YES ask
is a NO bid seen from the other side: YES ask = 1 - NO bid. Polymarket returns
`bids` and `asks` as [{"price": "...", "size": "..."}] for one outcome token.

  python book.py kalshi_book.json                         # top of book, spread, depth for YES and NO
  python book.py kalshi_book.json --buy yes --count 250   # walk the book: average and worst price
  python book.py pm_book.json --sell yes --count 40 --limit 0.38
  python book.py kalshi_book.json --check-price 0.415 --ranges market.json
  python book.py --self-test

Reads a saved JSON response; it never calls an exchange.
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import ROUND_HALF_UP, Decimal, DecimalException, InvalidOperation

ONE = Decimal(1)
MAX_SIZE = Decimal(10) ** 9      # sanity bound on any size or count


def D(x) -> Decimal:
    try:
        d = Decimal(str(x))
    except InvalidOperation as exc:
        raise ValueError(f"not a number: {x!r}") from exc
    if not d.is_finite():
        raise ValueError(f"not a finite number: {x!r}")
    return d


def _levels(rows, name: str) -> list[tuple[Decimal, Decimal]]:
    out = []
    for r in rows or []:
        p, q = (r["price"], r["size"]) if isinstance(r, dict) else (r[0], r[1])
        p, q = D(p), D(q)
        if not Decimal(0) < p < ONE:
            raise ValueError(f"{name}: price {p} outside (0, 1); prices must be dollars, not cents")
        if q < 0 or q > MAX_SIZE:
            raise ValueError(f"{name}: size {q} outside 0..1e9")
        if q > 0:
            out.append((p, q))
    return out


def load_book(doc: dict, pm_token: str = "yes") -> dict:
    """Normalise to {'yes': {'bids': [...], 'asks': [...]}, 'no': {...}}, best price first.

    A Polymarket book is for one outcome token; pm_token says whether the saved file is the YES or NO token."""
    if "orderbook_fp" in doc or "yes_dollars" in doc:
        ob = doc.get("orderbook_fp", doc)
        yes_b = _levels(ob.get("yes_dollars"), "yes_dollars")
        no_b = _levels(ob.get("no_dollars"), "no_dollars")
        book = {"yes": {"bids": yes_b, "asks": [(ONE - p, q) for p, q in no_b]},
                "no": {"bids": no_b, "asks": [(ONE - p, q) for p, q in yes_b]}, "venue": "kalshi"}
    elif "bids" in doc or "asks" in doc:
        bids, asks = _levels(doc.get("bids"), "bids"), _levels(doc.get("asks"), "asks")
        book = {"yes": {"bids": bids, "asks": asks},
                "no": {"bids": [(ONE - p, q) for p, q in asks], "asks": [(ONE - p, q) for p, q in bids]},
                "venue": "polymarket"}
        if pm_token == "no":
            book["yes"], book["no"] = book["no"], book["yes"]
    else:
        raise ValueError("unrecognised book: expected Kalshi orderbook_fp or Polymarket bids/asks")
    for side in ("yes", "no"):
        book[side]["bids"].sort(key=lambda lv: lv[0], reverse=True)   # never trust the wire order
        book[side]["asks"].sort(key=lambda lv: lv[0])
    yb, ya = book["yes"]["bids"], book["yes"]["asks"]
    if yb and ya and yb[0][0] >= ya[0][0]:
        kind = "locked" if yb[0][0] == ya[0][0] else "crossed"
        raise ValueError(f"{kind} book: YES bid {yb[0][0]} vs YES ask {ya[0][0]} (stale or mis-parsed snapshot; "
                         "resting orders would have matched)")
    return book


def walk(levels: list[tuple[Decimal, Decimal]], count: Decimal, limit: Decimal | None, buying: bool) -> dict:
    """Fill `count` against `levels` (best first), stopping at `limit`. Returns fill stats."""
    filled, cost, worst, used = Decimal(0), Decimal(0), None, 0
    for p, q in levels:
        if limit is not None and ((buying and p > limit) or (not buying and p < limit)):
            break
        take = min(q, count - filled)
        filled += take
        cost += take * p
        worst, used = p, used + 1
        if filled >= count:
            break
    avg = cost / filled if filled else None
    best = levels[0][0] if levels else None
    slip = (avg - best if buying else best - avg) if avg is not None else None
    return {"filled": filled, "unfilled": count - filled, "cost": cost, "avg": avg, "worst": worst,
            "levels": used, "slippage": slip}


def on_grid(price: Decimal, ranges: list[dict]) -> bool:
    """Kalshi price_ranges: [{'start','end','step'}]; a tradable price is inside (0, 1) and on the step grid
    of a range that contains it (a boundary shared by two ranges counts if either grid has it)."""
    if not Decimal(0) < price < ONE:
        return False
    for r in ranges:
        start, end, step = D(r["start"]), D(r["end"]), D(r["step"])
        if step <= 0:
            raise ValueError(f"price_ranges step must be positive (got {step})")
        if start <= price <= end and (price - start) % step == 0:
            return True
    return False


def q4(x) -> str:
    return "-" if x is None else str(D(x).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def summary(book: dict) -> list[str]:
    out = []
    for side in ("yes", "no"):
        b, a = book[side]["bids"], book[side]["asks"]
        bb, ba = (b[0][0] if b else None), (a[0][0] if a else None)
        spread = (ba - bb) if bb is not None and ba is not None else None
        mid = (ba + bb) / 2 if spread is not None else None
        out.append(f"{side.upper():3} bid {q4(bb)} x {q4(b[0][1]) if b else '-'}  ask {q4(ba)} x "
                   f"{q4(a[0][1]) if a else '-'}  spread {q4(spread)}  mid {q4(mid)}  "
                   f"depth bid {q4(sum(q for _, q in b))} ask {q4(sum(q for _, q in a))}")
    return out


SAMPLE_KALSHI = {"orderbook_fp": {"yes_dollars": [["0.3800", "300.00"], ["0.4000", "150.00"], ["0.4100", "50.00"]],
                                  "no_dollars": [["0.5300", "400.00"], ["0.5500", "100.00"], ["0.5700", "80.00"]]}}


def _self_test() -> None:
    b = load_book(SAMPLE_KALSHI)
    assert b["yes"]["bids"][0] == (D("0.41"), D(50)), b["yes"]["bids"]       # best bid is the LAST wire row
    assert b["yes"]["asks"][0] == (D("0.43"), D(80)), b["yes"]["asks"]       # 1 - best NO bid 0.57
    assert b["no"]["asks"][0] == (D("0.59"), D(50))
    w = walk(b["yes"]["asks"], D(250), None, True)       # 80 @0.43 + 100 @0.45 + 70 @0.47
    assert w["filled"] == 250
    assert w["cost"] == D(80) * D("0.43") + D(100) * D("0.45") + D(70) * D("0.47"), w
    assert w["worst"] == D("0.47") and w["levels"] == 3
    lim = walk(b["yes"]["asks"], D(250), D("0.45"), True)
    assert lim["filled"] == 180 and lim["unfilled"] == 70
    sell = walk(b["yes"]["bids"], D(100), D("0.40"), False)
    assert sell["filled"] == 100 and sell["worst"] == D("0.40")
    pm = load_book({"bids": [{"price": "0.40", "size": "10"}, {"price": "0.42", "size": "5"}],
                    "asks": [{"price": "0.47", "size": "8"}, {"price": "0.45", "size": "3"}]})
    assert pm["yes"]["bids"][0][0] == D("0.42") and pm["yes"]["asks"][0][0] == D("0.45")
    assert pm["no"]["asks"][0] == (D("0.58"), D(5))
    for bad in ({"orderbook_fp": {"yes_dollars": [[41, 10]], "no_dollars": []}},
                {"orderbook_fp": {"yes_dollars": [["0.60", "1"]], "no_dollars": [["0.50", "1"]]}},
                {"foo": 1}):
        try:
            load_book(bad)
        except ValueError:
            continue
        raise AssertionError(f"bad book accepted: {bad}")
    ranges = [{"start": "0.0000", "end": "0.0100", "step": "0.0001"}, {"start": "0.0100", "end": "0.9900", "step": "0.0010"},
              {"start": "0.9900", "end": "1.0000", "step": "0.0001"}]
    assert on_grid(D("0.415"), ranges) and not on_grid(D("0.4155"), ranges) and on_grid(D("0.0042"), ranges)
    assert not on_grid(D("0.415"), [{"start": "0", "end": "1", "step": "0.01"}])
    assert not on_grid(D("1"), ranges) and not on_grid(D("0"), ranges) and on_grid(D("0.99"), ranges)
    flipped = load_book({"bids": [{"price": "0.55", "size": "4"}], "asks": [{"price": "0.58", "size": "6"}]}, "no")
    assert flipped["no"]["bids"][0] == (D("0.55"), D(4)) and flipped["yes"]["asks"][0] == (D("0.45"), D(4))
    try:
        load_book({"bids": [{"price": "0.5", "size": "1"}], "asks": [{"price": "0.5", "size": "1"}]})
    except ValueError as exc:
        assert "locked" in str(exc)
    else:
        raise AssertionError("locked book accepted")
    print("book self-test passed")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Price a fill against a saved Kalshi or Polymarket order book")
    ap.add_argument("file", nargs="?", help="saved order book JSON")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--buy", choices=["yes", "no"])
    g.add_argument("--sell", choices=["yes", "no"])
    ap.add_argument("--count", help="contracts to fill")
    ap.add_argument("--limit", help="worst price you accept (dollars)")
    ap.add_argument("--check-price", help="is this price on the market's tick grid?")
    ap.add_argument("--ranges", help="JSON with price_ranges (a Kalshi market response) for --check-price")
    ap.add_argument("--pm-token", choices=["yes", "no"], default="yes",
                    help="Polymarket only: which outcome token the saved book is for (default yes)")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        _self_test()
        return 0
    if not a.file:
        ap.print_help()
        return 2
    try:
        with open(a.file, encoding="utf-8") as fh:
            doc = json.load(fh)
        if not isinstance(doc, dict):
            raise ValueError("expected a JSON object")  # noqa: TRY004 - reported as a user error
        side = a.buy or a.sell
        count = limit = None
        if side:
            if not a.count:
                raise ValueError("--buy/--sell need --count")
            count = D(a.count)
            if not 0 < count <= MAX_SIZE:
                raise ValueError("--count must be in (0, 1e9]")
            limit = D(a.limit) if a.limit else None
            if limit is not None and not Decimal(0) < limit < ONE:
                raise ValueError(f"--limit must be a dollar price between 0 and 1 (got {limit}); use 0.45, not 45")
        book = load_book(doc, a.pm_token)
        print(f"{book['venue']} book" + (f" ({a.pm_token.upper()} token as saved)" if book["venue"] == "polymarket" else ""))
        print("\n".join(summary(book)))
        if a.check_price:
            if not a.ranges:
                raise ValueError("--check-price needs --ranges")
            with open(a.ranges, encoding="utf-8") as fh:
                m = json.load(fh)
            ranges = (m.get("market", m) if isinstance(m, dict) else {}).get("price_ranges")
            if not ranges:
                raise ValueError("no price_ranges in --ranges file")
            p = D(a.check_price)
            print(f"price {p}: " + ("on the tick grid" if on_grid(p, ranges) else "OFF the tick grid (rejected)"))
        if side:
            buying = bool(a.buy)
            w = walk(book[side]["asks" if buying else "bids"], count, limit, buying)
            verb = "buy" if buying else "sell"
            if not w["filled"]:
                print(f"{verb} {side.upper()} {count}: nothing fillable" + (f" within {limit}" if limit else ""))
                return 1
            print(f"{verb} {side.upper()} {count}: filled {q4(w['filled'])} over {w['levels']} levels, "
                  f"avg {q4(w['avg'])}, worst {q4(w['worst'])}, slippage {q4(w['slippage'])} vs best, "
                  f"{'cost' if buying else 'proceeds'} {q4(w['cost'])} before fees")
            if w["unfilled"] > 0:
                print(f"unfilled {q4(w['unfilled'])}" + (f" (limit {limit})" if limit else " (book too thin)"))
                return 1
    except (OSError, ValueError, KeyError, IndexError, TypeError, DecimalException) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
