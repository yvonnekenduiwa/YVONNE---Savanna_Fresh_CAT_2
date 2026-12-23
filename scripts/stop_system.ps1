# Stops only the services this project started (tracked in data/run/state.json).
# Every PID is re-verified against its command line before it is killed, so a
# stale state file can never terminate an unrelated process.
param([switch]$KeepBroker)
. "$PSScriptRoot\lib.ps1"

$patterns = @{
    producer  = @('app\.producer\.run_producer')
    consumer  = @('app\.consumer\.run_consumer')
    dashboard = @('streamlit', 'app/dashboard/dashboard\.py', 'app\\dashboard\\dashboard\.py')
    broker    = @('kafka\.Kafka')
}

function Stop-Tracked {
    param([string]$Name)
    $svc = Get-ServiceState -Name $Name
    if (-not $svc -or -not $svc.pid) {
        Write-Host "[$Name] not tracked - nothing to stop."
        return
    }
    if (-not (Test-ProcessAlive -ProcessId $svc.pid)) {
        Write-Host "[$Name] recorded process $($svc.pid) is not running."
        Set-ServiceState -Name $Name -Values @{ pid = 0 }
        return
    }
    if (-not (Test-ProcessMatches -ProcessId $svc.pid -Patterns $patterns[$Name])) {
        Write-Host "[$Name] pid $($svc.pid) no longer belongs to $Name - NOT killing it."
        Set-ServiceState -Name $Name -Values @{ pid = 0 }
        return
    }
    Write-Host "[$Name] stopping pid $($svc.pid)..."
    # /T stops the process tree of exactly this pid; never touches other processes.
    & taskkill.exe /PID $svc.pid /T /F | Out-Null
    Set-ServiceState -Name $Name -Values @{ pid = 0; stopped_at = (Get-Date).ToString('s') }
}

Stop-Tracked -Name 'producer'
Stop-Tracked -Name 'consumer'
Stop-Tracked -Name 'dashboard'
if (-not $KeepBroker) {
    # stop_broker.ps1 verifies the port afterwards and never reports a false success.
    & "$PSScriptRoot\stop_broker.ps1"
} else {
    Write-Host '[broker] kept running (-KeepBroker)'
}
Write-Host 'Done.'
