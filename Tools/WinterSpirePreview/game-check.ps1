param([string]$Tml = 'D:/Steam/steamapps/common/tModLoader')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../..").Path
$out = "$root/.vissandbox/winter-spire/fna"
New-Item -ItemType Directory -Force $out | Out-Null
Copy-Item -LiteralPath "$PSScriptRoot/GameCheck.cs.txt" -Destination "$out/Program.cs" -Force
@"
<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup>
<Compile Include="$root/ElainaModSkills/Skills/Ice/SpireRenderer.cs" />
<Reference Include="FNA" HintPath="$Tml/Libraries/FNA/1.0.0/FNA.dll"/>
<None Include="$Tml/Libraries/Native/Windows/*.dll" Link="%(Filename)%(Extension)" CopyToOutputDirectory="PreserveNewest"/>
</ItemGroup></Project>
"@ | Set-Content -Encoding utf8 "$out/Preview.csproj"
dotnet run --project "$out/Preview.csproj" -c Release -- $root $out
if ($LASTEXITCODE) { throw 'Winter Spire checks failed.' }
