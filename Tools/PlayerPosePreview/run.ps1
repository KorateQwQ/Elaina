param(
    [string]$Tml = 'D:/Steam/steamapps/common/tModLoader',
    [string]$ImproveGame = (Join-Path $PSScriptRoot '../../../ImproveGame'),
    [switch]$SwimsuitSeat,
    [switch]$Swimsuit,
    [switch]$Syaro,
    [switch]$Death,
    [switch]$Dissolve
)
$ErrorActionPreference = 'Stop'
if ($Dissolve) { $Death = $true }
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$output = Join-Path $repo '.vissandbox/player-pose-preview'
if ($SwimsuitSeat) { $output = Join-Path $repo '.vissandbox/swimsuit-seat-preview' }
if ($Swimsuit) { $output = Join-Path $repo '.vissandbox/swimsuit-game-preview' }
if ($Syaro) { $output = Join-Path $repo '.vissandbox/syaro-game-preview' }
if ($Death) {
    if ($Swimsuit -or $SwimsuitSeat -or $Syaro) { throw '-Death 单独运行。' }
    $output = Join-Path $repo '.vissandbox/death-pose-preview'
    python -B -X utf8 (Join-Path $PSScriptRoot 'bake_death.py') --check
    if ($LASTEXITCODE -ne 0) { throw '死亡动作正式资源与定稿不一致。' }
}
New-Item -ItemType Directory -Force -Path $output | Out-Null
$project = [xml]'<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><LangVersion>latest</LangVersion><ImplicitUsings>enable</ImplicitUsings><EnableDefaultCompileItems>false</EnableDefaultCompileItems></PropertyGroup><ItemGroup /></Project>'
$items = $project.SelectSingleNode('/Project/ItemGroup')
function Add-Item([string]$kind, [string]$path) {
    $node = $project.CreateElement($kind); $node.SetAttribute('Include', $path)
    [void]$items.AppendChild($node); return $node
}
$null = Add-Item Reference "$Tml/tModLoader.dll"
$reference = Add-Item Reference "$Tml/Libraries/**/*.dll"
$reference.SetAttribute('Exclude', "$Tml/Libraries/Native/**;$Tml/Libraries/**/runtime*/**;$Tml/Libraries/**/*.resources.dll;$Tml/Libraries/tModCodeAssist/**")
foreach ($relative in @('System/ElainaDrawAlignment.cs','System/ElainaAppearanceSystem.cs','System/SleepLayer.cs','Items/Armors/新版身体/ElainaNewBodyLayer.cs','Items/accessories/ElainaHatLayer.cs','ElainaModAlchemy/UI/AlchemyBrewAnimation.cs','ElainaModAlchemy/Gameplay/AlchemyBrewSession.cs')) {
    $null = Add-Item Compile "$repo/$relative"
}
$null = Add-Item Compile "$PSScriptRoot/Host.cs.txt"
$null = Add-Item Compile "$repo/System/ElainaRunningPose.cs"
$null = Add-Item Compile "$repo/System/ElainaOutfitPlayer.cs"
$null = Add-Item Compile "$repo/System/ElainaDeathPose.cs"
$null = Add-Item Compile "$repo/System/DeathDissolve*.cs"
foreach ($name in @('FireButterflyDrawing', 'FireButterflyTuning', 'ButterflySettings')) {
    $null = Add-Item Compile "$repo/ElainaModSkills/Skills/Fire/$name.cs"
}
$null = Add-Item Compile "$repo/../KL/Configs/DeathPoseConfig.cs"
$null = Add-Item Compile "$repo/../KL/Drawing/PlayerPoses/*.cs"
$null = Add-Item Compile "$repo/Items/Armors/SyaroTestCostume.cs"
$null = Add-Item Compile "$repo/Items/Armors/ElainaSwimsuit.cs"
$null = Add-Item Compile "$repo/ElainaActions/ArmDrawingFixer.cs"
$null = Add-Item Compile "$PSScriptRoot/RunningAttackChecks.cs.txt"
$null = Add-Item Compile "$repo/ElainaModAlchemy/Gameplay/AlchemyEfficiency.cs"
$null = Add-Item Compile "$PSScriptRoot/Preview.cs.txt"
$null = Add-Item Compile "$PSScriptRoot/AppearanceChecks.cs.txt"
$null = Add-Item Compile "$PSScriptRoot/SleepPortraitChecks.cs.txt"
$null = Add-Item Compile "$PSScriptRoot/ImproveGameChecks.cs.txt"
if ($Death) {
    $define = $project.CreateElement('DefineConstants')
    $define.InnerText = 'DEATH_GAME'
    [void]$project.Project.PropertyGroup.AppendChild($define)
    $null = Add-Item Compile "$PSScriptRoot/DeathPoseChecks.cs.txt"
}
if ($Swimsuit -or $SwimsuitSeat -or $Syaro) {
    $art = Join-Path $PSScriptRoot '最终成品/伊蕾娜（泳装）/制作/坐姿/build.py'
    $define = $project.CreateElement('DefineConstants')
    if ($Swimsuit -or $Syaro) {
        $bake = if ($Syaro) { 'bake_syaro.py' } else { 'bake_swimsuit.py' }
        python -X utf8 (Join-Path $PSScriptRoot $bake) --check
        if ($LASTEXITCODE -ne 0) { throw '时装正式资源与定稿不一致。' }
        $define.InnerText = if ($Syaro) { 'SYARO_GAME' } else { 'SWIMSUIT_GAME' }
        $null = Add-Item Compile "$PSScriptRoot/OutfitGameChecks.cs.txt"
    } else {
        python -X utf8 $art --preview-dir $output
        if ($LASTEXITCODE -ne 0) { throw '泳装坐姿分层导出失败。' }
        $define.InnerText = 'SWIMSUIT_SEAT'
    }
    [void]$project.Project.PropertyGroup.AppendChild($define)
    $null = Add-Item Compile "$PSScriptRoot/SwimsuitSeatChecks.cs.txt"
    # 仅隔离飞行逻辑和 Buff 注册。安装版本的 Mount.Draw 读取正式坐骑定义设置的 MountData。
    $source = Get-Content -LiteralPath (Join-Path $repo 'Mounts/扫帚.cs') -Raw -Encoding utf8
    $defaults = [regex]::Match($source, '(?ms)^    public override void SetStaticDefaults\(\).*?^    \}')
    if (-not $defaults.Success) { throw '找不到扫帚的 SetStaticDefaults。' }
    $fixture = @"
using Microsoft.Xna.Framework.Graphics;
sealed class 扫帚buff : ModBuff { }
sealed class SeatPreviewBroom {
    public Mount.MountData MountData { get; } = new();
    $($defaults.Value.Replace('public override void', 'public void'))
}
"@
    $broomPath = Join-Path $output 'SeatPreviewBroom.cs'
    Set-Content -LiteralPath $broomPath -Value $fixture -Encoding utf8
    $null = Add-Item Compile $broomPath
}
# Refresh the actual foreign hook on every run; only its config singleton is a fixture.
$compatSource = Join-Path $ImproveGame 'Content/Functions/MinorPatches.cs'
$compatText = Get-Content -LiteralPath $compatSource -Raw
$compatMatch = [regex]::Match($compatText, '(?s)    private class TranslucentInvisPotion : ModPlayer.*?(?=    private class NoPylonRestrictions)')
if (-not $compatMatch.Success) { throw "Cannot extract ImproveGame's invisibility hook from $compatSource" }
$compatClass = $compatMatch.Value.Replace('private class TranslucentInvisPotion', 'public class TranslucentInvisPotion')
$compatFixture = @"
using Terraria;
using Terraria.DataStructures;
using Terraria.Graphics;
using Terraria.Graphics.Renderers;
using Terraria.ModLoader;
namespace ImproveGameFixture;
public sealed class UIConfigs
{
    public static UIConfigs Instance { get; } = new();
    public float InvisibleTransparency = 0.5f;
}
$compatClass
"@
$compatPath = Join-Path $output 'ImproveGameFixture.cs'
Set-Content -LiteralPath $compatPath -Value $compatFixture -Encoding utf8
$null = Add-Item Compile $compatPath
$native = Add-Item None "$Tml/Libraries/Native/Windows/*.dll"
$native.SetAttribute('Link', '%(Filename)%(Extension)'); $native.SetAttribute('CopyToOutputDirectory', 'PreserveNewest')
$path = Join-Path $output 'Preview.csproj'; $project.Save($path)
dotnet run --project $path --configuration Release --verbosity quiet -- $repo $output $Tml |
    Tee-Object -FilePath (Join-Path $output 'checks.log')
if ($LASTEXITCODE -ne 0) { throw 'Player pose preview failed.' }
if ($Death) {
    python -B -X utf8 (Join-Path $PSScriptRoot 'dissolve_review.py') $output
    if ($LASTEXITCODE -ne 0) { throw '化蝶对照动图合成失败。' }
}
if ($Death -and !$Dissolve) {
    python -B -X utf8 (Join-Path $PSScriptRoot 'death_review.py') $output
    if ($LASTEXITCODE -ne 0) { throw '死亡动作对照图合成失败。' }
}
if ($SwimsuitSeat -and !$Swimsuit -and !$Syaro) {
    python -X utf8 $art --label-review (Join-Path $output 'swimsuit-seat.png')
    if ($LASTEXITCODE -ne 0) { throw '坐姿对照图导出失败。' }
}
