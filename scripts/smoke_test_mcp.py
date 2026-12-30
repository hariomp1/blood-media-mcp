#!/usr/bin/env python3
"""Zero-dependency stdio JSON-RPC smoke tester for blood-media-mcp.

Verifies:
1. MCP `initialize` handshake succeeds.
2. `tools/list` returns the 5 expected MVP tools.
3. Optional: if `--media <file>` is supplied, executes `tools/call` for `probe_media`.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

EXPECTED_TOOLS = {
    "probe_media",
    "detect_silence",
    "trim_clip",
    "normalize_audio",
    "export_vertical",
}


def send_msg(proc: subprocess.Popen, payload: Dict[str, Any]) -> None:
    assert proc.stdin is not None
    raw = json.dumps(payload, separators=(",", ":")) + "\n"
    proc.stdin.write(raw)
    proc.stdin.flush()


def recv_msg(proc: subprocess.Popen, expected_id: int) -> Dict[str, Any]:
    assert proc.stdout is not None
    while True:
        line = proc.stdout.readline()
        if not line:
            stderr_tail = ""
            if proc.stderr is not None:
                stderr_tail = proc.stderr.read()
            raise RuntimeError(f"Server closed stdout early. stderr:\n{stderr_tail}")
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        if msg.get("id") == expected_id:
            return msg


def run_smoke_test(binary: str, media_path: Optional[str]) -> int:
    proc = subprocess.Popen(
        [binary],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    try:
        # 1. Initialize
        send_msg(
            proc,
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "blood-media-mcp-smoke", "version": "0.1.0"},
                },
            },
        )
        init_resp = recv_msg(proc, 1)
        if "error" in init_resp:
            raise RuntimeError(f"initialize failed: {init_resp['error']}")
        print("[PASS] initialize:", init_resp.get("result", {}).get("serverInfo", {}))

        # 2. Initialized notification
        send_msg(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})

        # 3. tools/list
        send_msg(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        list_resp = recv_msg(proc, 2)
        if "error" in list_resp:
            raise RuntimeError(f"tools/list failed: {list_resp['error']}")
        tools: List[Dict[str, Any]] = list_resp.get("result", {}).get("tools", [])
        tool_names = {t.get("name") for t in tools}
        missing = sorted(EXPECTED_TOOLS - tool_names)
        if missing:
            raise RuntimeError(f"Missing expected tools: {missing} (got {sorted(tool_names)})")
        print(f"[PASS] tools/list: found {len(tool_names)} tools -> {sorted(tool_names)}")

        # 4. Optional probe_media call
        if media_path:
            target = str(Path(media_path).resolve())
            send_msg(
                proc,
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "probe_media",
                        "arguments": {"input_path": target},
                    },
                },
            )
            call_resp = recv_msg(proc, 3)
            if "error" in call_resp:
                raise RuntimeError(f"probe_media failed: {call_resp['error']}")
            print("[PASS] probe_media returned result successfully.")

        return 0
    finally:
        try:
            if proc.stdin:
                proc.stdin.close()
            proc.wait(timeout=3)
        except Exception:
            proc.kill()


def main() -> None:
    parser = argparse.ArgumentParser(description="Smoke test a compiled blood-media-mcp stdio binary.")
    parser.add_argument("--bin", required=True, help="Path to compiled blood-media-mcp binary")
    parser.add_argument("--media", default=None, help="Optional sample media file path to probe")
    args = parser.parse_args()
    sys.exit(run_smoke_test(args.bin, args.media))


if __name__ == "__main__":
    main()
