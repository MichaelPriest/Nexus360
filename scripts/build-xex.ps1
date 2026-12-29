$ErrorActionPreference = 'Stop'
# Deliberately fail closed until a verified native adapter and XDK project exist.
if (-not $env:XEDK -or -not (Test-Path $env:XEDK)) { throw 'Set XEDK to an authorized, locally installed Xbox 360 development kit.' }
$project = Join-Path $PSScriptRoot '../xbox360/plugin/NexusConnect.vcxproj'
if (-not (Test-Path $project)) { throw 'Native XDK adapter/project not implemented. No XEX produced.' }
msbuild $project /p:Configuration=Release
if ($LASTEXITCODE -ne 0) { throw 'XDK build failed' }
if (-not (Test-Path (Join-Path $PSScriptRoot '../xbox360/plugin/out/NexusConnect.xex'))) { throw 'Missing native XEX' }
