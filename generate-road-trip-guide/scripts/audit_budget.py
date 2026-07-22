#!/usr/bin/env python3
"""Independently audit party, per-person, scenario, and deposit totals."""

from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import sys


SPEND_UNITS = {"per_person", "per_room_night", "per_car_day", "per_party", "per_vehicle"}
ALL_UNITS = SPEND_UNITS | {"deposit_only"}


def money(value: object) -> Decimal:
    return Decimal(str(value))


def rounded(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def line_total(item: dict, cfg: dict) -> tuple[Decimal, Decimal]:
    unit = item.get("unit")
    if unit not in ALL_UNITS:
        raise ValueError(f"unsupported unit for {item.get('name')!r}: {unit!r}")
    low, high = money(item["low"]), money(item["high"])
    if low < 0 or high < low:
        raise ValueError(f"invalid range for {item.get('name')!r}: {low}..{high}")
    quantity = money(item.get("quantity", 1))
    if quantity < 0:
        raise ValueError(f"negative quantity for {item.get('name')!r}")
    if unit == "per_person":
        multiplier = money(cfg["travelers"]) * quantity
    elif unit == "per_room_night":
        multiplier = money(cfg.get("rooms", 1)) * quantity
    elif unit == "per_car_day":
        multiplier = money(cfg.get("cars", 1)) * quantity
    else:
        multiplier = quantity
    return low * multiplier, high * multiplier


def add_pair(a: tuple[Decimal, Decimal], b: tuple[Decimal, Decimal]) -> tuple[Decimal, Decimal]:
    return a[0] + b[0], a[1] + b[1]


def subtract_pair(a: tuple[Decimal, Decimal], b: tuple[Decimal, Decimal]) -> tuple[Decimal, Decimal]:
    return a[0] - b[0], a[1] - b[1]


def display(pair: tuple[Decimal, Decimal], travelers: int) -> dict:
    return {
        "party_low": rounded(pair[0]),
        "party_high": rounded(pair[1]),
        "per_person_low": rounded(pair[0] / travelers),
        "per_person_high": rounded(pair[1] / travelers),
    }


def audit(cfg: dict) -> dict:
    travelers = int(cfg.get("travelers", 0))
    if travelers <= 0:
        raise ValueError("travelers must be a positive integer")
    items = cfg.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("items must be a non-empty list")

    named: dict[str, tuple[Decimal, Decimal]] = {}
    base = (Decimal(0), Decimal(0))
    deposits = (Decimal(0), Decimal(0))
    skipped_included: list[str] = []

    for item in items:
        name = item.get("name")
        if not name or name in named:
            raise ValueError(f"every item needs a unique name; got {name!r}")
        pair = line_total(item, cfg)
        named[name] = pair
        if item.get("included_in"):
            skipped_included.append(name)
            continue
        if item.get("unit") == "deposit_only":
            deposits = add_pair(deposits, pair)
        elif item.get("required", True):
            base = add_pair(base, pair)

    result = {
        "currency": cfg.get("reporting_currency", "CNY"),
        "travelers": travelers,
        "base": display(base, travelers),
        "deposits_not_spend": display(deposits, travelers),
        "included_items_excluded": skipped_included,
        "scenarios": {},
    }

    contingency = money(cfg.get("contingency", 0))
    if contingency < 0:
        raise ValueError("contingency cannot be negative")
    result["base_with_contingency"] = display(
        add_pair(base, (contingency, contingency)), travelers
    )

    for scenario in cfg.get("scenarios", []):
        scenario_name = scenario.get("name")
        if not scenario_name or scenario_name in result["scenarios"]:
            raise ValueError(f"scenario needs a unique name; got {scenario_name!r}")
        total = base
        for name in scenario.get("remove", []):
            if name not in named:
                raise ValueError(f"scenario {scenario_name!r} removes unknown item {name!r}")
            total = subtract_pair(total, named[name])
        for name in scenario.get("add", []):
            if name not in named:
                raise ValueError(f"scenario {scenario_name!r} adds unknown item {name!r}")
            total = add_pair(total, named[name])
        result["scenarios"][scenario_name] = {
            **display(total, travelers),
            "with_contingency": display(
                add_pair(total, (contingency, contingency)), travelers
            ),
        }
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path, help="budget JSON input")
    parser.add_argument("--output", type=Path, help="optional output JSON")
    args = parser.parse_args()
    try:
        result = audit(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(f"budget audit failed: {exc}", file=sys.stderr)
        return 1
    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
