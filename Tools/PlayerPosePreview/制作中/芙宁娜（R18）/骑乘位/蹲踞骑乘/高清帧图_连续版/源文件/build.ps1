param(
    [string]$OutputDir = (Split-Path -Parent $PSScriptRoot),
    [string]$FFmpeg = 'ffmpeg',
    [string]$FFprobe = 'ffprobe'
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$runtime = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'
if (Test-Path -LiteralPath (Join-Path $runtime 'sharp')) {
    $env:NODE_PATH = (@($env:NODE_PATH,$runtime) | Where-Object { $_ }) -join [IO.Path]::PathSeparator
}
$dest = [IO.Path]::GetFullPath($OutputDir,$PWD.Path)
$folder = Join-Path $dest '逐帧'
$preview = Join-Path $dest '试播'
$encoder = Join-Path $PSScriptRoot '../../../背面动作/源文件/encode.mjs'
$ff = (Get-Command -Name $FFmpeg -CommandType Application -ErrorAction Stop).Source
$probe = (Get-Command -Name $FFprobe -CommandType Application -ErrorAction Stop).Source
node (Join-Path $PSScriptRoot 'render.mjs') $dest
node $encoder $folder $preview --no-cache

# 与 GIF 采用相同衬底。先合成一轮，再重复解码帧，避免逐轮拼接时增加尾帧。
$filter = 'color=c=0x212333:s=896x1152:r=50,format=rgb24[bg];[bg][0:v]overlay=shortest=1:format=rgb,scale=out_color_matrix=bt709,format=yuv420p,loop=loop=5:size=53:start=0,setpts=N/(50*TB)'
& $ff -hide_banner -loglevel error -nostdin -y -framerate 50 -start_number 1 -i (Join-Path $folder '%02d.png') `
    -filter_complex $filter -frames:v 318 -an -c:v libx264 -preset medium -crf 14 -bf 2 -g 53 -keyint_min 53 `
    -sc_threshold 0 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 `
    -movflags +faststart (Join-Path $preview '连续六轮_50fps.mp4')
python -B -X utf8 (Join-Path $PSScriptRoot 'verify.py') $dest $ff $probe
