using System;
using System.Linq;
using KL.SkillSystem;
using Terraria.ModLoader;
using 伊蕾娜.Items.消耗品;

namespace 伊蕾娜.ElainaModSkills;

/// <summary>
/// 消耗一本忘却之书，移除技能并返还该次习得以来实际投入的研习点。
/// </summary>
internal static class SkillForgetting
{
    internal static int BookType => ModContent.ItemType<BookOfOblivion>();

    /// <summary>每次只消耗一本，沿用 KL 的背包计数与扣除规则。</summary>
    private static SkillUnlockCondition Cost => SkillUnlockCondition.ByItems(new SkillUnlockItem(BookType, 1));

    internal static bool HasBook(KLSkillModPlayer player) => player != null && Cost.CanUnlock(player, null);

    /// <summary>背包中的数量，与 KL 物品条件的统计范围一致。</summary>
    internal static int Books(KLSkillModPlayer player)
    {
        if (player?.Player?.inventory == null) return 0;
        long total = 0;
        foreach (var item in player.Player.inventory)
            if (item != null && !item.IsAir && item.type == BookType) total += item.stack;
        return (int)Math.Min(int.MaxValue, total);
    }

    internal static int LegacyInvestment(ElainaSkill skill, int level, long adjustment)
    {
        long total = level > 0 ? Points(skill.UnlockCondition) : 0;
        for (int next = 2; next <= level; next++)
            total += Points(skill.GetConstellationUpgradeCondition(next));
        return (int)Math.Clamp(total - adjustment, 0, int.MaxValue);
    }

    private static long Points(SkillUnlockCondition condition) => condition switch
    {
        SkillPointUnlockCondition points => points.SkillPointCost,
        CompositeSkillUnlockCondition composite => Sum(composite),
        _ => 0
    };

    private static long Sum(CompositeSkillUnlockCondition composite)
    {
        long total = 0;
        foreach (var child in composite.Conditions) total += Points(child);
        return total;
    }

    internal static ModSkill LearnedDependent(KLSkillModPlayer player, Skill owned) => player.UnlockedSkill.Values
        .Select(s => s.ModSkill).FirstOrDefault(s => s.PrerequisiteSkills?.Contains(owned.ModSkill.GetType()) == true);

    internal static bool CoolingDown(KLSkillModPlayer player, Skill owned) =>
        player.ActiveSkill.Contains(owned) && ElainaSkillModPlayer.IsUnequipLocked(owned);

    internal static bool CanForget(KLSkillModPlayer player, Skill owned) => owned?.ModSkill is ElainaSkill
        && player.UnlockedSkill.TryGetValue(owned.ModSkill.GetType().Name, out var current) && current == owned
        && HasBook(player) && LearnedDependent(player, owned) == null && !CoolingDown(player, owned);

    /// <summary>结算成功时返回 true；不满足条件时不扣书、不改等级。</summary>
    internal static bool TryForget(KLSkillModPlayer player, Skill owned, out int refund)
    {
        refund = 0;
        if (!CanForget(player, owned)) return false;
        if (!Cost.TryUnlock(player, owned.ModSkill)) return false;
        refund = ((ElainaSkill)owned.ModSkill).PaidStudyPoints;
        for (int i = 0; i < player.ActiveSkill.Count; i++)
            if (player.ActiveSkill[i] == owned) player.ActiveSkill[i] = null;
        owned.SkillSlot = -1;
        player.LockSkill(owned);
        player.SkillPoint = (int)Math.Min(int.MaxValue, (long)player.SkillPoint + refund);
        return true;
    }
}
