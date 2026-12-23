# Broker-backed consumer recovery demonstration.
# Starts the broker if needed, then runs scripts\recovery_test.py.
. "$PSScriptRoot\lib.ps1"

$root = Get-ProjectRoot
$py = Find-Python
if (-not $py) { throw 'Python not found. Run scripts\setup.ps1 first.' }
Set-Location $root

& "$PSScriptRoot\start_broker.ps1" | Out-Null
& $py "scripts\recovery_test.py"
exit $LASTEXITCODE
