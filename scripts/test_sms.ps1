# Sends one test SMS through the configured provider (sandbox or simulation).
. "$PSScriptRoot\lib.ps1"
$root = Get-ProjectRoot
$py = Find-Python
if (-not $py) { throw 'Python not found. Run scripts\setup.ps1 first.' }
Set-Location $root
& $py "scripts\test_sms.py" @args
exit $LASTEXITCODE
