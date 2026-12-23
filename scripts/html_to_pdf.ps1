# Convert the assembled report HTML to PDF using Microsoft Word.
# Usage: powershell -ExecutionPolicy Bypass -File scripts\html_to_pdf.ps1 -Html <path> -Pdf <path>
param(
    [Parameter(Mandatory = $true)][string]$Html,
    [Parameter(Mandatory = $true)][string]$Pdf
)

$ErrorActionPreference = "Stop"
$Html = (Resolve-Path $Html).Path
$PdfDir = Split-Path -Parent $Pdf
if (-not (Test-Path $PdfDir)) { New-Item -ItemType Directory -Force -Path $PdfDir | Out-Null }
$Pdf = [System.IO.Path]::GetFullPath($Pdf)
if (Test-Path $Pdf) { Remove-Item $Pdf -Force }

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Html, $false, $true)
    # wdFormatPDF = 17
    $doc.SaveAs([ref]$Pdf, [ref]17)
    $pages = $doc.ComputeStatistics(2)  # wdStatisticPages
    $doc.Close([ref]$false)
    Write-Output "PDF written: $Pdf ($pages pages)"
}
finally {
    $word.Quit()
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
}
