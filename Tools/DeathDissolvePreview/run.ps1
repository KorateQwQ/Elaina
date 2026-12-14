param([string]$Tml = 'D:/Steam/steamapps/common/tModLoader', [switch]$Check)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$work = Join-Path $root '.vissandbox/death-dissolve-preview'
New-Item -ItemType Directory -Force -Path $work | Out-Null
$project = Join-Path $work 'Capture.csproj'
@'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net8.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>
    <Fire>$(Root)/ElainaModSkills/Skills/Fire</Fire>
  </PropertyGroup>
  <ItemGroup>
    <Reference Include="$(Tml)/tModLoader.dll" />
    <Reference Include="$(Tml)/Libraries/**/*.dll" Exclude="$(Tml)/Libraries/Native/**;$(Tml)/Libraries/**/runtime*/**;$(Tml)/Libraries/**/*.resources.dll;$(Tml)/Libraries/tModCodeAssist/**" />
    <None Include="$(Tml)/Libraries/Native/Windows/*.dll" Link="%(Filename)%(Extension)" CopyToOutputDirectory="PreserveNewest" />
    <Compile Include="$(Root)/Tools/DeathDissolvePreview/Capture.cs.txt" />
    <Compile Include="$(Root)/../KL/Drawing/PlayerPoses/PlayerDeathPose.cs;$(Root)/../KL/Configs/DeathPoseConfig.cs" />
    <FrameworkReference Include="Microsoft.AspNetCore.App" />
    <Compile Include="$(Root)/Tools/FireTornadoLookPreview/Live.cs.txt" />
    <Compile Include="$(Fire)/FireButterflyDrawing.cs;$(Fire)/FireButterflyTuning.cs;$(Fire)/ButterflySettings.cs;$(Fire)/FireTornadoButterfly.cs;$(Fire)/FireTornadoSparks.cs" />
  </ItemGroup>
</Project>
'@ | Set-Content -LiteralPath $project -Encoding utf8
dotnet run --project $project --configuration Release "-p:Root=$root" "-p:Tml=$Tml" -- $root $work
if ($LASTEXITCODE -ne 0) { throw '死亡姿势导出失败。' }
$actual = Join-Path $work 'assets.js'
$saved = Join-Path $PSScriptRoot 'assets.js'
if ($Check) {
    if ((Get-Content -LiteralPath $actual -Raw) -cne (Get-Content -LiteralPath $saved -Raw)) {
        throw '死亡动作或蝶翼已变更，请去掉 -Check 重新导出。'
    }
} else {
    Copy-Item -LiteralPath $actual -Destination $saved
}
