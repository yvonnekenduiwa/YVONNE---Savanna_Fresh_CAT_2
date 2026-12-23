# Starts the whole Savanna Fresh cold-chain stack:

#   Kafka broker -> topics -> SQLite -> stream consumer -> IoT producer -> dashboard

# Safe to re-run: services already running are left alone.

param(

    [switch]$NoDashboard,

    [switch]$NoProducer,

    [double]$BackfillMinutes = 12,

    [double]$Interval = 5,

    [string]$Scenario = 'mixed',

    [int]$Seed = 0

)

. "$PSScriptRoot\lib.ps1"



$root = Get-ProjectRoot

$py = Find-Python

if (-not $py) { throw 'Python not found. Run scripts\setup.ps1 first.' }

Set-Location $root



Write-Host '=== 1. Environment ==='

Initialize-JavaEnv | Out-Null

Write-Host "[env] python: $py"

Write-Host "[env] java  : $env:JAVA_HOME"



if (-not (Test-Path (Join-Path $root '.env'))) {

    Copy-Item (Join-Path $root '.env.example') (Join-Path $root '.env')

    Write-Host '[env] .env created from .env.example - fill in your Africa''s Talking values.'

}



Write-Host '=== 2. Broker ==='

& "$PSScriptRoot\start_broker.ps1"



Write-Host '=== 3. Topics and database ==='

& $py -m app.manage ensure-topics

if ($LASTEXITCODE -ne 0) { throw 'topic creation failed' }

& $py -m app.manage init-db

if ($LASTEXITCODE -ne 0) { throw 'database initialisation failed' }



Write-Host '=== 4. Stream consumer ==='

$consumer = Get-ServiceState -Name 'consumer'

if ($consumer -and (Test-ProcessAlive -ProcessId $consumer.pid)) {

    Write-Host "[consumer] already running (pid $($consumer.pid))"

} else {

    $out = Join-Path (Get-LogDir) 'consumer.out.log'

    $err = Join-Path (Get-LogDir) 'consumer.err.log'

    $p = Start-Process -FilePath $py -ArgumentList '-m','app.consumer.run_consumer' -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput $out -RedirectStandardError $err -PassThru

    Set-ServiceState -Name 'consumer' -Values @{ pid = $p.Id; started_at = (Get-Date).ToString('s'); log = (Get-RelativePath $out) }

    Write-Host "[consumer] started (pid $($p.Id))"

}



Write-Host '=== 5. IoT producer ==='

$producer = Get-ServiceState -Name 'producer'

if (-not $NoProducer) {

    if ($producer -and (Test-ProcessAlive -ProcessId $producer.pid)) {

        Write-Host "[producer] already running (pid $($producer.pid))"

    } else {

        $out = Join-Path (Get-LogDir) 'producer.out.log'

        $err = Join-Path (Get-LogDir) 'producer.err.log'

        $pArgs = @('-m','app.producer.run_producer','--mode','live','--then-live',

                  '--backfill-minutes', $BackfillMinutes, '--interval', $Interval,

                  '--scenario', $Scenario, '--seed', $Seed)

        $p = Start-Process -FilePath $py -ArgumentList $pArgs -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput $out -RedirectStandardError $err -PassThru

        Set-ServiceState -Name 'producer' -Values @{ pid = $p.Id; started_at = (Get-Date).ToString('s'); log = (Get-RelativePath $out) }

        Write-Host "[producer] started (pid $($p.Id)): backfill $BackfillMinutes min then live"

    }

}



Write-Host '=== 6. Dashboard ==='

if (-not $NoDashboard) {

    $dash = Get-ServiceState -Name 'dashboard'

    $portBusy = Test-BrokerPort -Port 8501

    if (($dash -and (Test-ProcessAlive -ProcessId $dash.pid)) -or $portBusy) {

        $pids = if ($dash) { $dash.pid } else { 'external' }

        Write-Host "[dashboard] already running (pid $pids) on port 8501"

    } else {

        $out = Join-Path (Get-LogDir) 'dashboard.out.log'

        $err = Join-Path (Get-LogDir) 'dashboard.err.log'

        $pArgs = @('-m','streamlit','run','app/dashboard/dashboard.py','--server.headless','true',

                  '--server.port','8501','--browser.gatherUsageStats','false')

        $p = Start-Process -FilePath $py -ArgumentList $pArgs -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput $out -RedirectStandardError $err -PassThru

        Set-ServiceState -Name 'dashboard' -Values @{ pid = $p.Id; started_at = (Get-Date).ToString('s'); log = (Get-RelativePath $out) }

        Write-Host "[dashboard] started (pid $($p.Id))"

    }

}



Write-Host ''

Write-Host '=== Savanna Fresh cold-chain system is up ==='

Write-Host '  Dashboard : http://localhost:8501'

Write-Host '  Broker    : 127.0.0.1:9092'

Write-Host '  Database  : data\coldchain.db'

Write-Host '  Logs      : logs\'

Write-Host '  Stop with : scripts\stop_system.ps1'






