#!/usr/bin/env python3
"""Keyless command-line client for the TarifaOficio USA public API."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE_URL = "https://tarifa.listingrail.com"
USER_AGENT = "tarifaoficio-skill-cli/1.0"


def resolve_base_url(args: argparse.Namespace) -> str:
    base = args.base_url or os.environ.get("TARIFAOFICIO_BASE_URL") or DEFAULT_BASE_URL
    return base.rstrip("/")


def build_url(base: str, path: str, params: dict[str, object]) -> str:
    clean = {key: value for key, value in params.items() if value is not None}
    if not clean:
        return base + path
    normalized = {
        key: int(value) if isinstance(value, float) and value.is_integer() else value
        for key, value in clean.items()
    }
    return f"{base}{path}?{urllib.parse.urlencode(normalized)}"


def send_json(method: str, url: str, payload: dict[str, object] | None = None) -> dict:
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(raw)
            detail = parsed.get("message") or parsed.get("error") or raw
        except json.JSONDecodeError:
            detail = raw.strip() or str(exc.reason)
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error: {exc.reason}") from exc


def split_list(value: str | None) -> list[str] | None:
    if not value:
        return None
    items = [item.strip() for item in value.split(",") if item.strip()]
    return items or None


def price_params(args: argparse.Namespace) -> dict[str, object]:
    return {
        "state": args.state,
        "trade": args.trade,
        "quantity": args.quantity,
        "service_level": args.service_level,
        "frequency": args.frequency,
        "metro": args.metro,
        "addons": args.addons,
        "profit_margin_pct": args.profit_margin_pct,
    }


def quote_payload(args: argparse.Namespace) -> dict[str, object]:
    payload: dict[str, object] = {
        "state": args.state,
        "trade": args.trade,
        "language": args.language,
    }
    optional = {
        "quantity": args.quantity,
        "service_level": args.service_level,
        "frequency": args.frequency,
        "metro": args.metro,
        "addons": split_list(args.addons),
        "profit_margin_pct": args.profit_margin_pct,
        "client_name": args.client_name,
        "business_name": args.business_name,
    }
    for key, value in optional.items():
        if value is not None:
            payload[key] = value
    return payload


def run(args: argparse.Namespace) -> int:
    base = resolve_base_url(args)
    command = args.command

    if command == "trades":
        url = build_url(base, "/api/v1/trades", {})
        if args.dry_run:
            print(url)
            return 0
        print(json.dumps(send_json("GET", url), indent=2, ensure_ascii=False))
        return 0

    if command == "states":
        url = build_url(base, "/api/v1/states", {})
        if args.dry_run:
            print(url)
            return 0
        print(json.dumps(send_json("GET", url), indent=2, ensure_ascii=False))
        return 0

    if command == "price":
        url = build_url(base, "/api/v1/price", price_params(args))
        if args.dry_run:
            print(url)
            return 0
        print(json.dumps(send_json("GET", url), indent=2, ensure_ascii=False))
        return 0

    if command == "compare":
        url = build_url(
            base,
            "/api/v1/compare",
            {"trade": args.trade, "states": args.states, "quantity": args.quantity},
        )
        if args.dry_run:
            print(url)
            return 0
        print(json.dumps(send_json("GET", url), indent=2, ensure_ascii=False))
        return 0

    if command == "quote":
        url = build_url(base, "/api/v1/quote", {})
        payload = quote_payload(args)
        if args.dry_run:
            print(f"POST {url}")
            print(json.dumps(payload, indent=2, ensure_ascii=False))
            return 0
        print(json.dumps(send_json("POST", url, payload), indent=2, ensure_ascii=False))
        return 0

    raise RuntimeError(f"Unknown command: {command}")


def add_quote_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--state", required=True, help="US state slug, name or 2-letter code, for example TX")
    parser.add_argument("--trade", required=True, help="Trade slug from the trades command")
    parser.add_argument("--language", default="bilingual", choices=["en", "es", "bilingual"])
    parser.add_argument("--quantity", type=float, default=None)
    parser.add_argument("--service-level", default=None)
    parser.add_argument("--frequency", default=None)
    parser.add_argument("--metro", default=None)
    parser.add_argument("--addons", default=None, help="Comma-separated add-on IDs")
    parser.add_argument("--profit-margin-pct", type=float, default=None)
    parser.add_argument("--client-name", default=None)
    parser.add_argument("--business-name", default=None)
    parser.add_argument("--dry-run", action="store_true")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="TarifaOficio USA keyless API client")
    parser.add_argument("--base-url", default=None, help="Override the API base URL")
    sub = parser.add_subparsers(dest="command", required=True)

    trades = sub.add_parser("trades", help="List the 10 trades and pricing plans")
    trades.add_argument("--dry-run", action="store_true")

    states = sub.add_parser("states", help="List the 50 US states and metros")
    states.add_argument("--dry-run", action="store_true")

    price = sub.add_parser("price", help="Calculate one trade price for a state")
    price.add_argument("--state", required=True)
    price.add_argument("--trade", required=True)
    price.add_argument("--quantity", type=float, default=None)
    price.add_argument("--service-level", default=None)
    price.add_argument("--frequency", default=None)
    price.add_argument("--metro", default=None)
    price.add_argument("--addons", default=None, help="Comma-separated add-on IDs")
    price.add_argument("--profit-margin-pct", type=float, default=None)
    price.add_argument("--dry-run", action="store_true")

    compare = sub.add_parser("compare", help="Compare one trade across up to 10 states")
    compare.add_argument("--trade", required=True)
    compare.add_argument("--states", default=None, help="Comma-separated state codes, slugs or names")
    compare.add_argument("--quantity", type=float, default=None)
    compare.add_argument("--dry-run", action="store_true")

    quote = sub.add_parser("quote", help="Draft an English, Spanish or bilingual quote")
    add_quote_options(quote)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
