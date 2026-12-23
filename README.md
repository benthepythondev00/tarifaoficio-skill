# TarifaOficio USA: Agent Skill for US home-service pricing and bilingual quotes

TarifaOficio USA is a Spanish-first pricing calculator, bilingual document studio and free keyless API for US home-service contractors. It covers 50 US states and 10 trades (500 calculators) with flat-rate ranges indexed to BLS OEWS wage data, BEA Regional Price Parities and 2026 state minimum wage floors, and it drafts English, Spanish or bilingual quotes with Zelle, Venmo or Cash App payment instructions.

This repository packages the live product as a portable Agent Skill (`skills/tarifaoficio/SKILL.md`), a remote MCP server configuration and a zero-dependency Python CLI. It works with Claude Code, Cursor, Codex, Gemini CLI and other clients that load [Agent Skills](https://agentskills.io).

## Install

```bash
npx skills add benthepythondev00/tarifaoficio-skill --skill tarifaoficio -y
```

Or copy `skills/tarifaoficio/SKILL.md` into your skills directory. No account, API key or signup is needed for any REST endpoint or MCP tool.

Listed on Skills.sh: https://www.skills.sh/benthepythondev00/tarifaoficio-skill/tarifaoficio

## Quick start

List the 10 trades and current plan prices:

```bash
curl -s 'https://tarifa.listingrail.com/api/v1/trades'
```

List the 50 states with 2026 minimum wage, labor multiplier, sales tax and metros:

```bash
curl -s 'https://tarifa.listingrail.com/api/v1/states'
```

Price a standard house cleaning in Austin, Texas:

```bash
curl -s 'https://tarifa.listingrail.com/api/v1/price?state=TX&trade=limpieza-residencial&metro=Austin&quantity=3'
```

Compare handyman rates across Texas, California and Florida:

```bash
curl -s 'https://tarifa.listingrail.com/api/v1/compare?trade=handyman&states=TX,CA,FL'
```

Draft a bilingual quote:

```bash
curl -s -X POST https://tarifa.listingrail.com/api/v1/quote \
  -H 'Content-Type: application/json' \
  -d '{"state":"TX","trade":"limpieza-residencial","language":"bilingual","quantity":3}'
```

Bundled CLI (Python 3.9+ standard library only):

```bash
python3 skills/tarifaoficio/scripts/tarifaoficio.py trades
python3 skills/tarifaoficio/scripts/tarifaoficio.py states
python3 skills/tarifaoficio/scripts/tarifaoficio.py price --state TX --trade limpieza-residencial --metro Austin --quantity 3
python3 skills/tarifaoficio/scripts/tarifaoficio.py compare --trade handyman --states TX,CA,FL
python3 skills/tarifaoficio/scripts/tarifaoficio.py quote --state TX --trade limpieza-residencial --language bilingual
python3 skills/tarifaoficio/scripts/tarifaoficio.py price --state TX --trade limpieza-residencial --dry-run
```

## Remote MCP server

`mcp.json` points at the Streamable HTTP endpoint:

```json
{
  "mcpServers": {
    "tarifaoficio": {
      "type": "http",
      "url": "https://tarifa.listingrail.com/mcp"
    }
  }
}
```

The endpoint answers JSON-RPC 2.0 over HTTP with four read-only keyless tools: `list_trades_and_states`, `calculate_trade_price`, `generate_bilingual_quote_draft` and `compare_state_rates`. All tools are free and require no API key.

Example call:

```bash
curl -s https://tarifa.listingrail.com/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"calculate_trade_price","arguments":{"state":"TX","trade":"limpieza-residencial","metro":"Austin","quantity":3}}}'
```

## What one call returns

A price response includes `pricing.recommended_low_usd`, `recommended_mid_usd`, `recommended_high_usd`, `effective_hourly_usd`, `estimated_hours`, `labor_cost_usd`, `materials_cost_usd`, `overhead_cost_usd`, `addons_cost_usd`, `net_profit_estimate_usd`, `applied_multiplier` and `location_label`, plus `metro_benchmarks` and `tier_benchmarks`. A quote response includes `quote_text`, `recommended_mid_usd`, `recommended_range_usd`, `payment_methods_supported` and `next_step.pdf_quote_builder_url`. See `skills/tarifaoficio/references/output-fields.md` for every field.

## Limits and traps

- Trade slugs are Spanish. `trade=cleaning` returns HTTP 400 with the supported list. Take slugs from `/api/v1/trades`.
- Unknown states return HTTP 400, but unknown or out-of-state metros are silently ignored: `input.metroIndex` becomes `-1` and `pricing.location_label` falls back to the state average. Check `location_label` before claiming a city rate.
- Unknown `service_level`, `frequency` or add-on IDs return HTTP 200 with the value echoed and no effect on price.
- `profit_margin_pct` is documented as 5 to 45 (default 20), but REST accepts 2 or 60 without clamping. Stay within 5 to 45.
- `/api/v1/compare` keeps only the first 10 states when given 11 or more.
- `POST /api/v1/quote` returns quote text and a PDF builder link, not a PDF. `POST /api/pdf` returns PDF bytes and enforces 1 free watermarked PDF per browser cookie (`HTTP 402 FREE_LIMIT_REACHED` after that).
- The skill only drafts documents. It never sends messages, moves money or invents client or business names. Pass `client_name` or `business_name` only from user input.
- MCP JSON-RPC errors return HTTP 200 with an `error` object; an unknown tool uses code `-32602`.
- Estimates are advisory, not legal, tax or accounting advice. This is not an import or export tariff API and is not affiliated with BLS or BEA.

## Pricing checked 2026-12-23

Read `GET https://tarifa.listingrail.com/api/v1/trades` (`pricing_plans`) for the current list. The live response on 2026-12-23 listed:

| Item | Price | Highlights |
| --- | --- | --- |
| REST API and MCP tools | `$0` | Unlimited read-only lookups and quote drafts, no account or API key |
| Free PDF | `$0` | 1 watermarked PDF quote, contract or invoice without signup |
| TarifaOficio Pro monthly | `$19/mo` | Unlimited unwatermarked PDFs, custom branding, ESIGN contracts, saved clients, 0% per-invoice fee |
| TarifaOficio Pro annual | `$149/yr` (`$12.42/mo` equivalent) | Same Pro features billed yearly |

## Verification

Live checks on 2026-12-23:

- `GET /health`: HTTP 200 `{"ok":true,"states":50,"trades":10,"calculatorPages":500}`.
- `GET /api/v1/trades`: HTTP 200, 10 trades, `data_updated` `2026-11-28`.
- `GET /api/v1/states`: HTTP 200, 50 states.
- `GET /api/v1/price?state=TX&trade=limpieza-residencial&metro=Austin&quantity=3`: HTTP 200, mid `$285` (range `$250` to `$330`), effective hourly `$81`.
- `GET /api/v1/compare?trade=handyman&states=TX,CA,FL`: HTTP 200, mid `$390`, `$535`, `$405`.
- `POST /api/v1/quote` bilingual TX cleaning: HTTP 200, mid `$265` (range `$235` to `$305`).
- `POST /mcp` `tools/list`: HTTP 200 with 4 tools; `initialize` returned server name `tarifaoficio`.
- `GET /api/pdf`: HTTP 200, `freeLimit` 1.

## Files

- `skills/tarifaoficio/SKILL.md`: the Agent Skill
- `skills/tarifaoficio/mcp.json`: remote MCP client config
- `skills/tarifaoficio/scripts/tarifaoficio.py`: zero-dependency CLI
- `skills/tarifaoficio/references/`: endpoints, output fields, pricing and limits
- `skills/tarifaoficio/examples/`: live responses captured 2026-12-23
- `tests/test_skill.py`: offline tests
