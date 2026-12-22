using System;
using System.Text;
using KL.Utils;
using 伊蕾娜.ElainaAttribute;
using Terraria;
using Terraria.ModLoader;
#if DEBUG
using System.IO;
using Microsoft.Xna.Framework;
#endif

namespace 伊蕾娜.ElainaModSkills;

/// <summary>本地技能定价；仅 Debug 热读取源码 JSON，Release 只读取 .tmod 内的配置，不同步配置。</summary>
public sealed class SkillBalanceSystem : ModSystem
{
    private static SkillBalanceConfig defaults = SkillBalanceConfig.Fallback;
    private static SkillBalanceFileStore store = new(defaults);
    public static SkillBalanceConfig Current => store.Current;
#if DEBUG
    private long nextPoll;
    public string SourcePath => string.IsNullOrWhiteSpace(Mod.SourceFolder)
        ? null
        : Path.Combine(Mod.SourceFolder, SkillBalanceConfig.ResourcePath.Replace('/', Path.DirectorySeparatorChar));
#endif

    public override void Load()
    {
        string json = Encoding.UTF8.GetString(Mod.GetFileBytes(SkillBalanceConfig.ResourcePath));
        defaults = SkillBalanceConfig.Parse(json);
        store = new(defaults);
#if DEBUG
        Poll(false, true);
#endif
    }

    public override void Unload()
    {
        defaults = SkillBalanceConfig.Fallback;
        store = new(defaults);
#if DEBUG
        nextPoll = 0;
#endif
    }

#if DEBUG
    public override void UpdateUI(GameTime gameTime) => Poll(true);
    public override void PostUpdateEverything() => Poll(true);

    private void Poll(bool notify, bool force = false)
    {
        long now = Environment.TickCount64;
        if (!force && now < nextPoll) return;
        nextPoll = now + 500;
        // 只读取已有的本机源码配置；联机也不接收或发送其他机器的配置。
        if (string.IsNullOrEmpty(SourcePath) || !File.Exists(SourcePath)) return;
        bool changed = store.Refresh(SourcePath);
        if (!changed) return;
        Mod.Logger.Info("技能配置已重载：" + SourcePath);
        if (notify && !Main.gameMenu && !Main.dedServ)
            Main.NewText("伊蕾娜：技能配置已重载，新参数将在下一次施法使用。", 195, 160, 255);
    }

#endif

    public static bool TryGetSkill(string id, out SkillBalanceEntry entry) => Current.Skills.TryGetValue(id, out entry);

    /// <summary>角色等级对应的基准 DPS（不含装备），用于技能按基准倍率换算频率等。</summary>
    public static double GetCharacterBaselineDps(int characterLevel)
    {
        if (characterLevel <= 0) return 0;
        // KL 曲线每 5 级一个节点；用双精度插值，避免 float 误差导致整数伤害少 1。
        double state = characterLevel / 5d;
        int lower = (int)Math.Floor(state);
        double start = KLDpsHelper.GetLevelDps(lower * 5);
        double end = KLDpsHelper.GetLevelDps((lower + 1) * 5);
        return start + (end - start) * (state - lower);
    }

    /// <summary>按技能实际等级映射伤害节点，不含装备、暴击、命中、防御或资源限制。</summary>
    public static float GetBaseDps(int skillLevel, string id)
    {
        SkillBalanceConfig config = Current;
        if (!config.Skills.TryGetValue(id, out SkillBalanceEntry entry)) return 0;
        int characterLevel = config.GetSkillCharacterLevel(entry, skillLevel);
        return (float)config.GetSkillDps(GetCharacterBaselineDps(characterLevel), entry, characterLevel);
    }

    /// <summary>按技能实际等级映射的单发基础伤害；默认按配置发数分摊。</summary>
    public static int GetBaseDamage(int skillLevel, string id, int? hitCount = null)
    {
        SkillBalanceConfig config = Current;
        if (!config.Skills.TryGetValue(id, out SkillBalanceEntry entry)) return 0;
        int characterLevel = config.GetSkillCharacterLevel(entry, skillLevel);
        return SkillBalanceConfig.ToHitDamage(config.GetSkillDamage(GetCharacterBaselineDps(characterLevel), entry, characterLevel), hitCount ?? entry.HitCount);
    }

    internal static MagicInvestment Investment(Player player, SkillBalanceEntry entry) => entry.Invest(
        entry.ManaCostMaxPercent > 0 && player != null && player.TryGetModPlayer(out ElainaAttributeModPlayer attributes)
            ? attributes.MaxMagicPoint : 0);

    /// <summary>等级决定基础伤害，施法时的最大魔力与装备决定本次完整预算。</summary>
    public static bool TryGetPlayerBalance(Player player, string id, int skillLevel, DamageClass damageClass,
        out SkillBalanceResult result, int? hitCount = null)
    {
        result = null;
        SkillBalanceConfig config = Current;
        if (skillLevel <= 0 || !config.Skills.TryGetValue(id, out SkillBalanceEntry entry)) return false;
        int hits = hitCount ?? entry.HitCount;
        if (hits < 1) throw new ArgumentOutOfRangeException(nameof(hitCount));
        int characterLevel = config.GetSkillCharacterLevel(entry, skillLevel);
        double baseline = GetCharacterBaselineDps(characterLevel);
        double sourceDamage = config.GetSourceDamage(baseline, entry, characterLevel);
        double baseDamage = entry.ToCastDamage(sourceDamage);
        // 固定值加成也按同级普攻结算一次，避免五发平分一份加成。
        double fixedDamage = entry.ToCastDamage(player.GetTotalDamage(damageClass).ApplyTo((float)sourceDamage));
        var investment = Investment(player, entry);
        double damage = investment.Scale(fixedDamage);
        result = new(entry, config.GetSkillDps(baseline, entry, characterLevel), baseDamage, damage, hits,
            SkillBalanceConfig.ToHitDamage(damage, hits), skillLevel, characterLevel, investment, fixedDamage);
        return true;
    }

    public static int GetPlayerDamage(Player player, string id, int skillLevel, DamageClass damageClass, int? hitCount = null) =>
        TryGetPlayerBalance(player, id, skillLevel, damageClass, out SkillBalanceResult result, hitCount) ? result.DamagePerHit : 0;
}

/// <summary>本次定价快照；DamagePerHit 可直接传给弹幕，不可再次应用装备增伤或再次除以发数。</summary>
public sealed record SkillBalanceResult(SkillBalanceEntry Entry, double BaseDps, double BaseCastDamage,
    double CastDamage, int HitCount, int DamagePerHit, int SkillLevel, int CharacterLevel,
    MagicInvestment Investment, double FixedCastDamage)
{
    public int FixedDamagePerHit => SkillBalanceConfig.ToHitDamage(FixedCastDamage, HitCount);
}
