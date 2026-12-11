using namespace System.Drawing
using namespace System.Drawing.Drawing2D
using namespace System.Drawing.Imaging
using namespace System.IO
using namespace System.IO.Compression

[CmdletBinding()] param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$character = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$stand = Join-Path $character '立绘'
$out = [Directory]::CreateDirectory((Join-Path $character '受击')).FullName
$layerDir = [Directory]::CreateDirectory((Join-Path $out '图层')).FullName
$stem = '桐间纱路_向右受击'
$width = 40
$height = 56
function New-Plate { [Bitmap]::new($width, $height, [PixelFormat]::Format32bppArgb) }

# 色键与站姿制作稿相同，此处只读取色板。
$colors = [Collections.Generic.Dictionary[char,Color]]::new()
foreach ($line in [File]::ReadLines((Join-Path $PSScriptRoot '../坐姿/坐姿.pixels'))) {
    if ($line -cmatch '^([a-zA-Z])=([a-fA-F0-9]{6})$') {
        $colors.Add([char]$Matches[1], [ColorTranslator]::FromHtml('#' + $Matches[2]))
    }
}
$drawn = @{}
foreach ($line in [File]::ReadLines((Join-Path $PSScriptRoot '受击.pixels'))) {
    if (!$line -or $line.StartsWith('#')) { continue }
    if ($line -match '^\[(.+)\]$') {
        $layer = New-Plate
        $drawn.Add($Matches[1], $layer)
        $y = -1
        continue
    }
    if ($line -match '^@(\d+)$') { $y = [int]$Matches[1]; continue }
    if ($line -cnotmatch '^(\d+) ([a-zA-Z.]+)$') { throw "无法解析画稿行 $line" }
    $x = [int]$Matches[1]; $row = $Matches[2]
    if ($y -lt 0 -or $y -ge $height -or $x + $row.Length -gt $width) { throw "画稿行越界 $line" }
    foreach ($key in $row.ToCharArray()) {
        if ($key -ne '.') { $layer.SetPixel($x, $y, $colors[$key]) }
        $x++
    }
    $y++
}

# 两次整格错行保持一对一映射。头绕眼位前倾，胸身绕肩部转向前面伸出的手。
function Move-Plate ([Bitmap]$src, [ValidateSet('头部','躯干')] [string]$joint) {
    $dst = New-Plate
    for ($y = 0; $y -lt $height; $y++) {
        for ($x = 0; $x -lt $width; $x++) {
            $pixel = $src.GetPixel($x, $y)
            if (!$pixel.A) { continue }
            if ($joint -eq '头部') {
                $px = $x + 4 - [int][Math]::Round(0.21 * ($y - 20))
                $py = $y + 2 + [int][Math]::Round(0.20 * ($px - 25))
            } else {
                $px = $x + 2 - [int][Math]::Round(0.55 * ($y - 25))
                $py = $y + 2 + [int][Math]::Round(0.19 * ($px - 23))
            }
            $dst.SetPixel($px, $py, $pixel)
        }
    }
    $dst
}
$original = @{}
foreach ($file in Get-ChildItem -LiteralPath (Join-Path $stand '图层') -Filter '*.png') {
    $part = ($file.BaseName.Substring(3) -split ' · ')[0]
    $original.Add($part, [Bitmap]::new($file.FullName))
}
$pieces = [ordered]@{
    '远耳 · 向上翻起的缎带' = $drawn['远耳']
    '后发 · 蜂蜜色外翘短卷' = (Move-Plate $original['后发'] '头部')
    '远腿 · 探地的白袜与搭扣鞋' = $drawn['远腿']
    '近腿 · 屈膝的白袜与搭扣鞋' = $drawn['近腿']
    '衬衫 · 颈部与前襟褶饰' = (Move-Plate $original['衬衫'] '躯干')
    '衬裙 · 白色荷叶边' = $drawn['衬裙']
    '外裙 · 向后扬起的炭黑褶面' = $drawn['外裙']
    '围裙 · 系带与褶边' = $drawn['围裙']
    '马甲 · 双排黄铜扣' = (Move-Plate $original['马甲'] '躯干')
    '领结 · 黑缎与金扣' = (Move-Plate $original['领结'] '躯干')
    '远臂 · 蜷回的手与腕饰' = $drawn['远臂']
    '近臂 · 前伸的手与腕饰' = $drawn['近臂']
    '面部 · 闭眼与张口' = (Move-Plate $drawn['面部'] '头部')
    '前发 · 齐刘海与贴脸卷梢' = (Move-Plate $original['前发'] '头部')
    '发箍 · 黑带与白色褶饰' = (Move-Plate $original['发箍'] '头部')
    '近耳 · 后扬的垂耳缎带' = $drawn['近耳']
}
$full = New-Plate
$g = [Graphics]::FromImage($full)
$paths = [ordered]@{}
foreach ($part in $pieces.GetEnumerator()) {
    $label = '{0:00} {1}' -f ($paths.Count + 1), $part.Key
    $file = Join-Path $layerDir ($label + '.png')
    $part.Value.Save($file, [ImageFormat]::Png)
    $paths.Add($label, $file)
    $g.DrawImageUnscaled($part.Value, 0, 0)
}
$g.Dispose()
$fullPath = Join-Path $out ($stem + '.png')
$full.Save($fullPath, [ImageFormat]::Png)

# ORA 和独立 PNG 引用完全相同的字节。相同画稿重复导出时保留相同归档内容。
$xml = [xml]'<image version="0.0.3" w="40" h="56"><stack/></image>'
$xml.DocumentElement.SetAttribute('name', $stem)
$stack = $xml.SelectSingleNode('/image/stack')
$archiveData = [MemoryStream]::new()
$zip = [ZipArchive]::new($archiveData, [ZipArchiveMode]::Create, $true)
function Add-Entry ([string]$name, [byte[]]$data, [CompressionLevel]$level = [CompressionLevel]::Optimal) {
    $entry = $zip.CreateEntry($name, $level)
    $entry.LastWriteTime = [DateTimeOffset]::new(2000,1,1,0,0,0,[TimeSpan]::Zero)
    $stream = $entry.Open(); $stream.Write($data, 0, $data.Length); $stream.Dispose()
}
Add-Entry 'mimetype' ([Text.Encoding]::ASCII.GetBytes('image/openraster')) ([CompressionLevel]::NoCompression)
foreach ($label in $paths.Keys) {
    $entryPath = 'data/' + $label.Substring(0,2) + '.png'
    Add-Entry $entryPath ([File]::ReadAllBytes($paths[$label]))
    $node = $xml.CreateElement('layer')
    foreach ($pair in @{ name=$label; src=$entryPath; x='0'; y='0'; 'composite-op'='svg:src-over' }.GetEnumerator()) {
        $node.SetAttribute($pair.Key, $pair.Value)
    }
    $null = $stack.PrependChild($node)
}
Add-Entry 'stack.xml' ([Text.Encoding]::UTF8.GetBytes($xml.OuterXml))
Add-Entry 'mergedimage.png' ([File]::ReadAllBytes($fullPath))
Add-Entry 'Thumbnails/thumbnail.png' ([File]::ReadAllBytes($fullPath))
$zip.Dispose()
[File]::WriteAllBytes((Join-Path $out ($stem + '.ora')), $archiveData.ToArray())
$archiveData.Dispose()

# 同一画布原点、倍率和脚底线，以便直接比较角色体型。
$standing = [Bitmap]::new((Join-Path $stand '桐间纱路.png'))
$board = [Bitmap]::new(568, 394)
$g = [Graphics]::FromImage($board)
$g.Clear([ColorTranslator]::FromHtml('#edeae5'))
$field = [SolidBrush]::new([ColorTranslator]::FromHtml('#aab1b9'))
$g.FillRectangle($field, 12, 12, 544, 337)
$linePen = [Pen]::new([ColorTranslator]::FromHtml('#818b95'))
$g.DrawLine($linePen, 12, 348, 555, 348)
$g.InterpolationMode = [InterpolationMode]::NearestNeighbor
$g.PixelOffsetMode = [PixelOffsetMode]::Half
$font = [Font]::new('Microsoft YaHei UI', 17, [FontStyle]::Regular, [GraphicsUnit]::Pixel)
$textBrush = [SolidBrush]::new([ColorTranslator]::FromHtml('#393d45'))
$format = [StringFormat]::new(); $format.Alignment = [StringAlignment]::Center
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
foreach ($item in @(@($standing,28,'站姿'), @($full,300,'受击'))) {
    $left = $item[1]
    $g.DrawImage($item[0], [Rectangle]::new($left,12,240,336), 0,0,$width,$height, [GraphicsUnit]::Pixel)
    $g.DrawString($item[2], $font, $textBrush, [RectangleF]::new($left,358,240,30), $format)
}
$g.Dispose()
$board.Save((Join-Path $out '站姿与受击对照.png'), [ImageFormat]::Png)
foreach ($resource in @($linePen,$field,$textBrush,$font,$format,$standing,$board,$full) + @($original.Values) + @($drawn.Values)) { $resource.Dispose() }
foreach ($name in $pieces.Keys) {
    if (!$drawn.ContainsValue($pieces[$name])) { $pieces[$name].Dispose() }
}
Write-Host "已导出 $width × $height 向右受击帧、$($paths.Count) 个图层、ORA 和同倍率对照。"
