# First-time setup: Python environment, Java check, Kafka broker download, .env, database.
. "$PSScriptRoot\lib.ps1"

$root = Get-ProjectRoot
Set-Location $root
$kafkaVersion = '4.4.0'
$kafkaScala = '2.13'

Write-Host '=== 1. Python ==='
$basePython = Find-BasePython
if (-not $basePython) {
    throw 'Python 3.10+ not found. Install it first, e.g.: winget install Python.Python.3.12'
}
Write-Host "[python] $basePython"

Write-Host '=== 2. Virtual environment ==='
$venvDir = Join-Path $root '.venv'
$venvPython = Join-Path $venvDir 'Scripts\python.exe'
if (-not (Test-VenvHealthy -VenvPython $venvPython)) {
    if (Test-Path $venvDir) {
        Write-Host '[venv] existing environment is invalid or from another machine - recreating'
        Remove-Item $venvDir -Recurse -Force
    }
    & $basePython -m venv $venvDir
    Write-Host '[venv] created .venv'
} else {
    Write-Host '[venv] .venv is present and healthy'
}
& $venvPython -m pip install --quiet --upgrade pip
& $venvPython -m pip install --quiet -r (Join-Path $root 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'pip install failed' }
Write-Host '[venv] dependencies installed'

Write-Host '=== 3. Java (needed by the Kafka broker) ==='
$java = Find-Java
if (-not $java) {
    throw 'Java 17+ not found. Install it, e.g.: winget install EclipseAdoptium.Temurin.17.JDK'
}
Write-Host "[java] $java"

Write-Host '=== 4. Kafka broker ==='
$vendor = Join-Path $root 'vendor'
New-Item -ItemType Directory -Force $vendor | Out-Null
$kafkaDir = Join-Path $vendor "kafka_$($kafkaScala)-$kafkaVersion"
if (-not (Test-Path (Join-Path $kafkaDir 'libs'))) {
    $tgz = Join-Path $env:TEMP "kafka_$($kafkaScala)-$kafkaVersion.tgz"
    $urls = @(
        "https://downloads.apache.org/kafka/$kafkaVersion/kafka_$($kafkaScala)-$kafkaVersion.tgz",
        "https://archive.apache.org/dist/kafka/$kafkaVersion/kafka_$($kafkaScala)-$kafkaVersion.tgz"
    )
    $downloaded = $false
    foreach ($url in $urls) {
        try {
            Write-Host "[kafka] downloading $url"
            Invoke-WebRequest -Uri $url -OutFile $tgz -UseBasicParsing
            $downloaded = $true
            break
        } catch {
            Write-Host "[kafka] failed: $($_.Exception.Message)"
        }
    }
    if (-not $downloaded) { throw 'could not download Kafka' }
    tar -xzf $tgz -C $vendor
    if ($LASTEXITCODE -ne 0) { throw 'could not extract Kafka' }
    Write-Host '[kafka] extracted'
} else {
    Write-Host '[kafka] already present'
}

Write-Host '=== 5. Configuration ==='
$envFile = Join-Path $root '.env'
if (-not (Test-Path $envFile)) {
    Copy-Item (Join-Path $root '.env.example') $envFile
    Write-Host '[env] .env created from .env.example - add your Africa''s Talking API key and recipient.'
} else {
    Write-Host '[env] .env already exists (left untouched)'
}

Write-Host '=== 6. Database ==='
& $venvPython -m app.manage init-db

Write-Host ''
Write-Host 'Setup complete. Next:'
Write-Host '  scripts\start_system.ps1     start broker, consumer, producer, dashboard'
Write-Host '  scripts\run_tests.ps1        run the automated test suite'
Write-Host '  scripts\run_recovery_test.ps1  broker-backed offset-recovery demo'
Write-Host '  scripts\run_latency_test.ps1   end-to-end latency measurement'
