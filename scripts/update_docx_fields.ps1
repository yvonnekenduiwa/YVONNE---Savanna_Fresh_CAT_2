# Update fields (table of contents, page numbers) in a Word document.
# Usage: powershell -ExecutionPolicy Bypass -File scripts\update_docx_fields.ps1 -Docx <path>
param(
    [Parameter(Mandatory = $true)][string]$Docx,
    [string]$Pdf = ""
)

$ErrorActionPreference = "Stop"
$Docx = (Resolve-Path $Docx).Path

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Docx)
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() | Out-Null }
    $doc.Fields.Update() | Out-Null
    $doc.Repaginate()
    $pages = $doc.ComputeStatistics(2)
    $words = $doc.ComputeStatistics(0)
    $doc.Save()
    if ($Pdf -ne "") {
        $Pdf = [System.IO.Path]::GetFullPath($Pdf)
        if (Test-Path $Pdf) { Remove-Item $Pdf -Force }
        $doc.SaveAs([ref]$Pdf, [ref]17)  # wdFormatPDF
    }
    $doc.Close([ref]$false)
    Write-Output "updated: $Docx pages=$pages words=$words"
}
finally {
    $word.Quit()
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
}
