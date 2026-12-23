# TarifaOficio USA API endpoints

Base URL: https://tarifa.listingrail.com
OpenAPI 3.1: https://tarifa.listingrail.com/openapi.json
Authentication: none. No API key, token, account or signup is used by any REST endpoint or MCP tool.
Data updated: 2026-11-28. Verified live on 2026-12-23.

## Discovery and health

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Service health: `{ok, states, trades, calculatorPages}`. On 2026-12-23: `{"ok":true,"states":50,"trades":10,"calculatorPages":500}` |
| `GET` | `/api/v1/trades` | 10 trades with slugs, Spanish and English names, units, base hourly USD, minimum visit USD, default quantity, service levels, frequencies, add-ons, MCP guide URL and `pricing_plans` |
| `GET` | `/api/v1/states` | 50 states with slug, 2-letter abbreviation, Spanish and English names, labor multiplier, 2026 minimum wage USD, sales tax percent and metro names |
| `GET` | `/openapi.json` | Curated OpenAPI 3.1 specification (8 paths) |
| `GET` | `/llms.txt` | Agent index of pages, endpoints, MCP tools and Markdown twins |

## Pricing

| Method | Path | Required | Optional | Notes |
| --- | --- | --- | --- | --- |
| `GET` | `/api/v1/price` | `state`, `trade` | `quantity`, `service_level`, `frequency`, `metro`, `addons`, `profit_margin_pct` | Returns low, mid and high USD, effective hourly rate, hours, labor, materials, overhead, add-ons, net profit, multiplier, location label, metro benchmarks, tier benchmarks, tax and licensing notes and links |
| `GET` | `/api/v1/compare` | `trade` | `states`, `quantity` | Up to 10 states. Defaults to TX, CA, FL, NY, IL, AZ. Passing more than 10 keeps the first 10 with HTTP 200 |

Parameter details:

- `state`: state slug (`texas`, `nueva-york`), English or Spanish name (`New York`, `Nueva York`) or 2-letter code (`TX`). Unknown values return HTTP 400 `INVALID_PARAMETER`.
- `trade`: exact slug from `/api/v1/trades`: `limpieza-residencial`, `jardineria`, `pintura`, `handyman`, `lavado-a-presion`, `remocion-de-nieve`, `limpieza-airbnb`, `limpieza-oficinas`, `retiro-de-basura`, `mantenimiento-piscinas`. Unknown values return HTTP 400 with the supported list.
- `quantity`: number in the trade unit. Trade defaults: cleaning 3 bedrooms, landscaping 5 x 1,000 sq ft, painting 12 x 100 sq ft, handyman 3 hours, pressure washing 10 x 100 sq ft, snow removal 4 bays, Airbnb 2 bedrooms, office 2 x 1,000 sq ft, junk 2 quarter loads, pool 4 monthly visits.
- `service_level`: value from the trade `service_levels` list. Example cleaning values: `estandar`, `profunda`, `mudanza`.
- `frequency`: value from the trade `frequencies` list. Example cleaning values: `unica`, `semanal`, `quincenal`, `mensual`.
- `metro`: metro name inside the selected state, for example `Austin`, `Miami`, `Los Angeles`. Unknown or out-of-state metros are silently ignored and fall back to the state average.
- `addons`: comma-separated add-on IDs from the trade `addons` list, for example `horno,ventanas` for `limpieza-residencial`.
- `profit_margin_pct`: target profit margin. MCP schema documents minimum 5 and maximum 45, default 20. REST accepts values outside that range (tested 2 and 60) without clamping, so keep callers within 5 to 45.
- Unknown `service_level`, `frequency` or add-on IDs return HTTP 200, are echoed in `input`, and do not change the price.

## Quote draft

`POST /api/v1/quote` with a JSON object. The request is processed in memory and not stored.

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `state` | string | yes | Same resolution as `/api/v1/price` |
| `trade` | string | yes | Trade slug |
| `language` | string | no | `en`, `es` or `bilingual` (default) |
| `quantity` | number | no | Job size in the trade unit |
| `service_level` | string | no | Trade service level value |
| `frequency` | string | no | Trade frequency value |
| `metro` | string | no | Metro name inside the state |
| `addons` | array of strings | no | Add-on IDs |
| `profit_margin_pct` | number | no | 5 to 45, default 20 |
| `client_name` | string | no | Used only in the returned quote text |
| `business_name` | string | no | Used only in the returned quote text |

The response includes `state`, `trade`, `language`, `recommended_mid_usd`, `recommended_range_usd`, `quote_text`, `payment_methods_supported` (Zelle, Venmo, Cash App, Check, Cash) and `next_step` with `message_es`, `pdf_quote_builder_url` and `pro_upgrade_url`.

## PDF documents

| Method | Path | Notes |
| --- | --- | --- |
| `GET` | `/api/pdf` | Returns the caller PDF quota: `{ok, isPro, planId, watermarked, freeUsed, freeRemaining, freeLimit}`. Free limit is 1 PDF per HttpOnly cookie `to_free_pdf_v1` |
| `POST` | `/api/pdf` | Returns `application/pdf` bytes. Free PDFs carry a watermark; Pro removes it |

Required JSON body fields for `POST /api/pdf`: `docType` (`quote`, `contract` or `invoice`), `language` (`en` or `bilingual`) and non-empty `lineItems` (1 to 25 items with `quantity` and `unitPrice`). Optional fields: `documentNumber`, `issueDate`, `dueDate`, `stateNameEs`, `stateNameEn`, `stateAbbr`, `tradeNameEs`, `tradeNameEn`, `business`, `client`, `salesTaxPct` (0 to 20), `depositPct` (0 to 100), `amountPaidUsd`, `scopeNotesEs`, `scopeNotesEn`, `warrantyDays` (0 to 365), `cancellationHours` (0 to 168), `payment` and `signature`.

Response headers include `X-TarifaOficio-Plan`, `X-TarifaOficio-Watermarked` (`1` or `0`), `X-TarifaOficio-Free-Remaining` and `X-TarifaOficio-Esign-Id`. After the free PDF is used the endpoint returns HTTP 402 with `errorCode: "FREE_LIMIT_REACHED"` and `upgradeUrl: "/pro"`.

Because the free quota lives in a browser cookie, an agent that calls the API from a server should return `next_step.pdf_quote_builder_url` instead of retrying `POST /api/pdf`.

## Remote MCP server

`POST https://tarifa.listingrail.com/mcp` speaks Streamable HTTP JSON-RPC 2.0. Send `Content-Type: application/json` and `Accept: application/json, text/event-stream`.

`initialize` on 2026-12-23 returned server name `tarifaoficio`, title `TarifaOficio USA` followed by `US Home Services Pricing & Bilingual Quotes`, version `1.0.0`, protocol `2025-03-26`.

Read-only tools:

| Tool | Required | Optional | Returns |
| --- | --- | --- | --- |
| `list_trades_and_states` | none | `include_states` boolean (default true) | Trades catalog and, when enabled, 50 states |
| `calculate_trade_price` | `state`, `trade` | `quantity`, `service_level`, `frequency`, `metro`, `addons`, `profit_margin_pct` (5 to 45) | Same pricing payload as `/api/v1/price` |
| `generate_bilingual_quote_draft` | `state`, `trade` | `language` (`en`, `es`, `bilingual`), quote fields, `client_name`, `business_name` | Same quote payload as `/api/v1/quote` |
| `compare_state_rates` | `trade` | `states` (up to 10), `quantity` | Same comparison payload as `/api/v1/compare` |

All tools are free and keyless. JSON-RPC errors arrive with HTTP 200 in the `error` object; an unknown tool returns code `-32602`.

Example call:

```bash
curl -s https://tarifa.listingrail.com/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"calculate_trade_price","arguments":{"state":"TX","trade":"limpieza-residencial","metro":"Austin","quantity":3}}}'
```

## Error shape

REST errors return JSON:

```json
{"ok": false, "errorCode": "INVALID_PARAMETER", "message": "Unknown trade \"cleaning\". Supported slugs: limpieza-residencial, jardineria, pintura, handyman, lavado-a-presion, remocion-de-nieve, limpieza-airbnb, limpieza-oficinas, retiro-de-basura, mantenimiento-piscinas."}
```

HTTP 400 covers missing or invalid parameters and invalid JSON. HTTP 402 covers the free PDF limit. HTTP 429 is documented in the OpenAPI spec for rate limiting.

## Web pages and Markdown twins

- Calculator: `https://tarifa.listingrail.com/calculadora/<estado>/<oficio>` (500 pages)
- State hub: `https://tarifa.listingrail.com/estados/<estado>` (50 pages)
- Trade hub: `https://tarifa.listingrail.com/oficios/<oficio>` (10 pages)
- MCP guide: `https://tarifa.listingrail.com/mcp` and `https://tarifa.listingrail.com/mcp/<oficio>` (10 pages)
- PDF studio: https://tarifa.listingrail.com/cotizador-pdf
- 1099 hourly rate calculator: https://tarifa.listingrail.com/tarifa-por-hora
- Method and sources: https://tarifa.listingrail.com/metodologia
- Pro plan: https://tarifa.listingrail.com/pro
- Terms: https://tarifa.listingrail.com/terminos | Privacy: https://tarifa.listingrail.com/privacidad
- Append `.md` to any page URL for its Markdown twin. Index: https://tarifa.listingrail.com/llms.txt
