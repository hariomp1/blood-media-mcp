#!/usr/bin/env sh
set -eu

echo "=== Checking prerequisites ==="
for cmd in blood ffmpeg ffprobe; do
  if command -v "$cmd" >/dev/null 2>&1; then
    echo "[OK] $cmd -> $(command -v "$cmd")"
  else
    echo "[MISSING] $cmd not found on PATH" >&2
    exit 1
  fi
done

echo ""
echo "=== Versions ==="
blood --version
ffmpeg -version | head -n 1
ffprobe -version | head -n 1

echo ""
echo "=== Adding/checking official Blood mcp package ==="
blood pkg add mcp || echo "Note: if mcp is already in package.blood, verify the printed snippet matches."
blood pkg lock || true

echo ""
echo "=== Exporting Blood API maps to .local-api-refs.txt ==="
{
  echo "### blood map 'mcp.*' --docs ###"
  blood map 'mcp.*' --docs
  echo ""
  echo "### blood map 'std.sys.Process.*' --docs ###"
  blood map 'std.sys.Process.*' --docs
} > .local-api-refs.txt

echo "[OK] Saved API reference dump to .local-api-refs.txt"
echo "Next step: run blood check, blood test, blood lint, and blood build --release, then smoke-test the binary."
