param([string]$Destination = "")
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not $Destination) {
    $Destination = Join-Path $root 'build/flutter-windows'
}
$Destination = [System.IO.Path]::GetFullPath($Destination)
if (Test-Path -LiteralPath $Destination) {
    throw "Destination must not exist: $Destination"
}
$client = Join-Path $root 'apps/client'
flutter create --project-name nexus360 --org io.nexus360 --platforms=windows $Destination
if ($LASTEXITCODE -ne 0) { throw 'Flutter scaffold failed' }

Copy-Item -LiteralPath (Join-Path $client 'pubspec.yaml') -Destination $Destination -Force
foreach ($directory in @('lib', 'test', 'tool')) {
    $target = Join-Path $Destination $directory
    New-Item -ItemType Directory -Path $target -Force | Out-Null
    Get-ChildItem -Path (Join-Path $client "$directory/*.dart") -File |
        Copy-Item -Destination $target -Force
}
@"
analyzer:
  errors:
    unused_import: error
"@ | Set-Content -LiteralPath (Join-Path $Destination 'analysis_options.yaml') -Encoding utf8
# Do not reuse a populated project or vendor Flutter-generated Windows binaries.
Write-Output "Windows project prepared at $Destination"
