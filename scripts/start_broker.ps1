# Starts the Kafka broker (KRaft, native Windows) if it is not already running.
# Invokes the JVM directly with a wildcard classpath: the stock .bat wrappers
# overflow the cmd.exe 8191-character limit when the project path is long.
param([switch]$Foreground)
. "$PSScriptRoot\lib.ps1"

$java = Initialize-JavaEnv
$kafka = Get-KafkaHome
$libs = Join-Path $kafka 'libs'
$conf = Render-KafkaConfig
$logDir = Join-Path (Get-DataDir) 'kafka-logs'
$log4j = Join-Path $kafka 'config\log4j2.yaml'
$jvmOpts = @(
    '-Xmx1G', '-Xms512M', '-server',
    '-XX:+UseG1GC', '-XX:MaxGCPauseMillis=20',
    '-XX:InitiatingHeapOccupancyPercent=35', '-XX:+ExplicitGCInvokesConcurrent',
    "-Dlog4j2.configurationFile=file:$log4j"
)

if (Test-BrokerPort -Port 9092) {
    Write-Host "[broker] Kafka already listening on localhost:9092 - leaving it running."
    exit 0
}

# Format storage on first start.
$metaFile = Join-Path $logDir 'meta.properties'
if (-not (Test-Path $metaFile)) {
    New-Item -ItemType Directory -Force $logDir | Out-Null
    Write-Host "[broker] Formatting KRaft storage (first start)..."
    # Kafka cluster IDs are base64url-encoded UUIDs without padding.
    $bytes = [guid]::NewGuid().ToByteArray()
    $clusterId = [Convert]::ToBase64String($bytes).Replace('+', '-').Replace('/', '_').TrimEnd('=')
    # The JVM writes a benign Log4j "Reconfiguration failed" message to stderr.
    # With $ErrorActionPreference='Stop' (set in lib.ps1) PowerShell would abort
    # the script on that stderr output even though the format succeeded, so the
    # stderr is captured to a log file and the exit code is judged explicitly.
    $formatErr = Join-Path (Get-LogDir) 'kafka-format.err.log'
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & $java @jvmOpts -cp "$libs\*" kafka.tools.StorageTool format --standalone -t $clusterId -c $conf 2> $formatErr
    $formatExit = $LASTEXITCODE
    $ErrorActionPreference = $prevEap
    if ($formatExit -ne 0 -or -not (Test-Path $metaFile)) {
        throw "StorageTool format failed (exit $formatExit). See $formatErr"
    }
    Write-Host '[broker] KRaft storage formatted.'
}

if ($Foreground) {
    & $java @jvmOpts -cp "$libs\*" kafka.Kafka $conf
    exit $LASTEXITCODE
}

$outDir = Get-LogDir
$stdout = Join-Path $outDir 'kafka.out.log'
$stderr = Join-Path $outDir 'kafka.err.log'
Write-Host "[broker] Starting Kafka..."
# Run from the project root with relative paths: neither the Kafka
# distribution path nor the config path then contains spaces, which avoids
# Windows argument-quoting problems in Start-Process.
$root = Get-ProjectRoot
$relLibs = "vendor\$(Split-Path -Leaf $kafka)\libs\*"
$relConf = 'data\kafka-runtime.properties'
$relLog4j = "vendor\$(Split-Path -Leaf $kafka)\config\log4j2.yaml"
$jvmOptsRel = @(
    '-Xmx1G', '-Xms512M', '-server',
    '-XX:+UseG1GC', '-XX:MaxGCPauseMillis=20',
    '-XX:InitiatingHeapOccupancyPercent=35', '-XX:+ExplicitGCInvokesConcurrent',
    "-Dlog4j2.configurationFile=file:$relLog4j"
)
$argString = (@($jvmOptsRel) + @('-cp', $relLibs, 'kafka.Kafka', $relConf)) -join ' '
$p = Start-Process -FilePath $java -ArgumentList $argString -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
Set-ServiceState -Name 'broker' -Values @{ pid = $p.Id; started_at = (Get-Date).ToString('s'); log = (Get-RelativePath $stdout) }

if (Wait-BrokerReady -TimeoutSeconds 120) {
    Write-Host "[broker] Kafka is ready on localhost:9092 (pid $($p.Id))."
} else {
    throw "Kafka did not become ready within 120s. See $stdout and $stderr"
}

