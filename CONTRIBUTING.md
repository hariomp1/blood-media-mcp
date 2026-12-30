# Contributing to `blood-media-mcp`

Thank you for helping build `blood-media-mcp`! Because Blood is early pre-alpha (`0.x`), keeping tool logic small, pure, and strictly validated makes upgrades painless.

## Development Workflow

1. Check installed tools (`blood --version`, `ffmpeg -version`, `ffprobe -version`).
2. Run `./scripts/setup-and-verify.sh` (or `.ps1` on Windows) after any Blood upgrade to inspect updated `mcp` and `std.sys.Process` signatures.
3. Keep pure validation, argument-building, and parsing logic decoupled from subprocess calls so unit and property tests (`std.Tape`) run without spawning external binaries.
4. Before opening a pull request, run:
   ```sh
   blood check
   blood test
   blood lint
   ```

## Upgrading Blood Versions

Blood releases before `1.0` can include breaking compiler and stdlib changes. When updating:

```sh
blood update
blood pkg update
# Replace version numbers with the release you are migrating between:
blood rewrite --to <NEW_VERSION> --from <OLD_VERSION>
blood rewrite --to <NEW_VERSION> --from <OLD_VERSION> --apply
blood test
```

Document breaking adjustments in `CHANGELOG.md` and bump the tested Blood version in `README.md`.

## Security Rules for New Tools

- Build FFmpeg/FFprobe arguments strictly as arrays—never construct shell command strings.
- Validate paths against null bytes and leading `-` characters (argument injection).
- Enforce explicit bounds on every numeric argument (timestamps, CRF, bitrates, thresholds).
- Update `docs/tool-reference.md` and add test cases for invalid/edge inputs whenever adding a tool.
