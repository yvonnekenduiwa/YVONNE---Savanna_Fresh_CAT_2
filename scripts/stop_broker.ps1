# Stops only the Kafka broker process that this project started.
# Safety: the process owning port 9092 is stopped only when its command line
# is verifiably the Kafka broker (kafka.Kafka); unrelated Java processes are
# never touched. The port is re-checked at the end, and a failed shutdown is
# reported as a failure - never as success.
. "$PSScriptRoot\lib.ps1"

function Get-BrokerPortOwners {
    return @(Get-NetTCPConnection -LocalPort 9092 -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique)
}

$svc = Get-ServiceState -Name 'broker'
if ($svc -and $svc.pid -and (Test-ProcessAlive -ProcessId $svc.pid)) {
    Write-Host "[broker] Stopping Kafka (pid $($svc.pid))..."
    Stop-Process -Id $svc.pid -Force -ErrorAction SilentlyContinue
} else {
    Write-Host '[broker] No running broker process recorded by this project.'
}

# Give the OS a moment to release the port.
$deadline = (Get-Date).AddSeconds(45)
while ((Get-Date) -lt $deadline -and (Test-BrokerPort -Port 9092)) { Start-Sleep -Milliseconds 500 }

# The tracked pid may be a launcher (e.g. the Oracle javapath shim) whose child
# JVM keeps the port open. Stop the real JVM only if it is provably Kafka.
foreach ($procId in (Get-BrokerPortOwners)) {
    if ($procId -and (Test-ProcessMatches -ProcessId $procId -Patterns @('kafka\.Kafka'))) {
        Write-Host "[broker] Port 9092 is still held by the Kafka JVM (pid $procId) - stopping it."
        & taskkill.exe /PID $procId /T /F | Out-Null
    } elseif ($procId) {
        Write-Host "[broker] Port 9092 is held by pid $procId, which is NOT the Kafka broker - leaving it running."
    }
}

$deadline = (Get-Date).AddSeconds(30)
while ((Get-Date) -lt $deadline -and (Test-BrokerPort -Port 9092)) { Start-Sleep -Milliseconds 500 }

if (Test-BrokerPort -Port 9092) {
    Set-ServiceState -Name 'broker' -Values @{ stopped_at = (Get-Date).ToString('s') }
    throw '[broker] Kafka is still listening on port 9092 - shutdown FAILED.'
}

Set-ServiceState -Name 'broker' -Values @{ pid = 0; stopped_at = (Get-Date).ToString('s') }
Write-Host '[broker] Stopped - port 9092 is closed.'
exit 0
