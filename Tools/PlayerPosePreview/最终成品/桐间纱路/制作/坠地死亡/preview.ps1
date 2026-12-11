param([string]$Tml)
$ErrorActionPreference = 'Stop'
$character = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$preview = Join-Path $character '../../跑步研究/桐间纱路/preview.ps1'
$strip = Join-Path $character '坠地死亡/桐间纱路_坠落与着地.png'
& $preview -Tml $Tml -FrameStrip $strip -Frames 3 -FrameWidth 56 -FrameHeight 40 -OutputName 'syaro-ground' -ReviewName '坠落与着地双向'
