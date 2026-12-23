# Fresh dependency installation that also works with long project paths.
#
# Why this exists: pip on Windows is limited to MAX_PATH (260 characters).
# Streamlit ships deeply nested template files, so at a long project root
# (e.g. inside nested course folders) "pip install -r requirements.txt" fails
# with an OSError even though the packages themselves are fine. uv is a
# pip-compatible installer whose file handling supports long paths, so it
# installs the same requirements without changing Windows registry settings.
#
# Usage:  scripts\setup_venv_uv.ps1
# Then:   scripts\start_system.ps1   (or the normal setup.ps1 on a short path)

. "$PSScriptRoot\lib.ps1"

$root = Get-ProjectRoot
Set-Location $root

$venvDir = Join-Path $root '.venv'
$venvPython = Join-Path $venvDir 'Scripts\python.exe'

if (-not (Test-Path $venvPython)) {
    $basePython = Find-BasePython
    if (-not $basePython) { throw 'Python 3.10+ not found. Install it first, e.g.: winget install Python.Python.3.12' }
    Write-Host "[venv] creating $venvDir"
    & $basePython -m venv $venvDir
    if ($LASTEXITCODE -ne 0) { throw 'could not create the virtual environment' }
} else {
    Write-Host '[venv] .venv already exists - reusing it'
}

& $venvPython -m pip install --quiet --upgrade pip
& $venvPython -m pip install --quiet uv
if ($LASTEXITCODE -ne 0) { throw 'could not install uv (needed to bypass the Windows path-length limit)' }

$uv = Join-Path $venvDir 'Scripts\uv.exe'
Write-Host '[deps] installing requirements.txt with uv (long-path safe)'
# uv writes progress to stderr; with $ErrorActionPreference='Stop' (set by lib.ps1)
# PowerShell would treat that as a terminating error. Judge by the exit code instead.
$prevEap = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $uv pip install -r (Join-Path $root 'requirements.txt') --python $venvPython
$uvExit = $LASTEXITCODE
$ErrorActionPreference = $prevEap
if ($uvExit -ne 0) { throw 'dependency installation failed' }

& $venvPython -c "import kafka, dotenv, requests, pandas, plotly, streamlit, pytest; print('dependencies OK')"
Write-Host '[deps] done. Next: scripts\start_system.ps1'
