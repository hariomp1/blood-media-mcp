$ErrorActionPreference = "Stop"

Write-Host "=== Checking prerequisites ==="
foreach ($cmd in @("blood", "ffmpeg", "ffprobe")) {
    $found = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($null -eq $found) {
        Write-Error "$cmd not found on PATH. Note: Blood Windows x86_64 is experimental in 0.x; WSL2 is recommended if stdio MCP issues occur."
    }
    Write-Host "[OK] $cmd -> $($found.Source)"
}

Write-Host "`n=== Versions ==="
blood --version
ffmpeg -version | Select-Object -First 1
ffprobe -version | Select-Object -First 1

Write-Host "`n=== Checking official Blood mcp package ==="
try { blood pkg add mcp } catch { Write-Warning "Verify package.blood deps match your installed Blood version." }
try { blood pkg lock } catch { Write-Warning "Run 'blood pkg lock' after resolving package.blood." }

Write-Host "`n=== Exporting Blood API maps to .local-api-refs.txt ==="
$out = @()
$out += "### blood map 'mcp.*' --docs ###"
$out += (blood map 'mcp.*' --docs)
$out += ""
$out += "### blood map 'std.sys.Process.*' --docs ###"
$out += (blood map 'std.sys.Process.*' --docs)
$out | Set-Content -Path ".local-api-refs.txt" -Encoding UTF8

Write-Host "[OK] Saved API reference dump to .local-api-refs.txt"
Write-Host "Next step: run blood check, blood test, blood lint, and blood build --release, then smoke-test the binary."
