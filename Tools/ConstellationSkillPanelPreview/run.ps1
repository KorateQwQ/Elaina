param(
    [ValidateSet('zh-Hans','en-US')][string]$Culture = 'zh-Hans',
    [switch]$LocalizationOnly,
    [switch]$FireOnly,
    [switch]$ThunderOnly,
    [switch]$SpireOnly,
    [switch]$DetailSectionsOnly,
    [switch]$IceWaterOnly,
    [switch]$MagicOnly,
    [switch]$ResolutionOnly,
    [switch]$NodeLabelsOnly,
    [switch]$RingsOnly,
    [string]$Tml = 'D:/Steam/steamapps/common/tModLoader',
    [string]$Sources = 'D:/泰拉原版贴图与代码与其他工具/tModLoader',
    [string]$SilkySources = '',
    [switch]$IconsOnly,
    [switch]$HeadersOnly,
    [switch]$RequirementsOnly,
    [switch]$ToggleOnly,
    [switch]$PolishOnly,
    [switch]$PrimaryOnly,
    [switch]$EquipPickerOnly,
    [switch]$BookOnly,
    [switch]$BookChecksOnly,
    [switch]$CameraOnly,
    [switch]$OrnamentsOnly,
    [switch]$ScrollOnly,
    [switch]$DebugToolsOnly,
    [switch]$RecallResearchOnly,
    [switch]$HealingOnly,
    [switch]$AlchemyOnly,
    [switch]$DiscoveryOnly,
    [switch]$TermsOnly,
    [switch]$ForgetOnly,
    [switch]$SkipChecks,
    [ValidateSet('Debug','Release')][string]$Configuration = 'Debug'
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
if (!(Test-Path -LiteralPath "$Sources/Terraria/UI/Chat/TextSnippet.cs")) {
    $candidate = Join-Path ([Environment]::GetFolderPath('UserProfile')) 'Downloads/tML 2025.06源码与ExampleMod/tModLoader'
    if (Test-Path -LiteralPath "$candidate/Terraria/UI/Chat/TextSnippet.cs") { $Sources = $candidate }
    else { throw 'Terraria sources not found. Pass -Sources with the tModLoader source directory.' }
}
if (!$SilkySources) { $SilkySources = "$repo/../SilkyUIFramework" }
if (!(Test-Path -LiteralPath "$SilkySources/Components/SnippetModule.cs")) {
    throw 'Place matching SilkyUIFramework source beside this mod before running the preview.'
}
$out = Join-Path $repo '.vissandbox/constellation-skill-panel'
$ui = Join-Path $repo 'ElainaModSkills/ElainaSkillUI/ConstellationSkillPanel'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$source = [IO.File]::ReadAllText((Join-Path $ui 'ConstellationSkillPanel.cs'))
$source += "`n" + [IO.File]::ReadAllText((Join-Path $ui 'ConstellationLayoutUI.cs'))
$scene = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'Scene.cs.txt'))
foreach ($name in @('UpdateButterfly','CenterOn','AdvanceCamera','MapPoint','RequestTooltip','DrawChrome','DrawZoomCapsule','DrawRuleOrnaments','DrawFilter','DrawCloseButton','CameraControl','DrawMap','DrawEdge','DrawNode','DrawDetails','DrawActionButton','DrawEquipPicker','DrawSlot','DrawLoadoutCaption','DrawLayoutHints','DrawLayoutButton','DrawDebugButton')) {
    $match = [regex]::Match($source, '(?m)^    private [^\r\n]*\b' + $name + '\(')
    if (!$match.Success) { throw "Missing drawing method: $name" }
    $start = $match.Index
    $brace = $source.IndexOf('{', $start)
    $semi = $source.IndexOf(';', $start)
    if ($source.Substring($start, $brace - $start).Contains('=>') -and $semi -lt $brace) { $end = $semi + 1 }
    else {
        $depth = 1; $end = $brace + 1
        while ($depth -gt 0) {
            if ($source[$end] -eq '{') { $depth++ }
            if ($source[$end] -eq '}') { $depth-- }
            $end++
        }
    }
    $scene += "`n" + $source.Substring($start, $end - $start)
}
$scene += "`n}"
[IO.File]::WriteAllText((Join-Path $out 'Scene.cs'), $scene)
foreach ($name in @('Program','Stubs','Checks','IconChecks','TogglePreview','PolishPreview','PrimaryButtonPreview','BookPreview','OrnamentPreview','ScrollPreview','DiscoveryChecks')) {
    [IO.File]::WriteAllText((Join-Path $out "$name.cs"), [IO.File]::ReadAllText((Join-Path $PSScriptRoot "$name.cs.txt")))
}
# Exercise KL's actual default, upgrade guard and Skill accessor instead of duplicating their rules in a stub.
$modSkillSource = [IO.File]::ReadAllText((Join-Path $repo '../KL/SkillSystem/ModSkill.cs'))
$skillSource = [IO.File]::ReadAllText((Join-Path $repo '../KL/SkillSystem/Skill.cs'))
$playerSource = [IO.File]::ReadAllText((Join-Path $repo '../KL/SkillSystem/KLSkillModPlayer.cs'))
$stateSource = [IO.File]::ReadAllText((Join-Path $repo 'System/ElainaStatePlayer.cs'))
$skillPlayerSource = [IO.File]::ReadAllText((Join-Path $repo 'ElainaModSkills/ElainaSkillModPlayer.cs'))
$fireSkillSource = [IO.File]::ReadAllText("$repo/ElainaModSkills/Skills/Fire/FireLaserSkill.cs")
$spireSource = [IO.File]::ReadAllText("$repo/ElainaModSkills/Skills/Ice/WinterSpireSkill.cs")
$members = @{
    '// LIVE_SPIRE_VALUES' = ([regex]::Matches($spireSource, '(?m)^    (internal static double CrushRatio|internal static int (CrushDamage|CrushCooldown)|public override int MaxLevel)[^\r\n]+').Value -join "`n")
    '// LIVE_PAGE_VALUES' = ([regex]::Matches([IO.File]::ReadAllText("$repo/ElainaModSkills/Skills/AshenWitch/NextPageSkill.cs"), '(?m)^    internal static (int MagicPerSpell|int MaximumBonus|float RestoreMissingPercent)[^\r\n]+').Value -join "`n")
    '// LIVE_FIRE_DAMAGE_PREVIEW' = [regex]::Match($fireSkillSource, '(?ms)^    public override \(string Label, string Current, string Next, string Unit\)\[\] GetConstellationUpgradePreview\(int nextLevel\)\s*\{.*?^    \}').Value
    '// LIVE_FIRE_COOLDOWN' = [regex]::Match($fireSkillSource, '(?m)^    public const float SkillCooldown = [^\r\n]+').Value
    '// LIVE_FIRE_INTERVAL' = [regex]::Match($fireSkillSource, '(?m)^    private static int IntervalFrames\([^\r\n]+').Value
    '// LIVE_FIRE_DESCRIPTION' = [regex]::Match($fireSkillSource, '(?ms)^    protected override object\[\] SkillDescriptionArgs\s*\{.*?^    \}').Value
    '// LIVE_FIRE_CHARGE' = [regex]::Match([IO.File]::ReadAllText("$repo/ElainaModSkills/Skills/Fire/FireLaser.cs"), '(?m)^    internal static int ChargeTicks => [^\r\n]+').Value
    '// LIVE_MAX_LEVEL' = [regex]::Match($modSkillSource, '(?m)^    public virtual int MaxLevel =>[^\r\n]+').Value
    '// LIVE_TRY_LEVEL_UP' = [regex]::Match($modSkillSource, '(?s)    public virtual void TryLevelUp\(\)\s*\{.*?\n    \}').Value
    '// LIVE_SKILL_MAX_LEVEL' = [regex]::Match($skillSource, '(?m)^    public int MaxLevel =>[^\r\n]+').Value
    '// LIVE_IN_CD' = [regex]::Match($skillSource, '(?m)^    public bool InCD =>[^\r\n]+').Value
    '// LIVE_UNEQUIP_LOCK' = [regex]::Match($skillPlayerSource, '(?m)^    public static bool IsUnequipLocked\(Skill skill\) =>[^\r\n]+').Value
    '// LIVE_UNLOCK_SKILL' = [regex]::Match($playerSource, '(?s)    public virtual void UnlockSkill\(Skill skill\)\s*\{.*?\n    \}').Value
    '// LIVE_NORMALIZE_LEVEL' = [regex]::Match($stateSource, '(?s)    private void NormalizeLevel\(\)\s*\{.*?\n    \}').Value
    '// LIVE_GRANT_LEVEL_STUDY_POINTS' = [regex]::Match($stateSource, '(?s)    private long GrantLevelStudyPoints\(int previousLevel, int reachedLevel\)\s*\{.*?\n    \}').Value
    '// LIVE_DEBUG_MAX_LEVEL' = [regex]::Match($stateSource, '(?s)    public bool DebugMaxLevel\(\)\s*\{.*?\n    \}').Value
}
$stubs = [IO.File]::ReadAllText((Join-Path $out 'Stubs.cs'))
foreach ($marker in $members.Keys) {
    if (!$members[$marker]) { throw "Missing KL member: $marker" }
    $stubs = $stubs.Replace($marker, $members[$marker])
}
[IO.File]::WriteAllText((Join-Path $out 'Stubs.cs'), $stubs)
$project = [xml]'<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><LangVersion>latest</LangVersion><ImplicitUsings>enable</ImplicitUsings><EnableDefaultCompileItems>false</EnableDefaultCompileItems><NoWarn>0436</NoWarn></PropertyGroup><ItemGroup /></Project>'
$items = $project.SelectSingleNode('/Project/ItemGroup')
function Add-Item([string]$kind, [string]$path) {
    $node = $project.CreateElement($kind)
    $node.SetAttribute('Include', $path)
    [void]$items.AppendChild($node)
    return $node
}
$null = Add-Item 'Compile' "$repo/Localization/UIText.cs"
$null = Add-Item 'Compile' "$repo/Localization/SkillValueText.cs"
$null = Add-Item 'Compile' "$repo/Localization/MagicPowerStyle.cs"
$null = Add-Item 'Compile' "$repo/Tools/LocalizationChecks/PreviewLocalization.cs.txt"
$null = Add-Item 'Compile' "$PSScriptRoot/RingPreview.cs.txt"
$null = Add-Item 'Reference' "$Tml/Libraries/hjson/3.0.0/lib/netstandard1.3/Hjson.dll"
foreach ($name in @('FNA','ReLogic')) { $null = Add-Item 'Reference' "$Tml/Libraries/$name/1.0.0/$name.dll" }
foreach ($name in @('Program','Stubs','Checks','IconChecks','TogglePreview','PolishPreview','PrimaryButtonPreview','BookPreview','OrnamentPreview','ScrollPreview','DiscoveryChecks','Scene')) { $null = Add-Item 'Compile' "$out/$name.cs" }
$null = Add-Item 'Compile' "$repo/System/UI/ElasticScrollMotion.cs"
$null = Add-Item 'Compile' "$repo/System/UI/ScrollHint.cs"
foreach ($name in @('ConstellationButterflyMotion','ConstellationUIClock','ConstellationBookMotion','ConstellationBookRenderer','ConstellationDenyShake')) { $null = Add-Item 'Compile' "$ui/$name.cs" }
foreach ($name in @('ConstellationState','ConstellationDrawing','ConstellationDetail','ConstellationRichText','ConstellationRequirements','ConstellationToggleAnimation','ConstellationPolishMotion','ConstellationLayout','ConstellationNodeStars','ConstellationNodeEffects','ConstellationSky','SkillIconVariants','ConstellationDiscovery','LevelUpToast')) { $null = Add-Item 'Compile' "$ui/$name.cs" }
$null = Add-Item 'Compile' "$repo/ElainaModSkills/ElainaSkill.Constellation.cs"
$null = Add-Item 'Compile' "$repo/ElainaModSkills/Skills/Heal/HealSkill.Values.cs"
$null = Add-Item 'Compile' "$repo/ElainaModSkills/Skills/Alchemy/AlchemySkill.Values.cs"
$null = Add-Item 'Compile' "$repo/ElainaModAlchemy/Gameplay/AlchemyEfficiency.cs"
$null = Add-Item 'Compile' "$repo/ElainaModSkills/SkillHitBalance.cs"
$null = Add-Item 'Compile' "$repo/ElainaModSkills/Skills/Lightning/ThunderRules.cs"
$null = Add-Item 'Compile' "$repo/../KL/DamageSystem/ElementalStatusRules.Balance.cs"
$null = Add-Item 'Compile' "$repo/ElainaModSkills/SkillBalanceConfig.cs"
$null = Add-Item 'Compile' "$repo/../KL/Utils/KLDpsHelper.cs"
$null = Add-Item 'Compile' "$repo/ElainaModSkills/SkillStageGate.cs"
$null = Add-Item 'Compile' "$repo/ElainaModSkills/SkillForgetting.cs"
$null = Add-Item 'Compile' "$repo/ElainaModSkills/CombatSkillProgression.cs"
$null = Add-Item 'Compile' "$repo/System/Experience/ExperienceRules.cs"
$null = Add-Item 'Compile' "$repo/ElainaModSkills/Skills/Recall/RecallSkill.Research.cs"
$null = Add-Item 'Compile' "$repo/ElainaModSkills/Skills/Recall/RecallDiscoveryPlayer.cs"
$null = Add-Item 'Compile' "$PSScriptRoot/RecallResearchChecks.cs.txt"
foreach ($name in @('SnippetModule','SnippetLine','SnippetToken')) { $null = Add-Item 'Compile' "$SilkySources/Components/$name.cs" }
$null = Add-Item 'Compile' "$SilkySources/Helper/TextSnippetHelper.cs"
foreach ($name in @('KLTextureSnippet','KLTextureTagHandler','KLTerms')) { $null = Add-Item 'Compile' "$repo/../KL/Drawing/Snippets/$name.cs" }
$null = Add-Item 'Compile' "$repo/ElainaModSkills/UICore/UIBatch.cs"
$null = Add-Item 'Compile' "$repo/ElainaModSkills/UICore/UIRasterShapes.cs"
$null = Add-Item 'Compile' "$repo/ElainaModSkills/UICore/UIRasterFont.cs"
$null = Add-Item 'Compile' "$ui/ConstellationFont.cs"
$null = Add-Item 'Compile' "$ui/ConstellationEquipPicker.cs"
$null = Add-Item 'Compile' "$repo/../KL/SkillSystem/SkillUnlockCondition.cs"
$null = Add-Item 'Compile' "$repo/../KL/SkillSystem/SilkyUI/SkillUIInfoAttribute.cs"
foreach ($name in @('TextSnippet','ITagHandler')) { $null = Add-Item 'Compile' "$Sources/Terraria/UI/Chat/$name.cs" }
foreach ($name in @('PlainTagHandler','ColorTagHandler')) { $null = Add-Item 'Compile' "$Sources/Terraria/GameContent/UI/Chat/$name.cs" }
$native = Add-Item 'None' "$Tml/Libraries/Native/Windows/*.dll"
$native.SetAttribute('Link', '%(Filename)%(Extension)')
$native.SetAttribute('CopyToOutputDirectory', 'PreserveNewest')
$project.Save((Join-Path $out 'Preview.csproj'))
$previewArgs = @($repo, (Join-Path $Tml '../Terraria/Content'), $Culture, "--tml=$Tml")
if ($LocalizationOnly) { $previewArgs += '--localization-only' }
if ($FireOnly) { $previewArgs += '--fire-only' }
if ($ThunderOnly) { $previewArgs += '--thunder-only' }
if ($SpireOnly) { $previewArgs += '--spire-only' }
if ($MagicOnly) { $previewArgs += '--magic-only' }
if ($DetailSectionsOnly) { $previewArgs += '--detail-sections-only' }
if ($IceWaterOnly) { $previewArgs += '--ice-water-only' }
if ($ResolutionOnly) { $previewArgs += '--resolution-only' }
if ($NodeLabelsOnly) { $previewArgs += '--node-labels-only' }
if ($RingsOnly) { $previewArgs += '--rings-only' }
if ($IconsOnly) { $previewArgs += '--icons-only' }
if ($HeadersOnly) { $previewArgs += '--headers-only' }
if ($RequirementsOnly) { $previewArgs += '--requirements-only' }
if ($ToggleOnly) { $previewArgs += '--toggle-only' }
if ($PolishOnly) { $previewArgs += '--polish-only' }
if ($PrimaryOnly) { $previewArgs += '--primary-only' }
if ($EquipPickerOnly) { $previewArgs += '--equip-picker-only' }
if ($BookOnly) { $previewArgs += '--book-only' }
if ($BookChecksOnly) { $previewArgs += '--book-checks-only' }
if ($CameraOnly) { $previewArgs += '--camera-only' }
if ($OrnamentsOnly) { $previewArgs += '--ornaments-only' }
if ($ScrollOnly) { $previewArgs += '--scroll-only' }
if ($DebugToolsOnly) { $previewArgs += '--debug-tools-only' }
if ($RecallResearchOnly) { $previewArgs += '--recall-research-only' }
if ($HealingOnly) { $previewArgs += '--healing-only' }
if ($AlchemyOnly) { $previewArgs += '--alchemy-only' }
if ($DiscoveryOnly) { $previewArgs += '--discovery-only' }
if ($TermsOnly) { $previewArgs += '--terms-only' }
if ($ForgetOnly) { $previewArgs += '--forget-only' }
if ($SkipChecks) { $previewArgs += '--skip-checks' }
dotnet run --project (Join-Path $out 'Preview.csproj') --configuration $Configuration -- @previewArgs
if ($LASTEXITCODE -ne 0) { throw 'Constellation checks or FNA rendering failed.' }
