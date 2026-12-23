# Runs the automated test suite and writes a JUnit XML report.
param([switch]$Integration)
. "$PSScriptRoot\lib.ps1"

$root = Get-ProjectRoot
$py = Find-Python
if (-not $py) { throw 'Python not found. Run scripts\setup.ps1 first.' }
Set-Location $root

New-Item -ItemType Directory -Force (Join-Path $root 'reports') | Out-Null
$pytestArgs = @('-m', 'pytest', '--junitxml=reports\pytest-results.xml')
if (-not $Integration) { $pytestArgs += @('-m', 'not integration') }
& $py @pytestArgs
$code = $LASTEXITCODE
Write-Host "pytest exit code: $code (report: reports\pytest-results.xml)"
exit $code
