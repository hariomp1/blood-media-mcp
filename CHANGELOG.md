# Changelog

All notable changes to `blood-media-mcp` are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed
- Derived `Copy` on `SilenceSegment` to satisfy `blood lint` with zero advisories.
- Updated `README.md` status banner to link directly to the published `v0.1.0` release.

## [0.1.0] - 2026-12-31

### Added
- Single-binary FFmpeg/FFprobe MCP server written in Blood (`v0.0.28+`) on top of `pkg/mcp`.
- Capability-scoped `package.blood` manifest (`[.Fs, .Process, .Stdio]`).
- Five stdio MCP tools: `probe_media`, `detect_silence`, `trim_clip`, `normalize_audio`, and `export_vertical`.
- Zero-shell argument builders (`src/ffmpeg/args.blood`), path/parameter validation (`src/ffmpeg/validator.blood`), and `silencedetect` stderr parser (`src/parsers/silencedetect.blood`).
- Unit test suite (`tests/args_tests.blood`) and zero-dependency Python JSON-RPC stdio smoke test (`scripts/smoke_test_mcp.py`).
- Linux `x86_64` release tarball with `SHA256SUMS.txt`, GitHub Actions CI/release workflows, `SECURITY.md`, `CONTRIBUTING.md`, and `docs/`.
