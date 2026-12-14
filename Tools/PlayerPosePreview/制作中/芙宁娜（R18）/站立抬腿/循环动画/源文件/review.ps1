using namespace System.Drawing
using namespace System.Drawing.Imaging
using namespace System.Drawing.Drawing2D
using namespace System.IO
param([string]$OutputDir = (Split-Path -Parent $PSScriptRoot))
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$folder=[Path]::GetFullPath($OutputDir)
$action=[Directory]::GetParent($PSScriptRoot).Parent.FullName
$actor=[Directory]::GetParent($action).FullName
$preview=[Directory]::GetParent($actor).Parent.FullName
$spec=Get-Content -LiteralPath (Join-Path $folder '源文件/坐标.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$board=[Bitmap]::new(1920,3088,[PixelFormat]::Format32bppArgb)
$g=[Graphics]::FromImage($board)
$g.Clear([ColorTranslator]::FromHtml('#111B2C'))
$g.InterpolationMode=[InterpolationMode]::NearestNeighbor
$g.PixelOffsetMode=[PixelOffsetMode]::Half
$g.TextRenderingHint=[System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$hi='#EDF7FF'
$blue='#81D8F3'
$mute='#ADBED3'
$tile='#2B3C57'
$fonts=@{}
function Write-StandLabel([string]$text,[int]$x,[int]$y,[int]$size,[string]$color,[bool]$bold=$false){
    $key=[string]$size+[string]$bold
    if(-not $fonts.ContainsKey($key)){
        $style=if($bold){[FontStyle]::Bold}else{[FontStyle]::Regular}
        $fonts[$key]=[Font]::new('Microsoft YaHei UI',$size,$style,[GraphicsUnit]::Pixel)
    }
    $brush=[SolidBrush]::new([ColorTranslator]::FromHtml($color))
    if($g.MeasureString($text,$fonts[$key]).Width+$x -gt $board.Width){throw "文字出界 $text"}
    $g.DrawString($text,$fonts[$key],$brush,[single]$x,[single]$y)
    $brush.Dispose()
}
function Add-StandCard([int]$x,[int]$y,[int]$w,[int]$h,[string]$color=$tile){
    $brush=[SolidBrush]::new([ColorTranslator]::FromHtml($color))
    $g.FillRectangle($brush,$x,$y,$w,$h)
    $brush.Dispose()
}
function Add-StandArt([string]$file,[int]$x,[int]$y,[int]$scale,[int]$frame=1,[int]$sx=0,[int]$w=56,[int]$h=56){
    $img=[Bitmap]::new($file)
    $index=$frame-1
    $ux=$sx+($index%4)*56
    $uy=[Math]::Floor($index/4)*56
    if($ux+$w -gt $img.Width -or $uy+$h -gt $img.Height){ throw "裁切出界 $file" }
    $g.DrawImage($img,[Rectangle]::new($x,$y,$w*$scale,$h*$scale),$ux,$uy,$w,$h,[GraphicsUnit]::Pixel)
    $img.Dispose()
}
$portrait=Join-Path $actor '立绘/芙宁娜.png'
$example=Join-Path $actor '俯身回眸/芙宁娜_俯身回眸.png'
$single=Join-Path $folder '单人/芙宁娜_单人帧表.png'
$sheet=Join-Path $folder '动作帧表.png'
Write-StandLabel '芙宁娜    /    站立抬腿' 54 29 40 $hi $true
Write-StandLabel '56 × 56 px     /     16 帧     /     1.00 秒     /     26 层' 1234 42 22 $blue
$major=@($portrait,$example,$single,$sheet)
$titles=@('原立绘','俯身回眸','首帧 · 单人','首帧 · 合成')
for($i=0;$i -lt 4;$i++){
    $x=56+$i*456
    Add-StandCard $x 105 440 467
    Write-StandLabel $titles[$i] ($x+16) 122 22 $hi $true
    $w=if($i -le 1){40}else{56}
    Add-StandArt $major[$i] ($x+364) 111 1 1 0 $w
    Add-StandArt $major[$i] ($x+220-($w*7/2)) 170 7 1 0 $w
    Add-StandCard $x 562 440 2 '#6484AA'
}
Write-StandLabel '头部对照' 54 600 28 $hi $true
Write-StandLabel '同一裁切高度    /    原尺寸与 6 倍' 244 608 19 $mute
$heads=@((Join-Path $preview '图解/伊蕾娜无帽站姿.png'),(Join-Path $preview '图解/画师侧面鞋/画师空手站姿.png'),(Join-Path $preview '最终成品/天童爱丽丝/立绘/天童爱丽丝.png'),(Join-Path $preview '最终成品/桐间纱路/立绘/桐间纱路.png'),$portrait,$single)
$names=@('伊蕾娜','Saber','天童爱丽丝','桐间纱路','芙宁娜 · 立绘','芙宁娜 · 首帧')
for($i=0;$i -lt 6;$i++){
    $x=56+$i*304
    $sx=if($i -eq 5){16}else{0}
    Add-StandCard $x 660 288 250
    Write-StandLabel $names[$i] ($x+15) 671 18 $hi
    Add-StandArt $heads[$i] ($x+229) 668 1 1 $sx 40 32
    Add-StandArt $heads[$i] ($x+24) 708 6 1 $sx 40 32
}
Write-StandLabel '动作参考' 54 944 28 $hi $true
Write-StandLabel 'Langbai 生成图    /    01 采用用户选定的新版' 244 952 19 $mute
$refs=@('01_起始.png','02_中间.png','03_贴合.png')
$titles=@('01    起始','03    中间','06    贴合')
for($i=0;$i -lt 3;$i++){
    $x=56+$i*608
    Add-StandCard $x 998 592 365
    Write-StandLabel $titles[$i] ($x+16) 1010 20 $blue $true
    $im=[Bitmap]::new((Join-Path $action ('参考图/'+$refs[$i])))
    $g.InterpolationMode=[InterpolationMode]::HighQualityBicubic
    $g.DrawImage($im,[Rectangle]::new(($x+16),1053,224,288),0,0,$im.Width,$im.Height,[GraphicsUnit]::Pixel)
    $g.InterpolationMode=[InterpolationMode]::NearestNeighbor
    $im.Dispose()
    Add-StandArt $sheet ($x+277) 1057 5 $spec.referenceFrames[$i]
}
Write-StandLabel '完整循环' 54 1396 28 $hi $true
Write-StandLabel '从左到右，再换行    /    每张下方标出停留时间' 244 1404 19 $mute
for($i=0;$i -lt 16;$i++){
    $x=56+($i%8)*228
    $y=1452+[Math]::Floor($i/8)*234
    Add-StandCard $x $y 212 218
    Add-StandArt $sheet ($x+22) ($y+6) 3 ($i+1)
    $accent=if(($i+1) -in $spec.referenceFrames){$blue}else{$mute}
    Write-StandLabel ('{0:D2}     /     {1} ms' -f ($i+1),$spec.frames[$i].delayMs) ($x+40) ($y+179) 17 $accent
}
Write-StandLabel '分层顺序' 54 1946 28 $hi $true
Write-StandLabel '从后到前    /    人物取第 01 帧，飞溅取第 06 帧' 244 1954 19 $mute
for($i=0;$i -lt $spec.layers.Count;$i++){
    $x=56+($i%7)*260
    $y=2004+[Math]::Floor($i/7)*248
    $layer=$spec.layers[$i]
    Add-StandCard $x $y 244 232
    Write-StandLabel ('{0:D2}' -f ($i+1)) ($x+12) ($y+12) 17 $blue $true
    Write-StandLabel $layer.title.Replace('_',' · ') ($x+48) ($y+10) 17 $hi
    $pick=if($layer.id -eq 'spray'){6}else{1}
    Add-StandArt (Join-Path $folder ('分层/'+$layer.file)) ($x+38) ($y+51) 3 $pick
}
for($i=0;$i -lt 2;$i++){
    $x=56+($i+5)*260
    Add-StandCard $x 2748 244 232
    Write-StandLabel (@('06   /   单人','06   /   合成')[$i]) ($x+18) 2759 18 $blue $true
    Add-StandArt (@($single,$sheet)[$i]) ($x+38) 2799 3 6
}
Write-StandLabel '原立绘和俯身回眸使用用户提供的原稿。双人画布向两侧扩展，角色保持原有像素密度。' 54 3017 20 $mute
$board.Save((Join-Path $folder '立绘与动作分层对照.png'),[ImageFormat]::Png)
foreach($font in $fonts.Values){$font.Dispose()}
$g.Dispose()
$board.Dispose()
