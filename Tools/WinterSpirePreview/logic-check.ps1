param([string]$Tml='D:/Steam/steamapps/common/tModLoader')
$ErrorActionPreference='Stop'
$repo=(Resolve-Path "$PSScriptRoot/../..").Path
$out="$repo/.vissandbox/winter-spire/logic"
New-Item -ItemType Directory -Force $out | Out-Null
dotnet build "$repo/伊蕾娜.csproj" -p:BuildMod=false -p:TargetFramework=net8.0 -p:TargetFrameworks=net8.0 --no-restore -v:q -clp:ErrorsOnly
if ($LASTEXITCODE) { throw 'Compile failed' }
@"
<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup>
<Reference Include="$Tml/tModLoader.dll"/>
<Reference Include="$repo/../KL/bin/Debug/net8.0/KL.dll"/>
<Reference Include="$repo/bin/Debug/net8.0/伊蕾娜.dll"/>
<Reference Include="$repo/../SilkyUIFramework/bin/Debug/net8.0/SilkyUIFramework.dll"/>
<Reference Include="$Tml/Libraries/**/*.dll" Exclude="$Tml/Libraries/Native/**;$Tml/Libraries/**/runtime*/**;$Tml/Libraries/**/*.resources.dll;$Tml/Libraries/tModCodeAssist/**"/>
<Compile Include="$PSScriptRoot/LogicCheck.cs.txt" Link="LogicCheck.cs"/>
</ItemGroup></Project>
"@ | Set-Content -Encoding utf8 "$out/Checks.csproj"
dotnet run --project "$out/Checks.csproj" -c Release -v:q -- $repo *> "$out/logic.log"
Get-Content "$out/logic.log" -Tail 18
if ($LASTEXITCODE) { throw 'Logic checks failed' }
