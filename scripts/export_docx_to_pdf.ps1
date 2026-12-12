$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $root 'outputs\f1_2026_portfolio'
$names = @(
  'F1_2026_Research_Paper_Forecast_Edition',
  'F1_2026_Final_Report_Forecast_Edition',
  'F1_2026_Forecast_QA_Brief',
  'F1_2026_Full_Analysis_Report_Forecast_Edition',
  'F1_2026_Executive_Summary'
)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
  foreach ($name in $names) {
    $docx = Join-Path $out ($name + '.docx')
    $pdf = Join-Path $out ($name + '.pdf')
    $doc = $word.Documents.Open($docx, $false, $true)
    try { $doc.ExportAsFixedFormat($pdf, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false) }
    finally { $doc.Close(0) }
    Write-Output "Exported $name"
  }
}
finally { $word.Quit() }
