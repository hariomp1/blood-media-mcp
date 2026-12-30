# Changelog

All notable changes to `blood-media-mcp` are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Initial repository scaffold targeting Blood `v0.0.28+` and official `pkg/mcp`.
- `package.blood` capability-scoped manifest (`[.Fs, .Process, .Stdio]`).
- Tool specifications and validation design for 5 MVP tools: `probe_media`, `detect_silence`, `trim_clip`, `normalize_audio`, and `export_vertical`.
- Pure zero-shell FFmpeg/FFprobe argv design (`src/ffmpeg/args.blood`) and path/parameter validation design (`src/ffmpeg/validator.blood`).
- Silence-detection stderr parser design (`src/parsers/silencedetect.blood`).
- Zero-dependency Python JSON-RPC stdio smoke test (`scripts/smoke_test_mcp.py`).
- GitHub Actions CI & release workflow definitions, issue/PR templates, `SECURITY.md`, `CONTRIBUTING.md`, and `docs/`.
- `AGENT_PROMPT.md` and `scripts/setup-and-verify.*` to wire `pkg/mcp` and `std.sys.Process` against the installed Blood compiler's `blood map` output.
