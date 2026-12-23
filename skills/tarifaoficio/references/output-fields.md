# TarifaOficio USA output fields

Verified against live responses captured on 2026-12-23 in `examples/`.

## Price response (`GET /api/v1/price` and MCP `calculate_trade_price`)

| Field | Meaning |
| --- | --- |
| `state.slug`, `state.abbr`, `state.name_es`, `state.name_en`, `state.sales_tax_pct` | Resolved state and state sales tax percent |
| `trade.slug`, `trade.name_es`, `trade.name_en`, `trade.unit_en` | Resolved trade and billing unit |
| `input.quantity` | Job size used in the trade unit |
| `input.serviceLevel` | Service level value used |
| `input.frequency` | Recurrence value used |
| `input.metroIndex` | Index in the state metro list, or `-1` when no valid metro matched |
| `input.addonIds` | Add-on IDs passed by the caller |
| `input.profitMarginPct` | Target profit margin percent used |
| `pricing.recommended_low_usd` | Low end of the recommended flat-rate range in USD |
| `pricing.recommended_mid_usd` | Mid recommended flat-rate price in USD |
| `pricing.recommended_high_usd` | High end of the recommended flat-rate range in USD |
| `pricing.effective_hourly_usd` | Effective hourly rate at the mid price |
| `pricing.estimated_hours` | Estimated on-site hours |
| `pricing.labor_cost_usd` | Labor cost component in USD |
| `pricing.materials_cost_usd` | Materials and supplies component in USD |
| `pricing.overhead_cost_usd` | Overhead and tax cushion component in USD |
| `pricing.addons_cost_usd` | Sum of valid add-on flat fees in USD |
| `pricing.net_profit_estimate_usd` | Estimated net profit in USD at the mid price |
| `pricing.applied_multiplier` | Combined state and metro labor multiplier |
| `pricing.location_label` | Metro and state label, or `State (promedio estatal)` when no metro matched |
| `metro_benchmarks` | Array of `{metroName, multiplier, lowUsd, midUsd, highUsd, hourlyUsd}` |
| `tier_benchmarks` | Array of `{nameEs, detailEs, estimatedHours, lowUsd, midUsd, highUsd}` for standard job sizes |
| `tax_note_es` | Spanish note about sales tax for the state |
| `licensing_note_es` | Spanish note about state contractor licensing |
| `links.calculator_url` | Public calculator page for the state and trade |
| `links.pdf_quote_builder_url` | PDF quote builder page prefilled for the state and trade |
| `links.pro_upgrade_url` | TarifaOficio Pro page |

## Compare response (`GET /api/v1/compare` and MCP `compare_state_rates`)

| Field | Meaning |
| --- | --- |
| `trade.slug`, `trade.name_es`, `trade.name_en`, `trade.quantity`, `trade.unit_en` | Trade and job size used |
| `states[].state_slug`, `abbr`, `name_es`, `name_en` | State identity |
| `states[].labor_multiplier` | State labor multiplier |
| `states[].recommended_low_usd`, `recommended_mid_usd`, `recommended_high_usd` | Flat-rate range in USD |
| `states[].effective_hourly_usd` | Effective hourly rate |
| `states[].calculator_url` | Public calculator page for that state and trade |
| `mcp_guide_url`, `pdf_quote_builder_url` | Related guide and PDF builder URLs |

## Quote response (`POST /api/v1/quote` and MCP `generate_bilingual_quote_draft`)

| Field | Meaning |
| --- | --- |
| `state.slug`, `abbr`, `name_en` | Resolved state |
| `trade.slug`, `name_es`, `name_en` | Resolved trade |
| `language` | `en`, `es` or `bilingual` |
| `recommended_mid_usd` | Mid recommended price in USD |
| `recommended_range_usd` | Two-element array `[low, high]` in USD |
| `quote_text` | Ready-to-send quote text in the requested language or both languages |
| `payment_methods_supported` | Array such as Zelle, Venmo, Cash App, Check, Cash |
| `next_step.message_es` | Spanish next-step note with the PDF builder and Pro pricing |
| `next_step.pdf_quote_builder_url` | PDF quote builder URL prefilled for the state and trade |
| `next_step.pro_upgrade_url` | Pro plan URL |

## PDF quota response (`GET /api/pdf`)

| Field | Meaning |
| --- | --- |
| `ok` | `true` when quota was read |
| `isPro` | Whether the caller cookie has an active Pro session |
| `planId` | `free`, `pro_monthly` or `pro_annual` |
| `watermarked` | `true` when generated PDFs carry the free watermark |
| `freeUsed`, `freeRemaining`, `freeLimit` | Free PDF counter for the caller cookie (`freeLimit` is 1) |

## Trade catalog (`GET /api/v1/trades`)

Each trade includes `slug`, `name_es`, `name_en`, `unit_es`, `unit_en`, `base_hourly_usd`, `min_visit_usd`, `default_quantity`, `service_levels[]` (`value`, `label_es`, `label_en`), `frequencies[]` (same shape), `addons[]` (`id`, `label_es`, `label_en`, `flat_usd`) and `mcp_guide_url`.

The top-level response also has `source`, `data_updated` (`2026-11-28`), `methodology` and `pricing_plans`.

## State catalog (`GET /api/v1/states`)

Each state includes `slug`, `abbr`, `name_es`, `name_en`, `labor_multiplier`, `min_wage_2026_usd`, `sales_tax_pct` and `metros[]`. The top-level response has `source`, `data_updated` (`2026-11-28`) and `states[]`.

## MCP tool payloads

The MCP tools return the same JSON objects as the matching REST endpoints inside `result.structuredContent` and as a JSON string in `result.content[0].text`. `list_trades_and_states` returns `trades` and, when `include_states` is true, `states`. `tools/list` returned 4 tools on 2026-12-23 (`examples/mcp-tools-list.json`).
