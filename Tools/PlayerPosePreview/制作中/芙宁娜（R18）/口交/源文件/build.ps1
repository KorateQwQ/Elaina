param(
    [string]$OutputDir = (Split-Path -Parent $PSScriptRoot),
    [string]$FramesDir = (Join-Path $env:TEMP ('CloseupFrames-' + [guid]::NewGuid().ToString('N'))),
    [switch]$FramesOnly
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$runtime = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'
if (Test-Path -LiteralPath (Join-Path $runtime 'sharp')) {
    $env:NODE_PATH = (@($env:NODE_PATH, $runtime) | Where-Object { $_ }) -join [IO.Path]::PathSeparator
}
$frames = [IO.Path]::GetFullPath($FramesDir, $PWD.Path)
$dest = [IO.Path]::GetFullPath($OutputDir, $PWD.Path)
Write-Output "逐帧目录 $frames"
& node (Join-Path $PSScriptRoot 'render.mjs') $frames
if ($LASTEXITCODE -ne 0) { throw '补帧失败' }
if ($FramesOnly) { return }
& node (Join-Path $PSScriptRoot '../../骑乘位/背面动作/源文件/encode.mjs') $frames $dest
if ($LASTEXITCODE -ne 0) { throw '编码失败' }
& python -B -X utf8 (Join-Path $PSScriptRoot 'verify.py') $frames $dest
if ($LASTEXITCODE -ne 0) { throw '回读失败' }
