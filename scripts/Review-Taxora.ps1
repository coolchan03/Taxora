# Windows PowerShell 5.1 or PowerShell 7. Run in an environment with Taxora dependencies.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$InputFile,
    [Parameter(Mandatory=$true)][string]$OutputFolder,
    [ValidateSet('Json','Supplement','ScheduleE')][string]$Mode = 'Json',
    [switch]$States,
    [string]$Python = 'python'
)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $InputFile).ProviderPath
$folder = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputFolder)
if (Test-Path -LiteralPath $folder) { throw 'Choose a new folder for each review.' }
$root = Split-Path -Parent $PSScriptRoot
$old = $env:TAXORA_STATES
$oldEncoding = $env:PYTHONIOENCODING
Push-Location -LiteralPath $root
try {
    $env:PYTHONIOENCODING = 'ascii:backslashreplace'
    if ($States) { $env:TAXORA_STATES = '1' }
    $params = @('-B','-m','taxora.review_return',$source)
    $pdf = Join-Path $folder 'review.pdf'
    if ($Mode -eq 'Supplement') { $params += @('--supplement-pdf',$pdf) }
    if ($Mode -eq 'ScheduleE') { $params += @('--schedule-e-draft',$pdf) }
    New-Item -ItemType Directory -Path $folder | Out-Null
    $response = & $Python @params
    $code = $LASTEXITCODE
    if ($code -notin @(0,1)) { throw "Review refused or failed ($code)." }
    $json = $response -join [Environment]::NewLine
    $report = ConvertFrom-Json -InputObject $json
    if ($report.status -notin @('review','blocked','unverified')) { throw 'Missing review status.' }
    [IO.File]::WriteAllText((Join-Path $folder 'result.json'),$json,[Text.UTF8Encoding]::new($false))
    Write-Output "Taxora review status $($report.status). See $folder"
    if ($report.status -ne 'review') { $code = 1 }
} finally {
    $env:TAXORA_STATES = $old
    $env:PYTHONIOENCODING = $oldEncoding
    Pop-Location
}
exit $code
