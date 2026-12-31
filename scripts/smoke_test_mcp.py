#!/usr/bin/env python3
"""Zero-dependency stdio JSON-RPC smoke tester for blood-media-mcp.

Verifies:
1. MCP `initialize` handshake succeeds.
2. `tools/list` returns the 5 expected MVP tools.
3. Optional `--media <file>`: executes `probe_media`.
4. Optional `--all-tools`: synthesizes a 4s test clip via FFmpeg (if `--media`
   is omitted) and verifies all 5 tools end-to-end plus invalid-input handling.
"""

import argparse
import json
import subprocess
import sys
import tempfile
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


def extract_text(resp: Dict[str, Any]) -> str:
    content = resp.get("result", {}).get("content", [])
    parts = [c.get("text", "") for c in content if isinstance(c, dict)]
    return "\n".join(parts)


def call_tool(
    proc: subprocess.Popen,
    req_id: int,
    name: str,
    arguments: Dict[str, Any],
    expect_error: bool = False,
) -> str:
    send_msg(
        proc,
        {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        },
    )
    resp = recv_msg(proc, req_id)
    is_err = ("error" in resp) or bool(resp.get("result", {}).get("isError"))
    text = extract_text(resp)

    if expect_error:
        if not is_err:
            raise RuntimeError(f"Expected {name} to reject invalid input, got: {resp}")
        return text or json.dumps(resp.get("error", {}))

    if is_err:
        detail = resp.get("error") or text or resp
        raise RuntimeError(f"{name} failed: {detail}")
    return text


def generate_synthetic_clip(output_path: Path) -> None:
    """Create a 4s 1280x720 MP4 with 1s tone, 2s silence, 1s tone."""
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        "color=c=blue:s=1280x720:d=4:r=24",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=440:sample_rate=48000:duration=1",
        "-f",
        "lavfi",
        "-t",
        "2",
        "-i",
        "anullsrc=r=48000:cl=stereo",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=440:sample_rate=48000:duration=1",
        "-filter_complex",
        (
            "[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[a1];"
            "[2:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[a2];"
            "[3:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[a3];"
            "[a1][a2][a3]concat=n=3:v=0:a=1[aout]"
        ),
        "-map",
        "0:v",
        "-map",
        "[aout]",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-pix_fmt",
        "yuv420p",
        "-g",
        "24",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        str(output_path),
    ]
    subprocess.run(cmd, check=True)


def run_smoke_test(binary: str, media_path: Optional[str], all_tools: bool) -> int:
    proc = subprocess.Popen(
        [binary],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    next_id = 1
    try:
        # 1. Initialize
        send_msg(
            proc,
            {
                "jsonrpc": "2.0",
                "id": next_id,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "blood-media-mcp-smoke", "version": "0.1.1"},
                },
            },
        )
        init_resp = recv_msg(proc, next_id)
        next_id += 1
        if "error" in init_resp:
            raise RuntimeError(f"initialize failed: {init_resp['error']}")
        print("[PASS] initialize:", init_resp.get("result", {}).get("serverInfo", {}))

        # 2. Initialized notification
        send_msg(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})

        # 3. tools/list
        send_msg(proc, {"jsonrpc": "2.0", "id": next_id, "method": "tools/list", "params": {}})
        list_resp = recv_msg(proc, next_id)
        next_id += 1
        if "error" in list_resp:
            raise RuntimeError(f"tools/list failed: {list_resp['error']}")
        tools: List[Dict[str, Any]] = list_resp.get("result", {}).get("tools", [])
        tool_names = {t.get("name") for t in tools}
        missing = sorted(EXPECTED_TOOLS - tool_names)
        if missing:
            raise RuntimeError(f"Missing expected tools: {missing} (got {sorted(tool_names)})")
        print(f"[PASS] tools/list: found {len(tool_names)} tools -> {sorted(tool_names)}")

        # 4. Single-tool probe mode (--media without --all-tools)
        if media_path and not all_tools:
            target = str(Path(media_path).resolve())
            call_tool(proc, next_id, "probe_media", {"input_path": target})
            print("[PASS] probe_media returned result successfully.")
            return 0

        # 5. Full end-to-end 5-tool suite (--all-tools)
        if all_tools:
            with tempfile.TemporaryDirectory(prefix="blood_media_mcp_smoke_") as tmp:
                tmp_dir = Path(tmp)
                if media_path:
                    source_clip = Path(media_path).resolve()
                else:
                    source_clip = tmp_dir / "synthetic_input.mp4"
                    generate_synthetic_clip(source_clip)
                    print(f"[INFO] generated synthetic test clip: {source_clip.name}")

                # 5a. probe_media
                probe_text = call_tool(
                    proc, next_id, "probe_media", {"input_path": str(source_clip)}
                )
                next_id += 1
                if not probe_text.strip():
                    raise RuntimeError("probe_media returned empty content")
                print("[PASS] probe_media")

                # 5b. detect_silence
                silence_text = call_tool(
                    proc,
                    next_id,
                    "detect_silence",
                    {
                        "input_path": str(source_clip),
                        "noise_db": -30,
                        "min_duration_sec": 0.5,
                    },
                )
                next_id += 1
                if not media_path and "start_sec" not in silence_text:
                    raise RuntimeError(
                        f"detect_silence did not report expected silence segment: {silence_text}"
                    )
                print("[PASS] detect_silence")

                # 5c. trim_clip
                trimmed_clip = tmp_dir / "trimmed.mp4"
                call_tool(
                    proc,
                    next_id,
                    "trim_clip",
                    {
                        "input_path": str(source_clip),
                        "output_path": str(trimmed_clip),
                        "start_sec": 0.0,
                        "end_sec": 2.0,
                    },
                )
                next_id += 1
                if not trimmed_clip.exists() or trimmed_clip.stat().st_size == 0:
                    raise RuntimeError("trim_clip did not produce a non-empty output file")
                print(f"[PASS] trim_clip ({trimmed_clip.stat().st_size} bytes)")

                # 5d. normalize_audio
                normalized_clip = tmp_dir / "normalized.mp4"
                call_tool(
                    proc,
                    next_id,
                    "normalize_audio",
                    {
                        "input_path": str(source_clip),
                        "output_path": str(normalized_clip),
                        "target_lufs": -16,
                        "true_peak_db": -1.5,
                        "lra": 11,
                    },
                )
                next_id += 1
                if not normalized_clip.exists() or normalized_clip.stat().st_size == 0:
                    raise RuntimeError("normalize_audio did not produce a non-empty output file")
                print(f"[PASS] normalize_audio ({normalized_clip.stat().st_size} bytes)")

                # 5e. export_vertical
                vertical_clip = tmp_dir / "vertical.mp4"
                call_tool(
                    proc,
                    next_id,
                    "export_vertical",
                    {
                        "input_path": str(source_clip),
                        "output_path": str(vertical_clip),
                        "width": 360,
                        "height": 640,
                        "crf": 28,
                    },
                )
                next_id += 1
                if not vertical_clip.exists() or vertical_clip.stat().st_size == 0:
                    raise RuntimeError("export_vertical did not produce a non-empty output file")
                v_probe = call_tool(
                    proc, next_id, "probe_media", {"input_path": str(vertical_clip)}
                )
                next_id += 1
                if "360" not in v_probe or "640" not in v_probe:
                    raise RuntimeError(
                        f"export_vertical output did not probe as 360x640: {v_probe[:300]}"
                    )
                print(f"[PASS] export_vertical (360x640 verified, {vertical_clip.stat().st_size} bytes)")

                # 5f. Validation error resilience check (start_sec > end_sec)
                bad_clip = tmp_dir / "should_not_exist.mp4"
                call_tool(
                    proc,
                    next_id,
                    "trim_clip",
                    {
                        "input_path": str(source_clip),
                        "output_path": str(bad_clip),
                        "start_sec": 3.0,
                        "end_sec": 1.0,
                    },
                    expect_error=True,
                )
                next_id += 1
                print("[PASS] validation error rejection (start_sec > end_sec)")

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
    parser.add_argument("--media", default=None, help="Optional sample media file path")
    parser.add_argument(
        "--all-tools",
        action="store_true",
        help="Run end-to-end checks for all 5 MCP tools using a synthetic FFmpeg clip (or --media)",
    )
    args = parser.parse_args()
    sys.exit(run_smoke_test(args.bin, args.media, args.all_tools))


if __name__ == "__main__":
    main()
