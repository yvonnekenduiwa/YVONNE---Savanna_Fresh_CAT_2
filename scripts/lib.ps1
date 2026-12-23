# Shared helpers for all project scripts.
$ErrorActionPreference = 'Stop'

function Get-ProjectRoot {
    # scripts/ lives one level below the project root
    return (Split-Path -Parent $PSScriptRoot)
}

function Get-DataDir {
    $d = Join-Path (Get-ProjectRoot) 'data'
    New-Item -ItemType Directory -Force $d | Out-Null
    return $d
}

function Get-RunDir {
    $d = Join-Path (Get-DataDir) 'run'
    New-Item -ItemType Directory -Force $d | Out-Null
    return $d
}

function Get-LogDir {
    $d = Join-Path (Get-ProjectRoot) 'logs'
    New-Item -ItemType Directory -Force $d | Out-Null
    return $d
}

function Find-Java {
    if ($env:JAVA_HOME) {
        $candidate = Join-Path $env:JAVA_HOME 'bin\java.exe'
        if (Test-Path $candidate) { return $candidate }
    }
    $cmd = Get-Command java.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $roots = @("$env:ProgramFiles\Eclipse Adoptium", "$env:ProgramFiles\Java", "$env:ProgramFiles\Microsoft")
    foreach ($root in $roots) {
        if (Test-Path $root) {
            $found = Get-ChildItem $root -Recurse -Filter java.exe -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($found) { return $found.FullName }
        }
    }
    return $null
}

function Test-VenvHealthy {
    param([string]$VenvPython)
    if (-not (Test-Path $VenvPython)) { return $false }
    $venvDir = Split-Path (Split-Path $VenvPython -Parent) -Parent
    $cfg = Join-Path $venvDir 'pyvenv.cfg'
    if (-not (Test-Path $cfg)) { return $false }
    $homeLine = Get-Content $cfg | Where-Object { $_ -match '^home\s*=' } | Select-Object -First 1
    if ($homeLine) {
        $baseHome = ($homeLine -replace '^home\s*=\s*', '').Trim()
        if ($baseHome -and -not (Test-Path $baseHome)) { return $false }  # base interpreter from another machine
    }
    try {
        $prefix = & $VenvPython -c "import sys; print(sys.prefix)" 2>$null
        if (-not $prefix -or $prefix.Trim() -ne $venvDir) { return $false }
    } catch { return $false }
    return $true
}

function Test-PythonExe {
    # Runs "<exe> --version" with a hard timeout and returns $true only for a
    # real Python 3.10+. The timeout matters: the Windows Store stub can block
    # while it tries to open the Store when no Python is actually installed.
    param([string]$Exe)
    if (-not $Exe -or -not (Test-Path $Exe)) { return $false }
    $out = [System.IO.Path]::GetTempFileName()
    $err = "$out.err"
    try {
        $p = Start-Process -FilePath $Exe -ArgumentList '--version' -NoNewWindow -PassThru `
            -RedirectStandardOutput $out -RedirectStandardError $err -ErrorAction Stop
        if (-not $p.WaitForExit(5000)) {
            try { $p.Kill() } catch {}
            return $false
        }
        $text = (Get-Content $out -Raw -ErrorAction SilentlyContinue) + (Get-Content $err -Raw -ErrorAction SilentlyContinue)
        if ($text -match 'Python (\d+)\.(\d+)') {
            return ([int]$Matches[1] -eq 3 -and [int]$Matches[2] -ge 10)
        }
        return $false
    } catch {
        return $false
    } finally {
        Remove-Item $out, $err -Force -ErrorAction SilentlyContinue
    }
}

function Find-BasePython {
    # Python interpreter usable for creating a venv (ignores any existing .venv).
    $cmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -notmatch 'WindowsApps') { return $cmd.Source }
    $candidate = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python" -Recurse -Filter python.exe -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -notmatch 'Launcher' } | Select-Object -First 1
    if ($candidate) { return $candidate.FullName }
    # Last resort: the Windows Store alias, but only if it really runs Python.
    if ($cmd -and (Test-PythonExe $cmd.Source)) { return $cmd.Source }
    return $null
}

function Find-Python {
    $venv = Join-Path (Get-ProjectRoot) '.venv\Scripts\python.exe'
    if (Test-Path $venv) {
        if (Test-VenvHealthy -VenvPython $venv) { return $venv }
        throw 'The .venv environment is invalid or was created on another machine. Run scripts\setup.ps1 to recreate it.'
    }
    return Find-BasePython
}

function Get-KafkaHome {
    $vendor = Join-Path (Get-ProjectRoot) 'vendor'
    $dir = Get-ChildItem $vendor -Directory -Filter 'kafka_*' -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $dir) { throw "Kafka distribution not found under $vendor. Run scripts\setup.ps1." }
    return $dir.FullName
}

function Initialize-JavaEnv {
    $java = Find-Java
    if (-not $java) { throw "Java not found. Install a JDK 17+ (e.g. winget install EclipseAdoptium.Temurin.17.JDK)." }
    $javaHome = Split-Path -Parent (Split-Path -Parent $java)
    $env:JAVA_HOME = $javaHome
    $env:PATH = "$javaHome\bin;$env:PATH"
    if (-not $env:KAFKA_HEAP_OPTS) { $env:KAFKA_HEAP_OPTS = '-Xmx1G -Xms512M' }
    return $java
}

function Get-KafkaRuntimeConfigPath {
    return (Join-Path (Get-DataDir) 'kafka-runtime.properties')
}

function Render-KafkaConfig {
    $root = Get-ProjectRoot
    $template = Join-Path $root 'config\kafka-server.properties'
    $logDir = (Join-Path (Get-DataDir) 'kafka-logs') -replace '\\', '/'
    $out = Get-KafkaRuntimeConfigPath
    (Get-Content $template -Raw).Replace('__KAFKA_LOG_DIR__', $logDir) | Set-Content -Path $out -Encoding ASCII
    return $out
}

function Test-BrokerPort {
    param([int]$Port = 9092)
    try {
        $c = New-Object Net.Sockets.TcpClient
        $c.Connect('127.0.0.1', $Port)
        $c.Close()
        return $true
    } catch { return $false }
}

function Wait-BrokerReady {
    param([int]$TimeoutSeconds = 120)
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-BrokerPort -Port 9092) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

function Get-RelativePath {
    param([string]$Path)
    $root = Get-ProjectRoot
    $full = [System.IO.Path]::GetFullPath($Path)
    if ($full.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
        return $full.Substring($root.Length).TrimStart('\', '/')
    }
    return $full
}

function Test-ProcessMatches {
    param([int]$ProcessId, [string[]]$Patterns)
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction SilentlyContinue
    if (-not $proc) { return $false }
    $cmd = $proc.CommandLine
    if (-not $cmd) { return $false }
    foreach ($p in $Patterns) { if ($cmd -match $p) { return $true } }
    return $false
}

function Read-State {
    $file = Join-Path (Get-RunDir) 'state.json'
    if (Test-Path $file) { return Get-Content $file -Raw | ConvertFrom-Json }
    return [pscustomobject]@{}
}

function Write-State {
    param($State)
    $file = Join-Path (Get-RunDir) 'state.json'
    $State | ConvertTo-Json -Depth 5 | Set-Content $file
}

function Set-ServiceState {
    param([string]$Name, [hashtable]$Values)
    $state = Read-State
    $obj = @{}
    if ($state.PSObject.Properties[$Name]) {
        $state.$Name.PSObject.Properties | ForEach-Object { $obj[$_.Name] = $_.Value }
    }
    foreach ($k in $Values.Keys) { $obj[$k] = $Values[$k] }
    $hash = @{}
    $state.PSObject.Properties | ForEach-Object { $hash[$_.Name] = $_.Value }
    $hash[$Name] = [pscustomobject]$obj
    Write-State ([pscustomobject]$hash)
}

function Get-ServiceState {
    param([string]$Name)
    $state = Read-State
    if ($state.PSObject.Properties[$Name]) { return $state.$Name }
    return $null
}

function Test-ProcessAlive {
    param([int]$ProcessId)
    if (-not $ProcessId) { return $false }
    return [bool](Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)
}
