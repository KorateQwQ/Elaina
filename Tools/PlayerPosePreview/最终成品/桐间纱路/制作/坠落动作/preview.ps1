param([string]$Tml)
$ErrorActionPreference = 'Stop'
$character = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$preview = Join-Path $character '../../跑步研究/桐间纱路/preview.ps1'
$pose = Join-Path $character '坠落动作/桐间纱路_坠落.png'
& $preview -Tml $Tml -FrameStrip $pose -Frames 1 -FrameWidth 56 -FrameHeight 40 -OutputName 'syaro-fall' -ReviewName '坠落双向'
