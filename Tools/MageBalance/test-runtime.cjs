'use strict';
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {spawnSync} = require('node:child_process');

const root = path.resolve(__dirname, '../..');
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const ctx = {module:{exports:{}}};
vm.runInNewContext(html.match(/<script id="balance-engine">([\s\S]*?)<\/script>/)[1], ctx);
const B = ctx.module.exports;
// The HTML contains an offline snapshot; runtime checks must use the current KL source.
const curveRead=spawnSync('python',['-c','import json,server; print(json.dumps(server.read_dps_curve()["values"]))'],{cwd:__dirname,encoding:'utf8'});
assert.equal(curveRead.status,0,curveRead.stderr);
B.setDpsCurve(JSON.parse(curveRead.stdout));
function fixture(s) {
 const phaseSize = s.progression.phaseSize;
 const expected = [...s.basicAttacks,...s.skills].flatMap(row => B.progressionNodes(B.growthSource(s,row),phaseSize).slice(0,20).map((characterLevel,i) => {
  const r = B.progressionBudget(s,row,characterLevel);
  return {id:row.id,skillLevel:i+1,characterLevel,dps:r.dps,total:r.total,hit:r.integerHit,manaCost:row.cost,cooldown:row.interval??row.cd};
 }));
 return {json:JSON.stringify({schema:'elaina-mage-balance-v2',configuration:s}),expected};
}
const cases = [1,2,5,7,20].map(phaseSize => {
 const s = B.defaults();
 s.progression.phaseSize = phaseSize;
 delete s.skills[0].energyCost; // Old v2 payload without the optional energy fields.
 delete s.skills[0].energyBudget;
 s.basicAttacks.push({...B.newBasic('IceConeSkill','Ice'),unlockStageCap:10,unlockLevel:6,levelsPerPhase:2,ratio:1.1,interval:.5,shots:3});
 s.basicAttacks.push({...B.newBasic('DenseSkill','Dense'),unlockStageCap:3,unlockLevel:10,levelsPerPhase:10});
 return fixture(s);
});
// Non-default pricing: occupancy compensation on, plus a non-monotonic curve that starts after Lv1 and ends before the table does.
cases.push((()=>{
 const s = B.defaults();
 s.occupyRatio = .75;
 s.basicAttacks.push({...B.newBasic('IceConeSkill','Ice'),unlockStageCap:10,unlockLevel:6,levelsPerPhase:2,ratio:1.1,ratioCurve:[[3,1.2],[17,.5],[40,.9]],interval:.5,shots:3});
 return fixture(s);
})());
cases.push(fixture(JSON.parse(fs.readFileSync(path.join(root,'ElainaModSkills/Data/SkillBalance.json'),'utf8').replace(/^\uFEFF/, '')).configuration));
// Active coefficient curves: K curves may exceed 5, ratio curves replace the DPS ratio over CD + cast.
cases.push((()=>{
 const s = B.defaults();
 s.skills[0].ratioCurve = [[1,.5],[30,150],[60,40]];
 Object.assign(s.skills[1],{ratio:.3,ratioCurve:[[5,.1],[40,1.5]]});
 return fixture(s);
})());
// Explicit-ratio actives price over CD + cast, so ratio stays the DPS over the full cycle; C# is pinned to this via the fixtures.
{
 const s = B.defaults(), row = {...s.skills.find(r => r.id === 'WaterBallSkill'), energyBudget:0, ratio:.2, cd:10, cast:1}, b = B.progressionBudget(s,row,30);
 assert.ok(Math.abs(b.total - b.baseline*.2*11) < 1e-9 && Math.abs(b.dps - b.baseline*.2) < 1e-9, 'Explicit-ratio active must price over cd + cast');
}

const parent = fs.readFileSync(path.join(root,'ElainaModSkills/ElainaSkill.cs'),'utf8');
assert.match(parent,/public override int MaxLevel => GetConfiguredMaxLevel\(\)/);
assert.match(parent,/GetPlayerDamage\(Player, BalanceId, skillLevel \?\? Math.Max\(1, Level\)/);
assert.match(parent,/TryGetPlayerBalance\(Player, BalanceId, skillLevel \?\? Math.Max\(1, Level\)/);
assert.doesNotMatch(fs.readFileSync(path.join(root,'ElainaModSkills/Skills/MagicMissile/MagicMissileSkill.cs'),'utf8'),/override int MaxLevel/);
console.log('PASS skill instances inherit the configured cap and forward their actual learned level');

// Mixed fixed/phase growth: cover delayed unlocks, independent intervals and endpoint caps.
for(const interval of [1,7,10,1000]){
 const s=B.defaults();s.progression.phaseSize=7;
 Object.assign(s.basicAttacks[0],{growthMode:'interval',levelInterval:interval,unlockLevel:6,unlockStageCap:42});
 Object.assign(s.skills[0],{growthMode:'interval',levelInterval:interval,unlockLevel:1});
 cases.push(fixture(s));
}
for(const growthMode of ['phase','interval'])for(const maxLevel of [0,1,8,1000]){
 const s=B.defaults();
 Object.assign(s.basicAttacks[0],{growthMode,maxLevel,unlockLevel:6,unlockStageCap:10});
 Object.assign(s.skills[0],{growthMode,maxLevel});
 cases.push(fixture(s));
}
// Independent growth origins must remain identical across the editor and game.
for(const growthMode of ['phase','interval'])for(const growthStartLevel of [1,7,1000]){
 const s=B.defaults();
 Object.assign(s.basicAttacks[0],{growthMode,growthStartLevel,unlockLevel:61,unlockStageCap:65});
 Object.assign(s.skills[0],{growthMode,growthStartLevel,unlockLevel:55,unlockStageCap:60});
 cases.push(fixture(s));
}
const scratch = fs.mkdtempSync(path.join(os.tmpdir(),'mage-balance-runtime-'));
function xml(value) {return value.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;');}
try {
 const sources = ['ElainaModSkills/SkillBalanceConfig.cs','ElainaModSkills/SkillBalanceSystem.cs','../KL/Utils/KLDpsHelper.cs'];
 fs.writeFileSync(path.join(scratch,'Checks.csproj'),`<Project Sdk="Microsoft.NET.Sdk">
 <PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><LangVersion>latest</LangVersion></PropertyGroup>
 <ItemGroup>${sources.map(file=>`<Compile Include="${xml(path.resolve(root,file))}" Link="${path.basename(file)}" />`).join('')}</ItemGroup>
</Project>`);
 fs.writeFileSync(path.join(scratch,'fixtures.json'),JSON.stringify(cases));
 fs.writeFileSync(path.join(scratch,'Program.cs'),String.raw`
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using KL.Utils;
using Terraria;
using Terraria.ModLoader;
using 伊蕾娜.ElainaModSkills;

var fixtures = JsonDocument.Parse(File.ReadAllText(args[0])).RootElement;
Mod.Json = fixtures[0].GetProperty("json").GetString();
new SkillBalanceSystem().Load();
var store = (SkillBalanceFileStore)typeof(SkillBalanceSystem).GetField("store", BindingFlags.Static | BindingFlags.NonPublic).GetValue(null);
int passed = 0;
void Check(bool condition, string message) {if (!condition) throw new Exception(message);}
bool Rejects(string json)
{
    var validation = System.Threading.Tasks.Task.Run(() => store.Apply(json));
    return validation.ContinueWith(t => t.IsFaulted && t.Exception.GetBaseException() is FormatException or JsonException or KeyNotFoundException or InvalidOperationException or ArgumentException).GetAwaiter().GetResult();
}
void Near(double a, double b) => Check(Math.Abs(a-b) < 1e-5 * Math.Max(1, Math.Abs(b)), $"{a} != {b}");
void Test(string name, Action body) {body(); passed++; Console.WriteLine("PASS " + name);}
foreach (var fixture in fixtures.EnumerateArray())
{
    string json = fixture.GetProperty("json").GetString();
    store.Apply(json);
    var config = SkillBalanceSystem.Current;
    Test($"C# matches HTML skill nodes, caps, DPS and per-hit damage (phase {config.CharacterPhaseSize})", () =>
    {
        foreach (var row in fixture.GetProperty("expected").EnumerateArray())
        {
            string id = row.GetProperty("id").GetString();
            int level = row.GetProperty("skillLevel").GetInt32(), node = row.GetProperty("characterLevel").GetInt32();
            var entry = config.Skills[id];
            Near(entry.ManaCost, row.GetProperty("manaCost").GetDouble());
            Near(entry.BaseCooldown, row.GetProperty("cooldown").GetDouble());
            Check(config.GetSkillCharacterLevel(entry, level) == node, "Incorrect mapped character level");
            Check(config.GetSkillLevelCap(entry, node) == level, "Incorrect cap at upgrade gate");
            Check(config.GetSkillLevelCap(entry, node-1) == level-1, "Cap advanced before gate");
            Near(SkillBalanceSystem.GetBaseDps(level, id), row.GetProperty("dps").GetDouble());
            Near(config.GetSkillDamage(KLDpsHelper.GetLevelDps(node), entry, node), row.GetProperty("total").GetDouble());
            int hit = SkillBalanceSystem.GetBaseDamage(level, id), expectedHit = row.GetProperty("hit").GetInt32();
            Check(hit == expectedHit, $"Incorrect per-hit rounding: {id} Lv{level} node{node}, got {hit}, expected {expectedHit}; baseline={KLDpsHelper.GetLevelDps(node)} total={config.GetSkillDamage(KLDpsHelper.GetLevelDps(node), entry, node):R}");
        }
    });
}
Test("Crystal-priced spells use the configured efficiency without charging crystals at every level", () =>
{
    var json = fixtures[6].GetProperty("json").GetString();
    store.Apply(json);
    var configured = JsonNode.Parse(json)["configuration"]["skills"].AsArray();
    var config = SkillBalanceSystem.Current;
    foreach (var (id, budget) in new[] { ("WaterBallSkill",1), ("FireBurstSkill",1),
        ("ShardbindSkill",1), ("FireTornadoSkill",1), ("WinterSpireSkill",1), ("prototype.Lightning",1) })
    {
        double efficiency = (double)configured.Single(r => (string)r["id"] == id)["energyEfficiency"];
        var row = config.Skills[id];
        Check(row.EnergyCost == 0 && row.EnergyBudget == budget, id + " has incorrect cost or budget");
        var legacy = row with { FixedEnergyBudget=0, EnergyCost=budget };
        foreach (int level in config.GetSkillLevelNodes(row))
        {
            double baseline = KLDpsHelper.GetLevelDps(level);
            double damage = baseline * .1 * 4 * budget * efficiency;
            Check(config.GetSkillDamage(baseline,row,level) == damage && config.GetSkillDamage(baseline,legacy,level) == damage,
                $"{id} damage changed at {level}");
            Check(config.GetSkillDps(baseline,row,level) == damage / row.BaseCooldown, $"{id} DPS changed at {level}");
        }
        double expected = 1000 * .1 * 4 * budget * efficiency;
        Near(config.GetSkillDamage(1000,row with { BaseCooldown=200, OccupySeconds=50, ManaCost=9999, DpsRatio=3 },30), expected);
        Near(config.GetSkillDamage(1000,row with { EnergyEfficiency=row.EnergyEfficiency / 2 },30), expected / 2);
    }
});
Test("Active damage scales both portions, and the paid snapshot survives equipment changes", () =>
{
    var caster = new Player { DamageMultiplier=1.2f };
    var magic = new DamageClass();
    caster.Attributes.MaxMagicPoint = 500;
    Check(SkillBalanceSystem.TryGetPlayerBalance(caster,"WaterBallSkill",5,magic,out var orb),"Missing water orb");
    Near(orb.Investment.Cost,200); Near(orb.CastDamage,orb.FixedCastDamage*1.25);
    Near(orb.FixedCastDamage,orb.BaseCastDamage*1.2);
    caster.Attributes.MaxMagicPoint = 800;
    Check(SkillBalanceSystem.TryGetPlayerBalance(caster,"WaterBallSkill",5,magic,out var next),"Missing second orb");
    Near(next.Investment.Cost,224); Near(next.CastDamage,orb.FixedCastDamage*1.4); Near(orb.Investment.Cost,200);
});
Test("Multi-shot uses the editable multiplier and its own learned level for all five shots", () =>
{
    var payload = JsonNode.Parse(fixtures[6].GetProperty("json").GetString());
    var settings = payload["configuration"]["skills"].AsArray().Single(r => (string)r["id"] == "MultiMissileSkill");
    double multiplier = (double)settings["shotMultiplier"];
    var config = SkillBalanceSystem.Current;
    var basic = config.Skills["MagicMissileSkill"];
    var multi = config.Skills["MultiMissileSkill"];
    Check(multi.BasicShotSource == basic && multi.EnergyCost == 0 && multi.HitCount == 5, "Wrong multi-shot setup");
    Check(config.GetSkillLevelNodes(multi).SequenceEqual(config.GetSkillLevelNodes(basic)), "Upgrade nodes differ");
    var caster = new Player();
    var magic = new DamageClass();
    foreach (var (bonus,flat) in new[]{(1f,0f), (1.37f,0f), (1.37f,12f)})
    {
        caster.DamageMultiplier = bonus;
        caster.FlatDamage = flat;
        for (int level = 1; level <= config.GetSkillLevelCap(basic, 90); level++)
        {
            Check(SkillBalanceSystem.TryGetPlayerBalance(caster,basic.Id,level,magic,out var one), "Missing missile");
            Check(SkillBalanceSystem.TryGetPlayerBalance(caster,multi.Id,level,magic,out var group), "Missing multi-shot");
            double shot = one.BaseCastDamage / one.HitCount * multiplier;
            Near(group.BaseCastDamage, shot * 5);
            Near(group.CastDamage / 5, one.CastDamage / one.HitCount * multiplier);
            Near(group.BaseDps, shot * 5 / multi.BaseCooldown);
            Check(group.DamagePerHit == SkillBalanceConfig.ToHitDamage(one.CastDamage / one.HitCount * multiplier), "Incorrect shot rounding");
            Check(SkillBalanceSystem.GetBaseDamage(level,multi.Id) == SkillBalanceConfig.ToHitDamage(shot), "Per-shot split changed damage");
        }
    }
    settings["shotMultiplier"] = 1.2;
    store.Apply(payload.ToJsonString());
    Check(SkillBalanceSystem.GetBaseDamage(1,multi.Id) < SkillBalanceSystem.GetBaseDamage(2,multi.Id), "Multi-shot upgrade has no effect");
    var source = payload["configuration"]["basicAttacks"].AsArray().Single(r => (string)r["id"] == basic.Id);
    source["interval"] = .6;
    source["shots"] = 3;
    source["ratioCurve"] = JsonNode.Parse("[[1,0.5],[90,1.25]]");
    source["levelsPerPhase"] = 3;
    store.Apply(payload.ToJsonString());
    var changed = SkillBalanceSystem.Current;
    var linked = changed.Skills[multi.Id];
    Check(changed.GetSkillCharacterLevel(linked,2) == changed.GetSkillCharacterLevel(changed.Skills[basic.Id],2), "Stale growth source");
    Near(changed.GetSkillDamage(100,linked,1), 100 * .5 * .6 / 3 * 1.2 * 5);
    source["id"] = "MissingSource";
    Check(Rejects(payload.ToJsonString()), "Invalid shot source accepted");
    store.Apply(fixtures[6].GetProperty("json").GetString());
});
Test("Official combat skills start at initial DPS and can buy all prior stages immediately", () =>
{
    var config = SkillBalanceSystem.Current;
    foreach (var entry in config.Skills.Values.Where(x => x.GrowthStartLevel == 1))
    {
        Check(config.GetSkillCharacterLevel(entry, 1) == 1, entry.Id + " grants unlock-stage damage");
        int cap = config.GetSkillLevelCap(entry, 65);
        Check(cap == (entry.Kind == SkillBalanceKind.BasicAttack || entry.BasicShotSource != null ? 27 : 14), entry.Id + " skipped historical levels");
        Check(config.GetSkillCharacterLevel(entry, cap) == 65, entry.Id + " cannot catch up immediately");
        var changedUnlock = entry with { UnlockLevel = 86, UnlockStageCap = 90 };
        Check(config.GetSkillLevelNodes(entry).SequenceEqual(config.GetSkillLevelNodes(changedUnlock)), "Unlock changes damage progression");
        Near(SkillBalanceSystem.GetBaseDps(1, entry.Id), config.GetSkillDps(KLDpsHelper.GetLevelDps(1), entry, 1));
    }
    var shard = config.Skills["ShardbindSkill"] with {UnlockLevel = 55, UnlockStageCap = 55};
    Check(config.GetSkillLevelCap(shard, 55) == 12, "Lv55 unlock needs eleven purchased upgrades");
    Check(config.GetSkillCharacterLevel(shard, 12) == 55, "Lv55 purchase cap wrong");
    Check(config.GetSkillLevelNodes(config.Skills["AlchemySkill"],40).SequenceEqual(new[]{6,10,15,20,25,30,35,40}), "Utility progression changed");
});
store.Apply(fixtures[2].GetProperty("json").GetString());
var current = SkillBalanceSystem.Current;
var missile = current.Skills["MagicMissileSkill"];
var ice = current.Skills["IceConeSkill"];
var player = new Player();
var damageClass = new DamageClass();
Test("Fixed intervals use unlock plus N times interval independently of phase settings", () =>
{
    var fixedSkill = missile with {GrowthMode=SkillGrowthMode.Interval,LevelInterval=10,UnlockLevel=1,UnlockStageCap=42,LevelsPerPhase=10};
    Check(current.GetSkillLevelNodes(fixedSkill,35).SequenceEqual(new[]{1,11,21,31}), "Ten-level interval mismatch");
    Check(current.GetSkillLevelCap(fixedSkill,10)==1 && current.GetSkillLevelCap(fixedSkill,11)==2, "Ten-level cap mismatch");
    Check(current.GetSkillLevelNodes(fixedSkill with {LevelInterval=7,UnlockLevel=6},30).SequenceEqual(new[]{6,13,20,27}), "Delayed seven-level interval mismatch");
    Check(!current.GetSkillLevelNodes(fixedSkill with {UnlockLevel=6},5).Any(), "Fixed skill unlocked early");
    Check(current.GetSkillCharacterLevel(fixedSkill with {UnlockLevel=1000},int.MaxValue)==1000, "Fixed terminal gate mismatch");
});
Test("Fixed caps stop upgrades and clamp damage mapping for old overleveled saves", () =>
{
    foreach (var mode in new[]{SkillGrowthMode.Phase,SkillGrowthMode.Interval})
    {
        var capped=missile with {GrowthMode=mode,MaxLevel=8};
        var nodes=current.GetSkillLevelNodes(capped).ToArray();
        Check(nodes.Length==8 && current.GetSkillLevelCap(capped,1000)==8,"Cap ignored");
        Check(current.GetSkillCharacterLevel(capped,99)==nodes[7],"Overleveled save bypassed cap");
        Check(current.GetSkillLevelNodes(capped with {MaxLevel=1}).Count()==1,"Lv1 cap ignored");
        Check(current.GetSkillLevelCap(capped with {MaxLevel=0},1000)>8,"Unlimited growth truncated");
    }
});
Test("Legacy growth fields default to phase and malformed fields do not replace valid config", () =>
{
    foreach (string category in new[]{"basicAttacks","skills"})
    {
        foreach (var (key,value) in new[]{("growthStartLevel","-1"),("growthStartLevel","1.5"),("growthStartLevel","1001"),("growthStartLevel","null"),("growthStartLevel","true"),("growthMode","\"bad\""),("growthMode","null"),("growthMode","1"),("levelInterval","0"),("levelInterval","1.5"),("levelInterval","1001"),("levelInterval","null"),("levelInterval","\"7\""),("levelInterval","true"),("maxLevel","-1"),("maxLevel","1.5"),("maxLevel","1001"),("maxLevel","null"),("maxLevel","\"8\""),("maxLevel","true")})
        {
            var payload=JsonNode.Parse(fixtures[2].GetProperty("json").GetString());
            payload["configuration"][category][0][key]=JsonNode.Parse(value);
            var good=SkillBalanceSystem.Current;
            Check(Rejects(payload.ToJsonString())&&ReferenceEquals(good,SkillBalanceSystem.Current), $"Accepted bad {category}.{key}={value}");
        }
    }
    var legacy=JsonNode.Parse(fixtures[2].GetProperty("json").GetString());
    foreach (string category in new[]{"basicAttacks","skills"})
        foreach (var row in legacy["configuration"][category].AsArray())
        {
            row.AsObject().Remove("maxLevel");row.AsObject().Remove("growthMode");row.AsObject().Remove("levelInterval");
        }
    Check(store.Apply(legacy.ToJsonString()), "Legacy growth rejected");
    Check(SkillBalanceSystem.Current.Skills.Values.All(x=>x.MaxLevel==0&&x.GrowthMode==SkillGrowthMode.Phase&&x.LevelInterval==5), "Legacy defaults mismatch");
    Check(SkillBalanceSystem.Current.GetSkillCharacterLevel(SkillBalanceSystem.Current.Skills[missile.Id],2)==3, "Legacy nodes changed");
    store.Apply(fixtures[2].GetProperty("json").GetString());
});
Test("Legacy entry without an independent growth origin keeps its unlock-based nodes", () =>
{
    Check(current.GetSkillCharacterLevel(ice,1) == 6, "Wrong Ice Lv1 gate");
    Near(SkillBalanceSystem.GetBaseDps(1,ice.Id), KLDpsHelper.GetLevelDps(6)*ice.DpsRatio);
});
Test("No learned level yields no raw DPS or damage", () =>
{
    foreach (int level in new[]{0,-1,int.MinValue})
    {
        Check(current.GetSkillCharacterLevel(missile,level) == 0, "Nonpositive level has a node");
        Near(SkillBalanceSystem.GetBaseDps(level,missile.Id),0);
        Check(SkillBalanceSystem.GetBaseDamage(level,missile.Id) == 0, "Nonpositive level has damage");
        Check(!SkillBalanceSystem.TryGetPlayerBalance(player,missile.Id,level,damageClass,out _), "Nonpositive level has a cast result");
    }
});
Test("Player damage uses the learned skill level and never reads player progression", () =>
{
    Check(SkillBalanceSystem.TryGetPlayerBalance(player,missile.Id,2,damageClass,out var result), "Missing cast result");
    Check(result.SkillLevel == 2 && result.CharacterLevel == 3, "Wrong cast node");
    Near(result.BaseDps,SkillBalanceSystem.GetBaseDps(2,missile.Id));
    Check(result.DamagePerHit == SkillBalanceSystem.GetBaseDamage(2,missile.Id), "Raw and player paths disagree");
});
Test("Equipment damage is applied exactly once before hit splitting and rounding", () =>
{
    player.DamageMultiplier = 1.5f;
    Check(SkillBalanceSystem.TryGetPlayerBalance(player,ice.Id,20,damageClass,out var result,7), "Missing Ice result");
    Near(result.CastDamage,result.BaseCastDamage*1.5);
    Check(result.HitCount == 7 && result.DamagePerHit == SkillBalanceConfig.ToHitDamage(result.CastDamage,7), "Incorrect hit split");
    Check(SkillBalanceSystem.GetPlayerDamage(player,ice.Id,20,damageClass,7) == result.DamagePerHit, "Convenience API disagrees");
    player.DamageMultiplier = 1;
});
Test("Active skill pricing maps its own level and ignores the reference basic ratio", () =>
{
    var entry = current.Skills["WaterBallSkill"];
    Check(SkillBalanceSystem.TryGetPlayerBalance(player,entry.Id,3,damageClass,out var result), "Missing active result");
    int node = current.GetSkillCharacterLevel(entry,3);
    Near(result.BaseCastDamage,current.GetSkillDamage(KLDpsHelper.GetLevelDps(node),entry,node));
    Check(result.CharacterLevel == node, "Active uses a basic attack gate");
    Near(current.OccupyRatio,0);
    Near(result.BaseCastDamage,KLDpsHelper.GetLevelDps(node)*(current.RatePer20/100/20)*entry.ManaCost*entry.BaseCooldown*entry.CdDamageRatio*entry.ConversionRate);
});
Test("Ratio curve interpolates between points and clamps at both ends; empty curve uses the fixed ratio", () =>
{
    Near(SkillBalanceConfig.GetDpsRatio(missile,0),1);
    Near(SkillBalanceConfig.GetDpsRatio(missile,1),1);
    Near(SkillBalanceConfig.GetDpsRatio(missile,5.5),.95);
    Near(SkillBalanceConfig.GetDpsRatio(missile,30),.8-.1/15*10);
    Near(SkillBalanceConfig.GetDpsRatio(missile,50),.6);
    Near(SkillBalanceConfig.GetDpsRatio(missile,1000),.6);
    Near(SkillBalanceConfig.GetDpsRatio(missile with {RatioCurve=null},1),missile.DpsRatio);
    Near(SkillBalanceConfig.GetDpsRatio(ice,1),ice.DpsRatio);
});
Test("OccupyRatio adds B times cast seconds to active skills only", () =>
{
    var payload = JsonNode.Parse(fixtures[2].GetProperty("json").GetString());
    payload["configuration"]["occupyRatio"] = 1;
    Check(store.Apply(payload.ToJsonString()), "occupyRatio configuration was not accepted");
    var next = SkillBalanceSystem.Current;
    var water = next.Skills["WaterBallSkill"];
    double b = KLDpsHelper.GetLevelDps(10);
    Near(next.GetSkillDamage(b,water,10)-current.GetSkillDamage(b,current.Skills[water.Id],10),b*Math.Max(1d/60,water.OccupySeconds));
    Near(next.GetSkillDamage(b,next.Skills[missile.Id],10),current.GetSkillDamage(b,missile,10));
    store.Apply(fixtures[2].GetProperty("json").GetString());
});
Test("Fractional mana costs and K up to 200 are accepted and priced exactly", () =>
{
    var payload = JsonNode.Parse(fixtures[2].GetProperty("json").GetString());
    payload["configuration"]["basicAttacks"][0]["cost"] = 2.5;
    payload["configuration"]["skills"][0]["cost"] = 12.5;
    payload["configuration"]["skills"][0]["k"] = 200;
    Check(store.Apply(payload.ToJsonString()), "Fractional cost or K 200 was rejected");
    var next = SkillBalanceSystem.Current;
    var water = next.Skills[payload["configuration"]["skills"][0]["id"].GetValue<string>()];
    Near(next.Skills[missile.Id].ManaCost,2.5);
    Near(water.ManaCost,12.5);
    double b = KLDpsHelper.GetLevelDps(10);
    Near(next.GetSkillDamage(b,water,10),b*(next.OccupyRatio*Math.Max(1d/60,water.OccupySeconds)+(next.RatePer20/100/20)*12.5*water.BaseCooldown*water.CdDamageRatio*200));
    payload["configuration"]["skills"][0]["k"] = 200.5;
    Check(Rejects(payload.ToJsonString()), "K above 200 was accepted");
    store.Apply(fixtures[2].GetProperty("json").GetString());
});
Test("Invalid curves and occupyRatio are rejected; null curve means none", () =>
{
    var good = SkillBalanceSystem.Current;
    foreach (string bad in new[]{"[[10,1],[5,0.5]]","[[1,1],[1,0.5]]","[[0,1]]","[[1,6]]","[[1.5,1]]","[[1]]","{}","[" + string.Join(",",Enumerable.Range(1,17).Select(i=>$"[{i},1]")) + "]"})
    {
        var payload = JsonNode.Parse(fixtures[2].GetProperty("json").GetString());
        payload["configuration"]["basicAttacks"][0]["ratioCurve"] = JsonNode.Parse(bad);
        Check(Rejects(payload.ToJsonString()) && ReferenceEquals(good,SkillBalanceSystem.Current), "Accepted bad curve " + bad);
    }
    var negative = JsonNode.Parse(fixtures[2].GetProperty("json").GetString());
    negative["configuration"]["occupyRatio"] = -1;
    Check(Rejects(negative.ToJsonString()), "Accepted negative occupyRatio");
    var nulled = JsonNode.Parse(fixtures[2].GetProperty("json").GetString());
    nulled["configuration"]["basicAttacks"][0]["ratioCurve"] = null;
    nulled["configuration"].AsObject().Remove("occupyRatio");
    Check(store.Apply(nulled.ToJsonString()), "Null curve or missing occupyRatio was rejected");
    Check(SkillBalanceSystem.Current.Skills[missile.Id].RatioCurve.Count == 0 && SkillBalanceSystem.Current.OccupyRatio == 0, "Null curve or missing occupyRatio misread");
    store.Apply(fixtures[2].GetProperty("json").GetString());
});
Test("Stage loadouts are parsed in order, optional, and invalid rows reject the whole file", () =>
{
    var good = SkillBalanceSystem.Current;
    Check(good.Loadouts.Count == SkillBalanceConfig.LoadoutStages, "Loadouts were not read");
    for (int i = 0; i < good.Loadouts.Count; i++)
    {
        var l = good.Loadouts[i];
        Check(l.Stage == i + 1 && l.Items.Count == 7 && l.Slots is >= 5 and <= 7 && l.BaseMana % 20 == 0, "Loadout row misread");
    }
    var payload = JsonNode.Parse(fixtures[2].GetProperty("json").GetString());
    var row = payload["configuration"]["loadouts"][2];
    row["maxLife"] = 405; row["baseMana"] = 160; row["items"][0]["prefix"] = "menacing";
    Check(store.Apply(payload.ToJsonString()), "Valid loadout edit was rejected");
    var edited = SkillBalanceSystem.Current.Loadouts[2];
    Check(edited.MaxLife == 405 && edited.BaseMana == 160 && edited.Items[0].Prefix == "menacing", "Edited loadout misread");
    var bad = new (string Path, string Value)[]
    {
        ("stage","5"),("name","\" \""),("armor","\"../x\""),("slots","8"),("items","[]"),("baseMana","30"),("baseMana","220"),
        ("maxLife","390"),("maxLife","403"),("maxLife","520"),("name","1")
    };
    foreach (var (key, value) in bad)
    {
        var next = JsonNode.Parse(fixtures[2].GetProperty("json").GetString());
        next["configuration"]["loadouts"][0][key] = JsonNode.Parse(value);
        Check(Rejects(next.ToJsonString()), $"Accepted bad loadout {key}={value}");
    }
    var shortList = JsonNode.Parse(fixtures[2].GetProperty("json").GetString());
    shortList["configuration"]["loadouts"].AsArray().RemoveAt(17);
    Check(Rejects(shortList.ToJsonString()), "Accepted 17 loadouts");
    var missing = JsonNode.Parse(fixtures[2].GetProperty("json").GetString());
    missing["configuration"].AsObject().Remove("loadouts");
    Check(store.Apply(missing.ToJsonString()) && SkillBalanceSystem.Current.Loadouts.Count == 0, "Missing loadouts were not optional");
    store.Apply(fixtures[2].GetProperty("json").GetString());
});
Test("Changing player cap does not truncate an already learned damage level", () =>
{
    Check(current.GetSkillLevelCap(missile,1) == 1, "Unexpected early cap");
    Check(SkillBalanceSystem.TryGetPlayerBalance(player,missile.Id,5,damageClass,out var result), "Missing saved level result");
    Check(result.SkillLevel == 5 && result.CharacterLevel == 10, "Saved level was truncated");
});
Test("High saved levels saturate at the last representable node", () =>
{
    int last = current.GetSkillLevelNodes(ice).Last();
    Check(current.GetSkillCharacterLevel(ice,int.MaxValue) == last, "High skill level did not saturate");
    Check(current.GetSkillCharacterLevel(ice with {UnlockLevel=1000},2) == 1000, "Terminal unlock is incorrect");
});
Test("Missing IDs and invalid hit counts retain safe behavior", () =>
{
    Near(SkillBalanceSystem.GetBaseDps(1,"MissingSkill"),0);
    Check(SkillBalanceSystem.GetBaseDamage(1,"MissingSkill") == 0, "Missing ID has damage");
    Check(!SkillBalanceSystem.TryGetPlayerBalance(player,"MissingSkill",1,damageClass,out _), "Missing ID has result");
    bool threw = false;
    try {SkillBalanceSystem.GetPlayerDamage(player,missile.Id,1,damageClass,0);}
    catch (ArgumentOutOfRangeException) {threw=true;}
    Check(threw, "Invalid hit count was accepted");
});
Test("Hot configuration changes update both level caps and damage mapping without caching", () =>
{
    var oldConfig = SkillBalanceSystem.Current;
    double oldDps = SkillBalanceSystem.GetBaseDps(2,missile.Id);
    var payload = JsonNode.Parse(fixtures[2].GetProperty("json").GetString());
    var row = payload["configuration"]["basicAttacks"][0];
    row["unlockLevel"] = 2;
    row["levelsPerPhase"] = 1;
    row["ratio"] = .4;
    row.AsObject().Remove("ratioCurve");
    Check(store.Apply(payload.ToJsonString()), "Live configuration was not accepted");
    var next = SkillBalanceSystem.Current;
    var entry = next.Skills[missile.Id];
    Check(next.GetSkillCharacterLevel(entry,2) == 5, "Stale mapped node");
    Check(next.GetSkillLevelCap(entry,3) == 1, "Stale cap");
    Near(SkillBalanceSystem.GetBaseDps(2,entry.Id),KLDpsHelper.GetLevelDps(5)*.4);
    Check(Math.Abs(SkillBalanceSystem.GetBaseDps(2,entry.Id)-oldDps)>1, "Stale damage");
    Check(oldConfig.GetSkillCharacterLevel(missile,2) == 3, "Previous immutable snapshot changed");
    Check(Rejects("{}") && ReferenceEquals(next,SkillBalanceSystem.Current), "Bad JSON replaced valid snapshot");
});
Console.WriteLine($"{passed} C# runtime tests passed.");

namespace Microsoft.Xna.Framework {public class GameTime {}}
namespace 伊蕾娜.ElainaAttribute {public class ElainaAttributeModPlayer {public float MaxMagicPoint;}}
namespace Terraria
{
    public class Player
    {
        public float DamageMultiplier = 1;
        public readonly 伊蕾娜.ElainaAttribute.ElainaAttributeModPlayer Attributes = new();
        public bool TryGetModPlayer(out 伊蕾娜.ElainaAttribute.ElainaAttributeModPlayer attributes) {attributes=Attributes;return true;}
        public float FlatDamage;
        public StatModifier GetTotalDamage(DamageClass damageClass) => new(DamageMultiplier, FlatDamage);
        public T GetModPlayer<T>() => throw new Exception("Damage must not query player progression");
    }
    public readonly record struct StatModifier(float Multiplier, float Flat) {public float ApplyTo(float value) => value*Multiplier+Flat;}
    public static class Main
    {
        public static bool gameMenu=true, dedServ;
        public static void NewText(string text,int r,int g,int b) {}
    }
}
namespace Terraria.ModLoader
{
    public class DamageClass {}
    public class Mod
    {
        public static string Json;
        public string SourceFolder => null;
        public bool FileExists(string path) => true;
        public byte[] GetFileBytes(string path) => System.Text.Encoding.UTF8.GetBytes(Json);
        public Logger Logger {get;} = new();
    }
    public class Logger {public void Warn(string text) {} public void Info(string text) {}}
    public abstract class ModSystem
    {
        public Mod Mod {get;} = new();
        public virtual void Load() {} public virtual void Unload() {}
        public virtual void UpdateUI(Microsoft.Xna.Framework.GameTime gameTime) {}
        public virtual void PostUpdateEverything() {}
    }
}
`);
 for (const configuration of ['Debug','Release']) {
  console.log(`Checking ${configuration} C# runtime paths`);
  const result = spawnSync('dotnet',['run','--project',path.join(scratch,'Checks.csproj'),'-c',configuration,'--',path.join(scratch,'fixtures.json')],{stdio:'inherit'});
  if (result.error) throw result.error;
  assert.equal(result.status,0,`${configuration} runtime checks failed`);
 }
} finally {
 const resolved = fs.realpathSync(scratch);
 assert.equal(path.dirname(resolved),fs.realpathSync(os.tmpdir()));
 assert.ok(path.basename(resolved).startsWith('mage-balance-runtime-'));
 fs.rmSync(resolved,{recursive:true,force:true});
}
