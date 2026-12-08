param(
    [string]$OutputDirectory = ""
)

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot ".."))
if ($Root.Drive.Name -ne "D") {
    throw "Taxora source and workspaces must remain on D:."
}
$Version = (& python -B -c "from taxora.__version__ import __version__; print(__version__)").Trim()
if ($Version -notmatch '^[0-9]+\.[0-9]+\.[0-9]+$') {
    throw "Taxora version is not a release version: $Version"
}
if ([string]::IsNullOrWhiteSpace($OutputDirectory)) {
    $OutputDirectory = Join-Path $Root ".artifacts\release"
}
$OutputDirectory = [System.IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$Spec = Join-Path $Root ("packaging\taxora-{0}.spec" -f $Version)
if (-not (Test-Path -LiteralPath $Spec -PathType Leaf)) {
    throw "Versioned PyInstaller spec was not found: $Spec"
}
& pyinstaller --noconfirm --clean --distpath $OutputDirectory --workpath (Join-Path $Root ".artifacts\pyinstaller") $Spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE." }
$Artifact = Join-Path $OutputDirectory "Taxora-$Version.exe"
if (-not (Test-Path -LiteralPath $Artifact -PathType Leaf)) {
    throw "Versioned Taxora artifact was not created: $Artifact"
}
Write-Output $Artifact
