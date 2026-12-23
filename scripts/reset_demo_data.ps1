# Resets demonstration data only: SQLite database, consumer group offsets and
# Kafka event logs. Never touches project source files.
param([switch]$KeepKafkaLogs)
. "$PSScriptRoot\lib.ps1"

$root = Get-ProjectRoot
$db = Join-Path (Get-DataDir) 'coldchain.db'
foreach ($suffix in @('', '-wal', '-shm')) {
    $f = "$db$suffix"
    if (Test-Path $f) { Remove-Item $f -Force; Write-Host "[reset] removed $f" }
}

if (-not $KeepKafkaLogs) {
    $running = Test-BrokerPort -Port 9092
    if ($running) {
        Write-Host "[reset] stopping broker first..."
        & "$PSScriptRoot\stop_broker.ps1"
    }
    $logDir = Join-Path (Get-DataDir) 'kafka-logs'
    if (Test-Path $logDir) {
        Remove-Item $logDir -Recurse -Force
        Write-Host "[reset] removed Kafka event logs (topics and consumer offsets reset)."
    }
}

$runState = Join-Path (Get-RunDir) 'state.json'
if (Test-Path $runState) { Remove-Item $runState -Force }

$py = Find-Python
if (-not $py) { throw 'Python not found' }
& $py -c "import sys; sys.path.insert(0, r'$root'); from app.database import db; db.init_db(); print('[reset] database re-initialised')"
