using namespace System.Drawing
using namespace System.Drawing.Imaging
using namespace System.Drawing.Drawing2D
using namespace System.IO

# 离线审稿页。全部绘入内存位图，不创建窗口。
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$folder = [Directory]::GetParent($PSScriptRoot).FullName
$actor = [Directory]::GetParent($folder).Parent.FullName
$preview = [Directory]::GetParent($actor).Parent.FullName
$spec = [File]::ReadAllText((Join-Path $PSScriptRoot '坐标.json')) | ConvertFrom-Json
$idx = $spec.keyFrame - 1
$canvas = [Bitmap]::new(1760,2786,[PixelFormat]::Format32bppArgb)
$surface = [Graphics]::FromImage($canvas)
$surface.Clear([ColorTranslator]::FromHtml('#111A29'))
$surface.InterpolationMode = [InterpolationMode]::NearestNeighbor
$surface.PixelOffsetMode = [PixelOffsetMode]::Half
$surface.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$fonts = @{}
function Write-PlateLabel([string]$text,[int]$x,[int]$y,[int]$px,[string]$ink,[bool]$bold=$false) {
    $key = [string]$px + [string]$bold
    if (-not $fonts.ContainsKey($key)) {
        $style = if ($bold) { [FontStyle]::Bold } else { [FontStyle]::Regular }
        $fonts[$key] = [Font]::new('Microsoft YaHei UI',$px,$style,[GraphicsUnit]::Pixel)
    }
    $brush = [SolidBrush]::new([ColorTranslator]::FromHtml($ink))
    $surface.DrawString($text,$fonts[$key],$brush,[single]$x,[single]$y)
    $brush.Dispose()
}
function Add-PlateRect([int]$x,[int]$y,[int]$w,[int]$h,[string]$ink) {
    $brush = [SolidBrush]::new([ColorTranslator]::FromHtml($ink))
    $surface.FillRectangle($brush,$x,$y,$w,$h)
    $brush.Dispose()
}
function Add-PlateArt([string]$file,[int]$x,[int]$y,[int]$scale,[int]$frame=0,[int]$top=0,[int]$height=56) {
    $image=[Bitmap]::new($file)
    if ($image.Width -ne 40 -or $image.Height -lt 56*($frame+1)) {throw "图源尺寸不符 $file"}
    $box=[Rectangle]::new($x,$y,40*$scale,$height*$scale)
    $surface.DrawImage($image,$box,0,$frame*56+$top,40,$height,[GraphicsUnit]::Pixel)
    $image.Dispose()
}
$ink='#F3F7FC'
$muted='#ABBCD2'
$blue='#81DAF5'
$card='#25334A'
$original=Join-Path $actor '立绘/芙宁娜.png'
$example=Join-Path $actor '俯身回眸/芙宁娜_俯身回眸.png'
$still=Join-Path $folder '芙宁娜_正面.png'
$single=Join-Path $folder '芙宁娜_正面单人.png'
$strip=Join-Path $folder '动作帧表.png'
Write-PlateLabel '芙宁娜   /   正面动作与立绘对照' 54 36 38 $ink $true
Write-PlateLabel '40 × 56 px      /      15 帧      /      0.98 秒' 1284 48 22 $blue
$topArts=@($original,$example,$single,$still)
$topNames=@('原立绘','画风参考 · 俯身回眸','第 02 帧 · 单人','第 02 帧 · 合成')
for ($k=0;$k -lt 4;$k++) {
    $x=56+$k*416
    Add-PlateRect $x 108 400 648 $card
    Write-PlateLabel $topNames[$k] ($x+16) 128 22 $ink $true
    Add-PlateArt $topArts[$k] ($x+340) 120 1
    Add-PlateArt $topArts[$k] $x 184 10
    Add-PlateRect $x 744 400 2 '#517691'
}
Write-PlateLabel '头部对照' 54 795 28 $ink $true
Write-PlateLabel '同一裁切范围    /    原尺寸与 6 倍' 252 801 20 $muted
$portraits=@((Join-Path $preview '图解/伊蕾娜无帽站姿.png'),(Join-Path $preview '图解/画师侧面鞋/画师空手站姿.png'),(Join-Path $preview '最终成品/天童爱丽丝/立绘/天童爱丽丝.png'),(Join-Path $preview '最终成品/桐间纱路/立绘/桐间纱路.png'),$original,$single)
$titles=@('伊蕾娜','Saber','天童爱丽丝','桐间纱路','芙宁娜 · 立绘','芙宁娜 · 正面')
for($k=0;$k -lt 6;$k++) {
    $x=56+$k*278
    Add-PlateRect $x 852 258 242 $card
    Write-PlateLabel $titles[$k] ($x+10) 863 18 $ink
    Add-PlateArt $portraits[$k] ($x+208) 860 1 0 0 32
    Add-PlateArt $portraits[$k] ($x+9) 896 6 0 0 32
}
Write-PlateLabel '独立图层' 54 1130 28 $ink $true
Write-PlateLabel '第 02 帧为主    /    飞溅取第 06 帧' 252 1136 20 $muted
$labels=@('画面右长卷','画面左长卷','耳后短卷','前景躯干','画面左腿','画面右腿','前景细节','腰与髋','左臂与手掌','右臂与手掌','颈肩与胸','眉眼与脸','刘海与侧卷','环形呆毛','飞溅 · 第 06 帧')
[xml]$stack=[File]::ReadAllText((Join-Path $PSScriptRoot 'stack.xml'))
$items=@($stack.image.stack.layer)
[array]::Reverse($items)
for($k=0;$k -lt $items.Count;$k++) {
    $x=56+($k%8)*208
    $y=1186+[Math]::Floor($k/8)*348
    Add-PlateRect $x $y 192 330 $card
    Write-PlateLabel ('{0:D2}' -f ($k+1)) ($x+8) ($y+10) 17 $blue $true
    Write-PlateLabel $labels[$k] ($x+45) ($y+8) 18 $ink
    $file=Join-Path $folder ('分层/'+[Path]::GetFileName($items[$k].src))
    $pick = if ($k -eq 14) { 5 } else { $idx }
    Add-PlateArt $file ($x+16) ($y+74) 4 $pick
}
Add-PlateRect 1512 1534 192 330 $card
Write-PlateLabel '合成 · 第 06 帧' 1528 1542 18 $blue
Add-PlateArt $strip 1528 1608 4 5
Write-PlateLabel '循环节奏' 54 1908 28 $ink $true
Write-PlateLabel '所选关键姿势与各自停留时间' 252 1914 20 $muted
$picks=@(1,2,3,4,5,6,8,11)
for($k=0;$k -lt 8;$k++) {
    $x=56+$k*208
    Add-PlateRect $x 1962 192 280 $card
    $pick=$picks[$k]
    Write-PlateLabel ('{0:D2}  /  {1} ms' -f ($pick+1),$spec.frames[$pick].delayMs) ($x+10) 1970 18 $blue $true
    Add-PlateArt $strip ($x+16) 2009 4 $pick
}
Write-PlateLabel '正面动作参考' 54 2276 28 $ink $true
Write-PlateLabel '非官方生成图    /    高位接触、中位、低位' 292 2282 20 $muted
$refs=@('02_高位接触.png','03_中位.png','04_低位.png')
$poses=@(1,2,3)
for($k=0;$k -lt 3;$k++) {
    $x=56+$k*556
    Add-PlateRect $x 2338 536 300 $card
    $ref=[Bitmap]::new((Join-Path $folder ('../参考图/正面/'+$refs[$k])))
    $surface.DrawImage($ref,[Rectangle]::new(($x+6),2344,224,288),0,0,$ref.Width,$ref.Height,[GraphicsUnit]::Pixel)
    $ref.Dispose()
    Add-PlateArt $strip ($x+280) 2348 5 $poses[$k]
}
Add-PlateRect 56 2670 1648 2 '#364C65'
Write-PlateLabel '上排使用相同的 40 × 56 画布与 10 倍像素网格。立绘与俯身回眸均为用户提供的参考。' 54 2694 21 $muted
$canvas.Save((Join-Path $folder '立绘与动作分层对照.png'),[ImageFormat]::Png)
foreach ($font in $fonts.Values) { $font.Dispose() }
$surface.Dispose()
$canvas.Dispose()
