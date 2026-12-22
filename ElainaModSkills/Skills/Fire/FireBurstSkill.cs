using 伊蕾娜.Localization;
using KL.ActionsSystem;
using KL.SkillSystem;
using KL.SkillSystem.SilkyUI;
using Terraria.DataStructures;
using 伊蕾娜.ElainaActions;
using 伊蕾娜.ElainaAttribute;
using System;
using Terraria.ModLoader.IO;
using static 伊蕾娜.Localization.UIText;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

[SkillUIInfo(State = 8, Pixels = 600)]

public class FireBurstSkill : ElainaSkill
{
    public override Type[] PrerequisiteSkills => [typeof(FireLaserSkill)];
    public override SkillUnlockCondition UnlockCondition { get; set; } = new CompositeSkillUnlockCondition(
        StudyBook<Spellbooks.FireBookII>(DefaultUnlockCost), RequireStageMastery<FireLaserSkill>(KL.Utils.KLGameStateManager.TheTwins));

    public override string ConstellationRevealHint => SpellbookRevealHint<Spellbooks.FireBookII>();

    // 领域内只有一名敌人时，炎爆（含单体加成）的目标 DPS 相对角色基准 DPS 的倍率；领域据此降低落下频率。
    public static double SingleTargetDpsRatio => .3;

    // 旧领域单体约每 1.92 秒落一道。能量定价后保留节奏，让调整系数直接改变伤害。
    private static double SoloStrikesPerSecond => .521;

    private static int StrikeDamage(SkillBalanceResult balance, bool fixedOnly = false) => balance.Entry.EnergyBudget == 0
        ? (fixedOnly ? balance.FixedDamagePerHit : balance.DamagePerHit)
        : SkillBalanceConfig.ToHitDamage((fixedOnly ? balance.FixedCastDamage : balance.CastDamage) / (FireBurstDomain.BaseTicks / 60d
            * SoloStrikesPerSecond * (1 + SkillHitBalance.FireBurstSingleTargetBonus)));

    private int GetStrikeDamage(int? level = null) => TryGetConfiguredBalance(out var balance, skillLevel: level)
        ? StrikeDamage(balance) : 0;

    protected override object[] SkillDescriptionArgs
    {
        get
        {
            bool configured = TryGetConfiguredBalance(out var balance);
            int damage = configured ? StrikeDamage(balance) : 0;
            int fixedDamage = configured ? StrikeDamage(balance, true) : 0;
            // 描述只写高于基础伤害的部分：单体为基础 × SkillHitBalance.FireBurstSingleTargetBonus。
            int single = (int)Math.Round(damage * SkillHitBalance.FireBurstSingleTargetBonus);
            return [SkillValueText.Damage(damage, SkillValueKind.Fire, fixedDamage, balance?.Investment.DamageBonusPercent ?? 0),
                MagicPointCost, MaxStack, MaxCD, FireBurstDomain.BaseTicks / 60f, FireBurstDomain.ExtendTicks / 60f,
                SkillValueText.Number(single, SkillValueKind.Fire),
                FireBurstDomain.MaxRemainingTicks / 60f, SkillHitBalance.FireBurstBuildup,
                (SkillHitBalance.FireBurstFrostDamageMultiplier - 1f) * 100f];
        }
    }

    public override (string Label, string Current, string Next, string Unit)[] GetConstellationUpgradePreview(int nextLevel) =>
        [(LocalizeUI("Damage"), GetStrikeDamage(Math.Max(1, nextLevel - 1)).ToString(),
            GetStrikeDamage(nextLevel).ToString(), "")];

    public override bool CanUseSkill() => Player.whoAmI == Main.myPlayer && Stack > 0
        && !Player.GetModPlayer<ActionModPlayer>().HasAction
        && base.CanUseSkill();

    public override void DeserializeData(TagCompound tag)
    {
        base.DeserializeData(tag);
        if (Stack >= MaxStack) CurrentCD = 0;
    }

    public override bool PreUpdateCD()
    {
        bool update = base.PreUpdateCD();
        if (Stack < MaxStack) return update;
        return false;
    }

    protected override bool OnCast(IEntitySource source)
    {
        if (!CanUseSkill())
            return false;

        if (!TryGetConfiguredBalance(out SkillBalanceResult balance))
            return false;
        float singleMultiplier = (float)(1 + SkillHitBalance.FireBurstSingleTargetBonus);
        float singleTargetStrikesPerSecond = balance.Entry.EnergyBudget > 0 ? (float)SoloStrikesPerSecond
            : (float)(SingleTargetDpsRatio * SkillBalanceSystem.GetCharacterBaselineDps(balance.CharacterLevel)
                / (balance.BaseCastDamage * singleMultiplier));

        void ConfigureDomain(Projectile projectile)
        {
            var domain = (FireBurstDomain)projectile.ModProjectile;
            domain.SetSingleTargetMultiplier(singleMultiplier);
            domain.SetSingleTargetStrikeRate(singleTargetStrikesPerSecond);
        }

        AnimAction animAction = new Action_FireBurst(StrikeDamage(balance), ConfigureDomain);

        float startRotation = (Main.MouseWorld - Player.MountedCenter).ToRotation() * Player.gravDir;
        if (!Player.GetModPlayer<ActionModPlayer>().StartAction(animAction, interruptCurrentAction: false, rotation: startRotation))
            return false;
        return PayCast(Player.GetModPlayer<ActionModPlayer>(), balance) && base.OnCast(source);
    }

}
