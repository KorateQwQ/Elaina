# 将逐格源稿序列化为原尺寸 PNG、可编辑 ORA 和展示图。只使用 PowerShell 7 与 Windows 自带的 GDI+。
using namespace System.Drawing
using namespace System.Drawing.Drawing2D
using namespace System.Drawing.Imaging
using namespace System.IO
using namespace System.IO.Compression
using namespace System.Xml

[CmdletBinding()] param ([string]$Output = (Join-Path $PSScriptRoot '../../坐姿'))
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$size = [Size]::new(40,56)
$name = '桐间纱路坐姿'
$out = [Directory]::CreateDirectory($Output).FullName
$plates = [Directory]::CreateDirectory((Join-Path $out '图层')).FullName
$colors = [Collections.Generic.Dictionary[char,Color]]::new()
$layers = [Collections.Generic.List[object]]::new()

function New-Plate { [Bitmap]::new($size.Width, $size.Height, [PixelFormat]::Format32bppArgb) }
function Merge-Plates ($list) {
    $result = New-Plate
    $g = [Graphics]::FromImage($result)
    foreach ($part in $list) { $g.DrawImageUnscaled($part.Image, 0, 0) }
    $g.Dispose(); $result
}
function Zoom ([Bitmap]$src, [int]$scale) {
    $bitmap = [Bitmap]::new($src.Width*$scale, $src.Height*$scale)
    $g = [Graphics]::FromImage($bitmap); $g.InterpolationMode = [InterpolationMode]::NearestNeighbor
    $g.PixelOffsetMode = [PixelOffsetMode]::Half; $g.CompositingMode = [CompositingMode]::SourceCopy
    $g.DrawImage($src, [Rectangle]::new(0,0,$bitmap.Width,$bitmap.Height), 0,0,$src.Width,$src.Height,[GraphicsUnit]::Pixel)
    $g.Dispose(); $bitmap
}
function Save-Png ([Bitmap]$src, [string]$file) { $src.Save($file,[ImageFormat]::Png) }

$plate = $null; $y = -1
foreach ($line in [File]::ReadAllLines((Join-Path $PSScriptRoot '坐姿.pixels'))) {
    if (!$line -or $line.StartsWith('#')) { continue }
    if ($line -cmatch '^([a-zA-Z])=([0-9a-fA-F]{6})$') {
        $colors.Add([char]$Matches[1],[ColorTranslator]::FromHtml('#'+$Matches[2])); continue
    }
    if ($line -match '^\[(\d\d [^\]]+)\]$') {
        $title = $Matches[1]; $id = $layers.Count + 1
        if (!$title.StartsWith(('{0:00} ' -f $id))) { throw "图层顺序错误：$line" }
        $plate = New-Plate; $y = -1
        $layers.Add([pscustomobject]@{Name=$title; Image=$plate; Entry=('data/{0:00}.png' -f $id) }); continue
    }
    if ($null -eq $plate) { throw "未指定图层：$line" }
    if ($line -match '^@(\d+)$') { $y = [int]$Matches[1]; continue }
    if ($line -cmatch '^L (.) (.+)$') {
        $pen = [Pen]::new($colors[[char]$Matches[1]],1); $coords = $Matches[2].Split(' ')
        $points = foreach ($word in $coords) {
            $x1,$y1 = [int[]]$word.Split(',')
            if ($x1 -notin (0..39) -or $y1 -notin (0..55)) { throw "折线越界：$line" }
            [Point]::new($x1,$y1)
        }
        $g = [Graphics]::FromImage($plate); $g.SmoothingMode = [SmoothingMode]::None
        $g.DrawLines($pen, [Point[]]$points); $g.Dispose(); $pen.Dispose(); continue
    }
    if ($line -cmatch '^(\d+) ([a-zA-Z.]+)$') {
        $left = [int]$Matches[1]; $row = $Matches[2]
        if ($y -notin (0..55) -or $left + $row.Length -gt 40) { throw "图层 $title 越界，y=$y 行：$line" }
        for ($i=0; $i -lt $row.Length; $i++) {
            $key = $row[$i]; if ($key -eq '.') { continue }
            if (!$colors.ContainsKey($key)) { throw "图层 $title 未定义色键 $key" }
            $plate.SetPixel($left+$i,$y,$colors[$key])
        }
        $y++; continue
    }
    throw "无法解析：$line"
}
foreach ($part in $layers) { Save-Png $part.Image (Join-Path $plates ($part.Name+'.png')) }
$chair = @($layers | Select-Object -First 3)
$person = @($layers | Select-Object -Skip 3)
$all = Merge-Plates $layers; $solo = Merge-Plates $person; $preview = Zoom $all 10
Save-Png $all (Join-Path $out "$name.png")
Save-Png $solo (Join-Path $out "${name}_无椅.png")
Save-Png $preview (Join-Path $out "${name}_10倍预览.png")

# ORA 的 XML 从前向后，和独立 PNG 的编号相反；椅子可整组隐藏。
$xml = [XmlDocument]::new(); $root = $xml.CreateElement('image'); $null = $xml.AppendChild($root)
$root.SetAttribute('w','40'); $root.SetAttribute('h','56'); $root.SetAttribute('version','0.0.3'); $root.SetAttribute('name',$name)
$stack = $xml.CreateElement('stack'); $null = $root.AppendChild($stack)
function Add-Group ($label,$parts) {
    $group = $xml.CreateElement('stack'); $group.SetAttribute('name',$label); $group.SetAttribute('isolation','isolate'); $null=$stack.AppendChild($group)
    for ($j=$parts.Count-1; $j -ge 0; $j--) {
        $part = $parts[$j]; $node = $xml.CreateElement('layer'); $node.SetAttribute('name',$part.Name); $node.SetAttribute('src',$part.Entry)
        $node.SetAttribute('x','0'); $node.SetAttribute('y','0'); $node.SetAttribute('composite-op','svg:src-over'); $null=$group.AppendChild($node)
    }
}
Add-Group '桐间纱路' $person; Add-Group '椅子' $chair
$memory = [MemoryStream]::new(); $zip = [ZipArchive]::new($memory,[ZipArchiveMode]::Create,$true)
function Put-Entry ([string]$file,[byte[]]$bytes,[CompressionLevel]$level=[CompressionLevel]::Optimal) {
    $entry = $zip.CreateEntry($file,$level); $entry.LastWriteTime = [DateTimeOffset]::new(2000,1,1,0,0,0,[TimeSpan]::Zero)
    $s = $entry.Open(); $s.Write($bytes,0,$bytes.Length); $s.Dispose()
}
Put-Entry 'mimetype' ([Text.Encoding]::ASCII.GetBytes('image/openraster')) ([CompressionLevel]::NoCompression)
Put-Entry 'stack.xml' ([Text.Encoding]::UTF8.GetBytes($xml.OuterXml))
$flat = [File]::ReadAllBytes((Join-Path $out "$name.png")); Put-Entry 'mergedimage.png' $flat; Put-Entry 'Thumbnails/thumbnail.png' $flat
foreach ($part in $layers) { Put-Entry $part.Entry ([File]::ReadAllBytes((Join-Path $plates ($part.Name+'.png')))) }
$zip.Dispose(); [File]::WriteAllBytes((Join-Path $out "$name.ora"),$memory.ToArray()); $memory.Dispose()
Write-Host "已导出 $($size.Width) × $($size.Height) 坐姿，$($person.Count) 个角色层、$($chair.Count) 个椅子层。"

# 参考插画只读入审稿板；不参与像素源稿、合成 PNG 或 ORA 的生成。
$board = [Bitmap]::new(1180,910)
$gfx = [Graphics]::FromImage($board)
$gfx.Clear([ColorTranslator]::FromHtml('#f2ece2'))
$gfx.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$ink = '#332e37'; $muted = '#645d66'; $accent = '#854759'; $well = '#c9c5c7'
function Panel ($x,$y,$w,$h,$hex) {
    $b = [SolidBrush]::new([ColorTranslator]::FromHtml($hex)); $gfx.FillRectangle($b,$x,$y,$w,$h); $b.Dispose()
}
function Caption ($text,$x,$y,$pt,$hex=$ink,$style=[FontStyle]::Regular) {
    $font = [Font]::new('Microsoft YaHei UI',[single]$pt,[FontStyle]$style,[GraphicsUnit]::Pixel)
    $brush=[SolidBrush]::new([ColorTranslator]::FromHtml($hex))
    $gfx.DrawString([string]$text,$font,$brush,[PointF]::new($x,$y)); $font.Dispose(); $brush.Dispose()
}
function Stamp ([Bitmap]$sprite,$x,$y,$k) {
    $gfx.InterpolationMode = [InterpolationMode]::NearestNeighbor; $gfx.PixelOffsetMode=[PixelOffsetMode]::Half
    $gfx.DrawImage($sprite,[Rectangle]::new($x,$y,40*$k,56*$k),0,0,40,56,[GraphicsUnit]::Pixel)
}
Panel 32 28 6 51 $accent; Caption '桐间纱路  /  坐姿' 52 21 32 $ink Bold
Caption '40 × 56 px     /     单帧角色素材' 54 64 15 $muted
Panel 32 106 1116 1 '#c4b9af'
Panel 32 129 280 338 '#e7ddd0'; Panel 328 129 268 338 $well; Panel 612 129 268 338 $well; Panel 896 129 252 338 '#e7ddd0'
$ref = [Bitmap]::new((Join-Path $PSScriptRoot '参考_用户提供.png'))
# 用户插画为 1024 方图，非透明范围 x=233..689。只去左右空边，不切掉发顶和鞋底。
$gfx.InterpolationMode = [InterpolationMode]::HighQualityBicubic; $gfx.PixelOffsetMode=[PixelOffsetMode]::Half
$gfx.DrawImage($ref,[Rectangle]::new(101,137,143,321),233,0,457,1024,[GraphicsUnit]::Pixel); $ref.Dispose()
Stamp $all 362 141 5; Stamp $solo 646 141 5
# 这里的两枚始终是严格 1:1 显示，不由页面布局二次缩放。
Stamp $all 956 171 1; Stamp $solo 1047 171 1
Caption '带椅' 957 238 14 $muted; Caption '无椅' 1049 238 14 $muted
Panel 918 277 208 1 '#c7b9ae'
Caption '双手并在膝前' 927 307 17 $ink; Caption '膝靠拢，脚尖分开' 927 344 17 $ink; Caption '人物、椅子可分别显隐' 927 381 17 $ink
Caption '01   用户提供的姿势参考' 37 473 17; Caption '02   带椅 · 5×' 333 473 17; Caption '03   无椅 · 5×' 617 473 17; Caption '04   原尺寸 · 1×' 901 473 17
Panel 32 516 1116 1 '#c4b9af'
Caption '独立图层' 32 532 23 $ink Bold; Caption '从后到前  /  01—03 椅子，04—19 人物' 142 539 15 $muted
for ($j=0; $j -lt $layers.Count; $j++) {
    $xx=32+112*($j%10); $yy=581+151*[math]::Floor($j/10)
    Panel $xx $yy 106 118 $well; Stamp $layers[$j].Image ($xx+13) ($yy+2) 2
    Caption ($layers[$j].Name.Split(' · ')[0]) ($xx+1) ($yy+120) 14 $ink
}
$gfx.Dispose(); Save-Png $board (Join-Path $out "${name}_分层对照.png"); $board.Dispose()
foreach ($img in @($all,$solo,$preview)) { $img.Dispose() }; foreach ($part in $layers) { $part.Image.Dispose() }
