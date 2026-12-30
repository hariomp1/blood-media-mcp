# Architecture

`blood-media-mcp` separates MCP protocol transport, pure media validation/argument logic, and subprocess execution into thin layers.

## Capability Boundaries

Declared in `package.blood`:

- **`.Stdio`** — used solely by `src/main.blood`. The locked `mcp` package exposes `LineFramer` and `Session`. The server feeds bounded stdin chunks to the framer and writes each queued reply as one newline-terminated JSON message.
- **`.Fs`** — used for input existence checks and safe path checks.
- **`.Process`** — confined to `src/ffmpeg/runner.blood` for spawning `ffprobe` and `ffmpeg`.

Pure modules (`src/tools/spec.blood`, `src/ffmpeg/validator.blood`, `src/ffmpeg/args.blood`, `src/parsers/silencedetect.blood`) require **no host capabilities**, making them fast to property-test with `std.Tape`.

## Request Flow

1. MCP client sends JSON-RPC `tools/call` over `stdin`.
2. `pkg/mcp` decodes the request and dispatches to the registered handler in `src/main.blood`.
3. `src/ffmpeg/validator.blood` validates paths and numeric bounds.
4. `src/ffmpeg/args.blood` constructs a discrete argv array (zero shell interpolation).
5. `src/ffmpeg/runner.blood` checks file metadata, then executes `ffprobe` or `ffmpeg` via `std.sys.run_bytes` with an 8 MiB limit per stream. Exceeding the limit fails the call. A nonzero exit includes up to the last 2 KiB of stderr in the tool error.
6. Output is returned (raw FFprobe JSON or parsed `SilenceSegment` array / output path + size metadata) as an MCP tool result on `stdout`.

## Testing Strategy

1. **Unit & Property Tests (`blood test`):** Exercise validators, argv builders, and `silencedetect` parser edge cases without touching disk or spawning FFmpeg.
2. **Stdio End-to-End Smoke Test (`scripts/smoke_test_mcp.py`):** Spawns the compiled binary, completes MCP `initialize` + `tools/list`, and optionally calls `probe_media` on a sample fixture.
3. **CI (`ci.yml`):** Runs `blood check`, `blood test`, `blood lint`, and `blood build --release` on Ubuntu 24.04 with FFmpeg installed.
