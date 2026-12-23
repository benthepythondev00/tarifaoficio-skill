"""Offline tests for the TarifaOficio USA Agent Skill package."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "tarifaoficio"
SKILL_MD = SKILL_DIR / "SKILL.md"
SCRIPT = SKILL_DIR / "scripts" / "tarifaoficio.py"
EXAMPLES = SKILL_DIR / "examples"
REFERENCES = SKILL_DIR / "references"

sys.path.insert(0, str(SKILL_DIR / "scripts"))
spec = importlib.util.spec_from_file_location("tarifaoficio_cli", SCRIPT)
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


def _frontmatter(text: str) -> tuple[dict[str, str], dict[str, str], str]:
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not match:
        raise AssertionError("SKILL.md must start with YAML frontmatter")
    scalar: dict[str, str] = {}
    metadata: dict[str, str] = {}
    in_metadata = False
    for line in match.group(1).splitlines():
        if not line.strip():
            continue
        if line.startswith("  ") and in_metadata:
            key, _, value = line.strip().partition(":")
            metadata[key.strip()] = value.strip().strip('"')
            continue
        in_metadata = False
        key, _, value = line.partition(":")
        if key.strip() == "metadata":
            in_metadata = True
            continue
        scalar[key.strip()] = value.strip().strip('"')
    return scalar, metadata, match.group(2)


class FakeApiHandler(BaseHTTPRequestHandler):
    requests: list[tuple[str, str, dict[str, list[str]], dict[str, str], dict | None]] = []

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def _send(self, status: int, body: str) -> None:
        raw = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        headers = {key.lower(): value for key, value in self.headers.items()}
        type(self).requests.append(("GET", parsed.path, query, headers, None))
        if parsed.path == "/api/v1/trades":
            self._send(
                200,
                json.dumps(
                    {
                        "data_updated": "2026-11-28",
                        "trades": [{"slug": "limpieza-residencial", "name_en": "Residential House Cleaning"}],
                        "pricing_plans": {"pro_monthly_usd": 19},
                    }
                ),
            )
            return
        if parsed.path == "/api/v1/states":
            self._send(200, json.dumps({"data_updated": "2026-11-28", "states": [{"slug": "texas", "abbr": "TX"}]}))
            return
        if parsed.path == "/api/v1/price":
            if query.get("state", [""])[0] == "XX":
                self._send(
                    400,
                    json.dumps(
                        {
                            "ok": False,
                            "errorCode": "INVALID_PARAMETER",
                            "message": 'Unknown US state "XX". Pass a 2-letter code (e.g. "TX", "CA", "FL") or call list_trades_and_states.',
                        }
                    ),
                )
                return
            self._send(
                200,
                json.dumps(
                    {
                        "state": {"slug": "texas", "abbr": "TX"},
                        "trade": {"slug": query.get("trade", [""])[0]},
                        "pricing": {"recommended_mid_usd": 285},
                    }
                ),
            )
            return
        if parsed.path == "/api/v1/compare":
            self._send(
                200,
                json.dumps(
                    {
                        "trade": {"slug": query.get("trade", [""])[0]},
                        "states": [{"abbr": "TX", "recommended_mid_usd": 390}],
                    }
                ),
            )
            return
        self._send(404, json.dumps({"ok": False, "errorCode": "NOT_FOUND", "message": "not found"}))

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8") if length else ""
        body = json.loads(raw) if raw else None
        headers = {key.lower(): value for key, value in self.headers.items()}
        type(self).requests.append(("POST", parsed.path, {}, headers, body))
        if parsed.path == "/api/v1/quote":
            self._send(
                200,
                json.dumps(
                    {
                        "language": (body or {}).get("language", "bilingual"),
                        "recommended_mid_usd": 265,
                        "quote_text": f"Quote for {(body or {}).get('client_name') or 'Client'}",
                    }
                ),
            )
            return
        self._send(400, json.dumps({"ok": False, "errorCode": "INVALID_REQUEST", "message": "bad request"}))


class FrontmatterTests(unittest.TestCase):
    def test_skill_md_frontmatter_and_body(self) -> None:
        text = SKILL_MD.read_text(encoding="utf-8")
        meta, extra, body = _frontmatter(text)
        self.assertEqual(meta["name"], "tarifaoficio")
        self.assertEqual(SKILL_DIR.name, meta["name"])
        self.assertRegex(meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(meta["name"]), 64)
        description = meta["description"]
        self.assertGreaterEqual(len(description), 20)
        self.assertLessEqual(len(description), 1024)
        for word in ("TarifaOficio", "50 states", "10 trades", "bilingual", "MCP"):
            self.assertIn(word, description)
        self.assertEqual(meta["license"], "MIT")
        self.assertLessEqual(len(meta["compatibility"]), 500)
        self.assertIn("https://tarifa.listingrail.com", meta["compatibility"])
        self.assertEqual(
            extra,
            {
                "author": "Listingrail",
                "homepage": "https://tarifa.listingrail.com",
                "version": "1.0.0",
            },
        )
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text(encoding="utf-8"))
        self.assertLess(len(text.splitlines()), 220)
        for expected in (
            "references/endpoints.md",
            "references/output-fields.md",
            "references/pricing-and-limits.md",
            "scripts/tarifaoficio.py",
            "examples/",
            "mcp.json",
            "https://www.skills.sh/benthepythondev00/tarifaoficio-skill/tarifaoficio",
        ):
            self.assertIn(expected, body)
        for tool in (
            "list_trades_and_states",
            "calculate_trade_price",
            "generate_bilingual_quote_draft",
            "compare_state_rates",
        ):
            self.assertIn(tool, body)


class PackageTests(unittest.TestCase):
    def test_package_files_and_install_shape(self) -> None:
        for relative in (
            "README.md",
            "LICENSE",
            "llms.txt",
            ".gitignore",
            "skills/tarifaoficio/SKILL.md",
            "skills/tarifaoficio/mcp.json",
            "skills/tarifaoficio/scripts/tarifaoficio.py",
            "skills/tarifaoficio/references/endpoints.md",
            "skills/tarifaoficio/references/output-fields.md",
            "skills/tarifaoficio/references/pricing-and-limits.md",
            "skills/tarifaoficio/examples/trades.json",
            "skills/tarifaoficio/examples/states.json",
            "skills/tarifaoficio/examples/price-tx-cleaning-austin.json",
            "skills/tarifaoficio/examples/compare-handyman.json",
            "skills/tarifaoficio/examples/quote-tx-cleaning-bilingual.json",
            "skills/tarifaoficio/examples/mcp-tools-list.json",
            "skills/tarifaoficio/examples/pdf-quota.json",
            "tests/test_skill.py",
        ):
            self.assertTrue((ROOT / relative).is_file(), relative)

        config = json.loads((SKILL_DIR / "mcp.json").read_text(encoding="utf-8"))
        self.assertEqual(
            config["mcpServers"]["tarifaoficio"],
            {"type": "http", "url": "https://tarifa.listingrail.com/mcp"},
        )

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "npx skills add benthepythondev00/tarifaoficio-skill --skill tarifaoficio -y",
            readme,
        )
        self.assertIn(
            "https://www.skills.sh/benthepythondev00/tarifaoficio-skill/tarifaoficio",
            readme,
        )
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("https://www.skills.sh/benthepythondev00/tarifaoficio-skill/tarifaoficio", llms)
        self.assertIn("https://github.com/benthepythondev00/tarifaoficio-skill", llms)

        for path in (
            SKILL_MD,
            ROOT / "README.md",
            ROOT / "llms.txt",
            SKILL_DIR / "references" / "endpoints.md",
            SKILL_DIR / "references" / "output-fields.md",
            SKILL_DIR / "references" / "pricing-and-limits.md",
        ):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"em dash in {path}")
            self.assertNotIn("\u2013", text, f"en dash in {path}")

    def test_script_uses_standard_library_only(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")
        imports = set(re.findall(r"^(?:import|from)\s+([a-zA-Z0-9_]+)", source, re.M))
        self.assertLessEqual(
            imports,
            {"__future__", "argparse", "json", "os", "sys", "urllib"},
        )
        for command in ("trades", "states", "price", "compare", "quote"):
            self.assertIn(f'"{command}"', source)
        self.assertIn("TARIFAOFICIO_BASE_URL", source)
        self.assertIn("urllib.request", source)


class ExampleTests(unittest.TestCase):
    def test_examples_match_live_contracts(self) -> None:
        price = json.loads((EXAMPLES / "price-tx-cleaning-austin.json").read_text(encoding="utf-8"))
        self.assertEqual(price["state"]["abbr"], "TX")
        self.assertEqual(price["trade"]["slug"], "limpieza-residencial")
        self.assertEqual(price["pricing"]["recommended_low_usd"], 250)
        self.assertEqual(price["pricing"]["recommended_mid_usd"], 285)
        self.assertEqual(price["pricing"]["recommended_high_usd"], 330)
        self.assertEqual(price["pricing"]["effective_hourly_usd"], 81)
        self.assertEqual(price["pricing"]["location_label"], "Austin, TX")
        self.assertEqual(price["metro_benchmarks"][0]["metroName"], "Austin")

        compare = json.loads((EXAMPLES / "compare-handyman.json").read_text(encoding="utf-8"))
        self.assertEqual(
            [(row["abbr"], row["recommended_mid_usd"]) for row in compare["states"]],
            [("TX", 390), ("CA", 535), ("FL", 405)],
        )
        self.assertEqual(compare["trade"]["slug"], "handyman")

        quote = json.loads((EXAMPLES / "quote-tx-cleaning-bilingual.json").read_text(encoding="utf-8"))
        self.assertEqual(quote["language"], "bilingual")
        self.assertEqual(quote["recommended_mid_usd"], 265)
        self.assertEqual(quote["recommended_range_usd"], [235, 305])
        self.assertIn("Homeowner", quote["quote_text"])
        self.assertIn("Your Service Business", quote["quote_text"])
        self.assertIn("Zelle", " ".join(quote["payment_methods_supported"]))
        self.assertEqual(
            quote["next_step"]["pdf_quote_builder_url"],
            "https://tarifa.listingrail.com/cotizador-pdf?estado=texas&oficio=limpieza-residencial",
        )

        trades = json.loads((EXAMPLES / "trades.json").read_text(encoding="utf-8"))
        self.assertEqual(len(trades["trades"]), 10)
        self.assertEqual(trades["data_updated"], "2026-11-28")
        self.assertEqual(trades["pricing_plans"]["pro_monthly_usd"], 19)
        self.assertEqual(trades["pricing_plans"]["pro_annual_usd"], 149)
        self.assertEqual(trades["pricing_plans"]["pro_annual_equiv_monthly_usd"], 12.42)
        self.assertEqual(
            [row["slug"] for row in trades["trades"]],
            [
                "limpieza-residencial",
                "jardineria",
                "pintura",
                "handyman",
                "lavado-a-presion",
                "remocion-de-nieve",
                "limpieza-airbnb",
                "limpieza-oficinas",
                "retiro-de-basura",
                "mantenimiento-piscinas",
            ],
        )

        states = json.loads((EXAMPLES / "states.json").read_text(encoding="utf-8"))
        self.assertEqual(len(states["states"]), 50)
        self.assertEqual(states["states"][0]["abbr"], "AL")

        mcp = json.loads((EXAMPLES / "mcp-tools-list.json").read_text(encoding="utf-8"))
        self.assertEqual(
            {tool["name"] for tool in mcp["result"]["tools"]},
            {
                "list_trades_and_states",
                "calculate_trade_price",
                "generate_bilingual_quote_draft",
                "compare_state_rates",
            },
        )

        quota = json.loads((EXAMPLES / "pdf-quota.json").read_text(encoding="utf-8"))
        self.assertTrue(quota["ok"])
        self.assertEqual(quota["freeLimit"], 1)
        self.assertEqual(quota["freeRemaining"], 1)


class DocTests(unittest.TestCase):
    def test_skill_docs_inventory_and_traps(self) -> None:
        endpoints = (REFERENCES / "endpoints.md").read_text(encoding="utf-8")
        output_fields = (REFERENCES / "output-fields.md").read_text(encoding="utf-8")
        pricing = (REFERENCES / "pricing-and-limits.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for tool in (
            "list_trades_and_states",
            "calculate_trade_price",
            "generate_bilingual_quote_draft",
            "compare_state_rates",
        ):
            self.assertIn(tool, endpoints)
        for route in (
            "/health",
            "/api/v1/trades",
            "/api/v1/states",
            "/api/v1/price",
            "/api/v1/compare",
            "/api/v1/quote",
            "/api/pdf",
            "/mcp",
            "/openapi.json",
        ):
            self.assertIn(route, endpoints)
        self.assertIn("HTTP 400", endpoints)
        self.assertIn("HTTP 402", endpoints)
        self.assertIn("HTTP 429", endpoints)
        self.assertIn("-32602", endpoints)
        self.assertIn("to_free_pdf_v1", endpoints)
        self.assertIn("recommended_mid_usd", output_fields)
        self.assertIn("effective_hourly_usd", output_fields)
        self.assertIn("net_profit_estimate_usd", output_fields)
        self.assertIn("location_label", output_fields)
        self.assertIn("quote_text", output_fields)
        self.assertIn("pdf_quote_builder_url", output_fields)
        self.assertIn("freeLimit", output_fields)
        self.assertIn("$19/mo", pricing)
        self.assertIn("$149/yr", pricing)
        self.assertIn("$12.42/mo", pricing)
        self.assertIn("BLS OEWS", pricing)
        self.assertIn("not affiliated", pricing.lower())
        self.assertIn("2026-12-23", pricing)
        self.assertIn("`trade=cleaning` returns HTTP 400", readme)
        self.assertIn("`location_label`", readme)
        self.assertIn("profit_margin_pct", readme)
        self.assertIn("10 states", readme)


class CliTests(unittest.TestCase):
    server: ThreadingHTTPServer
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeApiHandler)
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self) -> None:
        FakeApiHandler.requests.clear()

    def _run(self, args: list[str], env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
        merged = os.environ.copy()
        merged["NO_PROXY"] = "127.0.0.1,localhost"
        merged["no_proxy"] = "127.0.0.1,localhost"
        merged.pop("TARIFAOFICIO_BASE_URL", None)
        merged["TARIFAOFICIO_BASE_URL"] = self.base_url
        if env:
            merged.update(env)
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
            env=merged,
            timeout=30,
        )

    def test_dry_run_prints_url_without_network(self) -> None:
        result = self._run(["price", "--state", "TX", "--trade", "limpieza-residencial", "--dry-run"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.strip().startswith(f"{self.base_url}/api/v1/price?"))
        self.assertIn("state=TX", result.stdout)
        self.assertIn("trade=limpieza-residencial", result.stdout)
        self.assertEqual(FakeApiHandler.requests, [])

        quote = self._run(
            [
                "quote",
                "--state",
                "TX",
                "--trade",
                "limpieza-residencial",
                "--language",
                "bilingual",
                "--client-name",
                "Ana Lopez",
                "--dry-run",
            ]
        )
        self.assertEqual(quote.returncode, 0, quote.stderr)
        self.assertIn("POST", quote.stdout)
        self.assertIn("Ana Lopez", quote.stdout)
        self.assertEqual(FakeApiHandler.requests, [])

    def test_live_shape_commands_against_mock(self) -> None:
        trades = self._run(["trades"])
        self.assertEqual(trades.returncode, 0, trades.stderr)
        self.assertEqual(len(json.loads(trades.stdout)["trades"]), 1)

        states = self._run(["states"])
        self.assertEqual(states.returncode, 0, states.stderr)
        self.assertEqual(json.loads(states.stdout)["states"][0]["abbr"], "TX")

        price = self._run(
            ["price", "--state", "TX", "--trade", "limpieza-residencial", "--metro", "Austin", "--quantity", "3"]
        )
        self.assertEqual(price.returncode, 0, price.stderr)
        self.assertEqual(json.loads(price.stdout)["pricing"]["recommended_mid_usd"], 285)
        method, path, query, headers, _ = FakeApiHandler.requests[-1]
        self.assertEqual((method, path), ("GET", "/api/v1/price"))
        self.assertEqual(query["state"], ["TX"])
        self.assertEqual(query["metro"], ["Austin"])
        self.assertEqual(query["quantity"], ["3"])
        self.assertEqual(headers["accept"], "application/json")

        compare = self._run(["compare", "--trade", "handyman", "--states", "TX,CA,FL"])
        self.assertEqual(compare.returncode, 0, compare.stderr)
        self.assertEqual(json.loads(compare.stdout)["states"][0]["abbr"], "TX")
        self.assertEqual(FakeApiHandler.requests[-1][2]["states"], ["TX,CA,FL"])

        quote = self._run(
            [
                "quote",
                "--state",
                "TX",
                "--trade",
                "limpieza-residencial",
                "--language",
                "es",
                "--quantity",
                "3",
                "--client-name",
                "Ana Lopez",
                "--business-name",
                "Limpieza Clara LLC",
            ]
        )
        self.assertEqual(quote.returncode, 0, quote.stderr)
        payload = json.loads(quote.stdout)
        self.assertEqual(payload["language"], "es")
        self.assertIn("Ana Lopez", payload["quote_text"])
        method, path, _, headers, body = FakeApiHandler.requests[-1]
        self.assertEqual((method, path), ("POST", "/api/v1/quote"))
        self.assertEqual(headers["content-type"], "application/json")
        self.assertEqual(body["state"], "TX")
        self.assertEqual(body["trade"], "limpieza-residencial")
        self.assertEqual(body["quantity"], 3)
        self.assertEqual(body["business_name"], "Limpieza Clara LLC")

    def test_http_errors_exit_nonzero_with_message(self) -> None:
        result = self._run(["price", "--state", "XX", "--trade", "limpieza-residencial"])
        self.assertEqual(result.returncode, 1)
        self.assertIn("HTTP 400", result.stderr)
        self.assertIn('Unknown US state "XX"', result.stderr)

        result = self._run(["trades"], env={"TARIFAOFICIO_BASE_URL": "http://127.0.0.1:9"})
        self.assertEqual(result.returncode, 1)
        self.assertIn("Network error", result.stderr)

    def test_url_building_helpers(self) -> None:
        self.assertEqual(
            cli.build_url("https://x.test", "/api/v1/price", {"state": "TX", "quantity": 3, "metro": None}),
            "https://x.test/api/v1/price?state=TX&quantity=3",
        )
        self.assertEqual(cli.split_list("TX, CA, FL"), ["TX", "CA", "FL"])
        self.assertIsNone(cli.split_list(None))


if __name__ == "__main__":
    unittest.main()
