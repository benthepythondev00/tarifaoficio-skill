# TarifaOficio USA pricing, plans and limits

Checked live on 2026-12-23 from `https://tarifa.listingrail.com/api/v1/trades` (`pricing_plans`), `https://tarifa.listingrail.com/api/pdf`, `https://tarifa.listingrail.com/pro.md` and `https://tarifa.listingrail.com/openapi.json`.

## Plans

| Item | Price | Notes |
| --- | --- | --- |
| REST API and MCP tools | `$0` | Unlimited read-only lookups and quote drafts, no account or API key |
| Free PDF | `$0` | 1 watermarked PDF quote, contract or invoice per browser cookie, no signup |
| TarifaOficio Pro monthly | `$19/mo` | Unlimited unwatermarked PDFs, custom branding, ESIGN contracts, saved client directory, 0% per-invoice fee |
| TarifaOficio Pro annual | `$149/yr` (`$12.42/mo` equivalent) | Same Pro features billed yearly |

`pricing_plans` in `/api/v1/trades` returned:

```json
{
  "mcp_tools": "$0 (unlimited read-only lookups, no account required)",
  "pdf_free": "$0 (1 watermarked bilingual PDF quote/contract/invoice without signup)",
  "pro_monthly_usd": 19,
  "pro_annual_usd": 149,
  "pro_annual_equiv_monthly_usd": 12.42,
  "invoice_fee": "0% on Zelle, Venmo, Cash App",
  "pro_url": "https://tarifa.listingrail.com/pro"
}
```

Re-read `/api/v1/trades` before quoting prices because the response is live.

## Access limits

- No API key, account, signup or request quota is stated for the REST API or MCP tools. HTTP 429 is documented in the OpenAPI spec for rate limiting.
- `/api/v1/compare` accepts up to 10 states; extra states are silently dropped.
- `/api/v1/price` defaults are per trade (cleaning 3 bedrooms, landscaping 5 x 1,000 sq ft, painting 12 x 100 sq ft, handyman 3 hours, pressure washing 10 x 100 sq ft, snow removal 4 bays, Airbnb 2 bedrooms, office 2 x 1,000 sq ft, junk 2 quarter loads, pool 4 monthly visits).
- `profit_margin_pct` is documented for MCP as 5 to 45 with default 20. REST does not reject values outside that range, so callers should stay in 5 to 45.
- `POST /api/pdf` free limit is 1 per HttpOnly cookie `to_free_pdf_v1`; further free requests return HTTP 402 `FREE_LIMIT_REACHED`. A Pro session cookie removes the watermark and the free counter.
- PDF request bounds from the OpenAPI schema: 1 to 25 line items, `salesTaxPct` 0 to 20, `depositPct` 0 to 100, `amountPaidUsd` 0 to 250000, `warrantyDays` 0 to 365, `cancellationHours` 0 to 168.

## Data sources, coverage and attribution

- Coverage: 50 US states and 10 home-service trades, 500 calculator pages. `/health` returned `{"ok":true,"states":50,"trades":10,"calculatorPages":500}` on 2026-12-23.
- Data updated: `2026-11-28`.
- Methodology: flat-rate ranges from BLS OEWS wage data, BEA Regional Price Parities and 2026 state minimum wage floors, plus trade-specific materials and overhead percentages (https://tarifa.listingrail.com/metodologia).
- Scope: US home services only. This is not an import or export tariff, customs or international trade product.
- Estimates are advisory and not legal, tax or accounting advice. Contractors must verify costs, permits, licenses and taxes before presenting a final quote.
- Not affiliated with or endorsed by BLS or BEA.
- OpenAPI license field: "Proprietary API; public wage and regional price inputs are attributed to BLS OEWS and BEA RPP".

## Links

- Product: https://tarifa.listingrail.com/
- Pro: https://tarifa.listingrail.com/pro
- OpenAPI: https://tarifa.listingrail.com/openapi.json
- MCP: https://tarifa.listingrail.com/mcp
- Terms: https://tarifa.listingrail.com/terminos
- Privacy: https://tarifa.listingrail.com/privacidad
- Skills.sh listing: https://www.skills.sh/benthepythondev00/tarifaoficio-skill/tarifaoficio
