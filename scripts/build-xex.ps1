param(
    [string]$Project = $env:NEXUS_XDK_PROJECT,
    [string]$Output = (Join-Path $PSScriptRoot '../xbox360/plugin/out/NexusConnect.xex')
)
$ErrorActionPreference = 'Stop'
# An authorized XDK-specific project must include xdk_entry.cpp/NEXUS_XDK.
# Do not substitute a desktop DLL or proprietary SDK downloads.
if (-not $env:XEDK -or -not (Test-Path $env:XEDK)) { throw 'Set XEDK to an authorized locally installed Xbox 360 development kit.' }
if (-not $Project) { $Project = Join-Path $PSScriptRoot '../xbox360/plugin/NexusConnect.vcxproj' }
if (-not (Test-Path $Project -PathType Leaf)) { throw 'Set NEXUS_XDK_PROJECT to an authorized XDK-specific project including xdk_entry.cpp. No XEX produced.' }
if (Test-Path $Output) { throw 'Remove or archive previous output before building; refusing stale artifact.' }
msbuild $Project /p:Configuration=Release /t:Rebuild
if ($LASTEXITCODE -ne 0) { throw 'XDK build failed' }
if (-not (Test-Path $Output -PathType Leaf)) { throw 'Missing native XEX at configured output path' }
$stream = [System.IO.File]::OpenRead((Resolve-Path $Output).Path)
try {
    $magic = New-Object byte[] 4
    if ($stream.Read($magic,0,4) -ne 4 -or [System.Text.Encoding]::ASCII.GetString($magic) -ne 'XEX2') { throw 'Output does not have an XEX2 header.' }
} finally { $stream.Dispose() }
Write-Host 'XEX header verified only. Hardware compatibility and residency are not certified.'
