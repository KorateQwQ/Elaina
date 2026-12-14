param(
    [string]$OutputDir,
    [string]$FramesDir = (Join-Path $env:TEMP ('CloseupFrames-' + [guid]::NewGuid().ToString('N'))),
    [switch]$FramesOnly,
    [switch]$Stable
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$runtime = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'
if (Test-Path -LiteralPath (Join-Path $runtime 'sharp')) {
    $env:NODE_PATH = (@($env:NODE_PATH, $runtime) | Where-Object { $_ }) -join [IO.Path]::PathSeparator
}
$frames = [IO.Path]::GetFullPath($FramesDir, $PWD.Path)
$original = Split-Path -Parent $PSScriptRoot
if (-not $OutputDir) {
    $OutputDir = if ($Stable) { Join-Path $original '固定前景版' } else { $original }
}
$dest = [IO.Path]::GetFullPath($OutputDir, $PWD.Path)
$options = @()
if ($Stable) {
    if ([IO.Path]::TrimEndingDirectorySeparator($dest) -eq $original) { throw '固定前景版需另存，保留原版作眼神逐帧对照' }
    $options += '--stable'
}
Write-Output "逐帧目录 $frames"
& node (Join-Path $PSScriptRoot 'render.mjs') $frames @options
if ($LASTEXITCODE -ne 0) { throw '补帧失败' }
if ($FramesOnly) { return }
& node (Join-Path $PSScriptRoot '../../骑乘位/背面动作/源文件/encode.mjs') $frames $dest
if ($LASTEXITCODE -ne 0) { throw '编码失败' }
& python -B -X utf8 (Join-Path $PSScriptRoot 'verify.py') $frames $dest @options
if ($LASTEXITCODE -ne 0) { throw '回读失败' }
if ($Stable) {
    & python -B -X utf8 (Join-Path $PSScriptRoot 'compare.py') $frames $dest
    if ($LASTEXITCODE -ne 0) { throw '对比图导出失败' }
}
