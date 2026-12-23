# Runs the end-to-end latency measurement (broker + consumer must be running)
# and prints the resulting p50/p95.
. "$PSScriptRoot\lib.ps1"

$root = Get-ProjectRoot
$py = Find-Python
if (-not $py) { throw 'Python not found. Run scripts\setup.ps1 first.' }
Set-Location $root

& "$PSScriptRoot\start_broker.ps1" | Out-Null
& $py "scripts\latency_test.py"
$code = $LASTEXITCODE
if (Test-Path "$root\reports\latency_report.md") {
    Get-Content "$root\reports\latency_report.md" | Select-Object -First 20
}
exit $code
