#!/usr/bin/env python3
"""End-to-end contract tests for V0.5 Unified CLI (--json) and MCP stdio server."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def _run_cli(*args: str) -> dict[str, Any]:
    cmd = [PY, "-m", "diagram_agent.cli", *args, "--json"]
    res = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    assert res.returncode == 0, f"CLI failed ({cmd}): stderr={res.stderr}\nstdout={res.stdout}"
    data = json.loads(res.stdout)
    assert data["ok"] is True, f"CLI envelope not ok: {data}"
    return data


def test_cli_contracts(td: Path) -> None:
    print("[1/2] Testing Unified CLI (--json) contracts...")

    # themes
    r_themes = _run_cli("themes")
    assert r_themes["data"]["count"] == 4

    # theme from hex
    theme_out = td / "custom.theme.json"
    r_theme = _run_cli("theme", "--color", "#0084CF", "-o", str(theme_out))
    assert theme_out.exists()
    assert r_theme["data"]["contrast_checks"]["dark_on_white"] >= 4.5

    # lint
    sample_ir = ROOT / "examples" / "cmdb-functional-architecture.ir.json"
    r_lint = _run_cli("lint", str(sample_ir))
    assert r_lint["data"]["all_passed"] is True

    # render (both SVG + PPTX with safe-area)
    svg_out = td / "cmdb.svg"
    pptx_out = td / "cmdb.pptx"
    r_ren = _run_cli(
        "render",
        str(sample_ir),
        "--svg",
        str(svg_out),
        "--pptx",
        str(pptx_out),
        "--theme-file",
        str(theme_out),
        "--safe-area",
        "0.4,0.8,12.5,6.2",
    )
    assert svg_out.exists() and svg_out.stat().st_size > 1000
    assert pptx_out.exists() and pptx_out.stat().st_size > 5000
    assert r_ren["data"]["slide_count"] == 1

    # ingest the rendered pptx
    ev_out = td / "evidence.json"
    r_ing = _run_cli("ingest", str(pptx_out), "-o", str(ev_out))
    assert ev_out.exists()
    assert r_ing["data"]["slide_count"] == 1
    assert 1 in r_ing["data"]["diagram_slides"]

    print("  -> CLI contracts PASSED (themes, theme, lint, render SVG+PPTX, ingest).")


def test_mcp_stdio_contracts(td: Path) -> None:
    print("[2/2] Testing MCP JSON-RPC 2.0 stdio server contracts...")

    proc = subprocess.Popen(
        [PY, "-m", "diagram_agent.mcp_server"],
        cwd=str(ROOT),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert proc.stdin and proc.stdout

    def send(payload: dict[str, Any], expect_reply: bool = True) -> dict[str, Any] | None:
        proc.stdin.write(json.dumps(payload) + "\n")
        proc.stdin.flush()
        if not expect_reply:
            return None
        line = proc.stdout.readline()
        assert line, f"MCP server closed unexpectedly. stderr={proc.stderr.read() if proc.stderr else ''}"
        return json.loads(line)

    try:
        # 1. initialize + initialized + ping
        r_init = send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}})
        assert r_init and r_init["result"]["serverInfo"]["name"] == "diagram-agent"
        send({"jsonrpc": "2.0", "method": "notifications/initialized"}, expect_reply=False)
        r_ping = send({"jsonrpc": "2.0", "id": 2, "method": "ping"})
        assert r_ping and r_ping["result"] == {}

        # 2. tools/list
        r_tools = send({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
        tool_names = [t["name"] for t in r_tools["result"]["tools"]]
        assert set(tool_names) == {
            "diagram_ingest",
            "diagram_derive_theme",
            "diagram_lint",
            "diagram_render",
            "diagram_preview",
        }

        # 3. resources/list + resources/read
        r_res = send({"jsonrpc": "2.0", "id": 4, "method": "resources/list"})
        uris = [r["uri"] for r in r_res["result"]["resources"]]
        assert "diagram-agent://themes" in uris
        r_read = send({"jsonrpc": "2.0", "id": 5, "method": "resources/read", "params": {"uri": "diagram-agent://themes"}})
        themes_payload = json.loads(r_read["result"]["contents"][0]["text"])
        assert themes_payload["count"] == 4

        # 4. tools/call -> diagram_lint
        sample_ir = str(ROOT / "examples" / "cmdb-functional-architecture.ir.json")
        r_lint = send({
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {"name": "diagram_lint", "arguments": {"ir_path": sample_ir}},
        })
        assert r_lint["result"]["isError"] is False
        lint_env = json.loads(r_lint["result"]["content"][0]["text"])
        assert lint_env["ok"] is True and lint_env["data"]["passed"] is True

        # 5. tools/call -> diagram_render (SVG + PPTX)
        mcp_svg = td / "mcp_out.svg"
        mcp_pptx = td / "mcp_out.pptx"
        r_ren = send({
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {
                "name": "diagram_render",
                "arguments": {
                    "ir_paths": [sample_ir],
                    "svg_output": str(mcp_svg),
                    "pptx_output": str(mcp_pptx),
                    "brand_color": "#0F766E",
                },
            },
        })
        assert r_ren["result"]["isError"] is False
        assert mcp_svg.exists() and mcp_pptx.exists()

        # 6. tools/call -> diagram_ingest
        r_ing = send({
            "jsonrpc": "2.0",
            "id": 8,
            "method": "tools/call",
            "params": {"name": "diagram_ingest", "arguments": {"inputs": [str(mcp_pptx)]}},
        })
        assert r_ing["result"]["isError"] is False
        ing_env = json.loads(r_ing["result"]["content"][0]["text"])
        assert ing_env["data"]["slide_count"] == 1
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)

    print("  -> MCP stdio contracts PASSED (initialize, tools/list, resources, lint, render, ingest).")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        test_cli_contracts(td)
        test_mcp_stdio_contracts(td)
    print("\nAll V0.5 CLI & MCP contract tests PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
