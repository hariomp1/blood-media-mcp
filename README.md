# blood-media-mcp

[![CI](https://github.com/hariomp1/blood-media-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/hariomp1/blood-media-mcp/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/hariomp1/blood-media-mcp)](https://github.com/hariomp1/blood-media-mcp/releases/latest) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Glama](https://glama.ai/mcp/servers/hariomp1/blood-media-mcp/badges/score.svg)](https://glama.ai/mcp/servers/hariomp1/blood-media-mcp) [![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/hariomp1/blood-media-mcp)

A lightweight, single-binary **Model Context Protocol (MCP)** server for local **FFmpeg** and **FFprobe** workflows, written in [Blood](https://github.com/anomalyco/blood) on top of the official `pkg/mcp` package.

> **Status:** `v0.1.1` released ([Linux x86_64 binary & SHA256SUMS](https://github.com/hariomp1/blood-media-mcp/releases/tag/v0.1.1)). GitHub Actions CI is green across `blood check`, zero-finding `blood lint`, 17 unit/property tests, release build, and end-to-end stdio smoke tests for all 5 tools.
> Blood (`anomalyco/blood`) is early pre-alpha (`v0.0.28` as of December 2026) with no backward-compatibility guarantees before `1.0`. Windows `x86_64` support in Blood `0.x` is also marked experimental—WSL2, Linux, or macOS Apple Silicon is recommended for running and testing stdio MCP servers until Windows process handling matures.
>
> The server uses the locked MCP core for JSON-RPC framing and sessions, and Blood's bounded process API for FFmpeg and FFprobe.

![blood-media-mcp demo](docs/demo.gif)

## Quick Install (Linux x86_64 / WSL2)

```bash
curl -LO https://github.com/hariomp1/blood-media-mcp/releases/download/v0.1.1/blood-media-mcp-v0.1.1-linux-x86_64.tar.gz
curl -LO https://github.com/hariomp1/blood-media-mcp/releases/download/v0.1.1/SHA256SUMS.txt
sha256sum -c SHA256SUMS.txt
tar -xzf blood-media-mcp-v0.1.1-linux-x86_64.tar.gz
chmod +x blood-media-mcp
```

## Why Blood + FFmpeg?

Most local media MCP servers require Python (`uv`/`pip`) or Node.js (`npm`/`npx`) environments. Building directly on Blood's native compiler and built-in `pkg/mcp` package aims to deliver:

- **Single native binary** — point Claude Code, Codex, Cursor, or OpenCode straight to one executable.
- **Explicit capability boundaries** — `package.blood` restricts runtime access to `[.Fs, .Process, .Stdio]` (no `.Net`, no `.Db`).
- **No shell interpolation** — every `ffmpeg` / `ffprobe` call is built as an argument array, never passed through `sh -c` or `cmd.exe /c`.
- **Fast local iteration** — leverages Blood's effect system (`needs` / `provide`) and built-in property testing (`std.Tape`) to validate argument builders and parsers without invoking real media files.

## Tools

| Tool | Underlying Binary | Purpose |
| :--- | :--- | :--- |
| `probe_media` | `ffprobe` | Return format, duration, streams, codecs, resolution, FPS, and bitrate as structured JSON. |
| `detect_silence` | `ffmpeg` (`silencedetect`) | Scan audio tracks and return structured `[start, end, duration]` silence segments. |
| `trim_clip` | `ffmpeg` (`-c copy`) | Fast lossless clip trimming between validated `start_sec` and `end_sec` timestamps. |
| `normalize_audio` | `ffmpeg` (`loudnorm`) | Apply EBU R128 loudness normalization (`I=-16`, `TP=-1.5`, `LRA=11` defaults). |
| `export_vertical` | `ffmpeg` (`scale` + `crop`) | Export a `1080x1920` (9:16) H.264/AAC clip for Reels, Shorts, or TikTok workflows. |

See [docs/tool-reference.md](./docs/tool-reference.md) for input schemas, bounds, and example agent prompts.

## Prerequisites

- **Blood compiler** (`v0.0.28+` recommended):
  ```sh
  curl -fsSL https://blood-lang.org/install.sh | sh
  export PATH="$HOME/.blood/bin:$PATH"
  ```
- **FFmpeg & FFprobe** installed and available on `PATH`:
  - Ubuntu / Debian / WSL2: `sudo apt-get install -y ffmpeg`
  - macOS: `brew install ffmpeg`
  - Windows: `winget install Gyan.FFmpeg`
- **Python 3.9+** (optional, for running the zero-dependency stdio smoke test in `scripts/smoke_test_mcp.py`)

## Quick Start (Test & Build)

1. **Fetch `pkg/mcp` and inspect exact API signatures for your Blood version:**
   ```sh
   chmod +x scripts/setup-and-verify.sh
   ./scripts/setup-and-verify.sh
   ```
   This script verifies `blood`, `ffmpeg`, and `ffprobe`, checks `blood pkg add mcp`, and dumps `blood map 'mcp.*' --docs` and `blood map 'std.sys.Process.*' --docs` to `.local-api-refs.txt`.

2. **Check, test, lint, and build:**
   ```sh
   blood check
   blood test
   blood lint
   blood build --release
   ```

3. **Smoke-test the compiled binary over stdio:**
   ```sh
   python3 scripts/smoke_test_mcp.py --bin ./blood_media_mcp --all-tools
   ```
   *(Runs all 5 tools against a synthetic FFmpeg clip; pass `--media sample.mp4` to test against your own file.)*

## Connecting to MCP Clients

Once built to a native binary (update the executable path below):

### Claude Code
```sh
claude mcp add blood-media-mcp -- /absolute/path/to/blood-media-mcp
```

### Generic MCP JSON Config (`mcp.json` / Codex / OpenCode / Cursor)
```json
{
  "mcpServers": {
    "blood-media-mcp": {
      "command": "/absolute/path/to/blood-media-mcp",
      "args": []
    }
  }
}
```

## Security Posture

Because this MCP server spawns external binaries (`PROCESS_EXEC`), it enforces strict safety invariants documented in [SECURITY.md](./SECURITY.md):

- **Direct argv execution only** — no shell command strings.
- **No option injection** — input/output paths starting with `-` and paths containing null bytes are rejected.
- **Bounded numeric inputs** — silence thresholds, minimum durations, CRF values, and trim timestamps are validated before building arguments.
- **No overwrite-in-place** — mutating tools reject output paths matching the input path.
- **Minimal Blood capabilities** — only `.Fs`, `.Process`, and `.Stdio` are declared in `package.blood`.

## Project Structure

```text
blood-media-mcp/
├── package.blood                 # Package manifest & Blood capability list
├── Makefile                      # Convenience targets (setup, api-map, check, test, build)
├── src/
│   ├── main.blood                # Stdio MCP session, tool catalog and dispatch
│   ├── tools/
│   │   └── spec.blood            # Tool definitions, JSON schemas & error types
│   ├── ffmpeg/
│   │   ├── validator.blood       # Path and numeric validation rules
│   │   ├── args.blood            # Pure zero-shell argv builders for FFmpeg/FFprobe
│   │   └── runner.blood          # File metadata and bounded subprocess execution
│   └── parsers/
│       └── silencedetect.blood   # Pure parser for FFmpeg silencedetect stderr
├── tests/
│   └── args_tests.blood          # Unit and property tests using std.Tape
├── scripts/
│   ├── setup-and-verify.sh       # Linux/macOS/WSL dependency + blood map helper
│   ├── setup-and-verify.ps1      # Windows PowerShell helper
│   └── smoke_test_mcp.py         # Zero-dependency JSON-RPC stdio smoke tester
├── docs/
│   ├── architecture.md           # Capabilities, data flow & test seam design
│   ├── tool-reference.md         # Full MCP tool contracts & example prompts
└── .github/
    ├── ISSUE_TEMPLATE/
    ├── PULL_REQUEST_TEMPLATE.md
    └── workflows/
        ├── ci.yml                # Check, test, lint, and release build on Linux
        └── release.yml           # Tag-triggered release artifact + SHA-256 workflow
```

## Roadmap

- **v0.1.0 / v0.1.1 (shipped)** — Core 5 tools (`probe_media`, `detect_silence`, `trim_clip`, `normalize_audio`, `export_vertical`), property tests, zero-finding lint, 5-tool end-to-end CI smoke suite, and automated Linux `x86_64` release binaries + `SHA256SUMS.txt`.
- **v0.2.0** — `cut_silence` (one-shot auto jump-cut from detected segments), `extract_audio` (16 kHz mono WAV for Whisper), configurable timeout handling, hardware encoder detection (`vaapi` / `videotoolbox` / `nvenc`).
- **v0.3.0** — Optional MCP Tasks progress reporting (`pkg/mcp/tasks`) for long renders and structured JSON output schemas.

## Contributing & License

Contributions, bug reports, and Blood compiler upgrade notes are welcome—see [CONTRIBUTING.md](./CONTRIBUTING.md).
Released under the [MIT License](./LICENSE).
