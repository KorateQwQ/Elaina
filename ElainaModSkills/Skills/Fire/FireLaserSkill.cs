using 伊蕾娜.Localization;
using System;
using KL.ActionsSystem;
using KL.SkillSystem;
using KL.SkillSystem.SilkyUI;
using Terraria.DataStructures;
using Terraria.ModLoader.IO;
using 伊蕾娜.ElainaActions;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

[SkillUIInfo(State = 6, Pixels = 600)]
public class FireLaserSkill : ElainaSkill
{
    public const float SkillCooldown = 0.3f;
    private bool channelActive;

    private static int IntervalFrames(SkillBalanceEntry entry) => Math.Max(1, (int)Math.Round(entry.BaseCooldown * 60));

    public override SkillUnlockCondition UnlockCondition { get; set; } =
        StudyBook<Spellbooks.FireBookI>(DefaultUnlockCost);

    public override string ConstellationRevealHint => SpellbookRevealHint<Spellbooks.FireBookI>();

    public override (string Label, string Current, string Next, string Unit)[] GetConstellationUpgradePreview(int nextLevel)
    {
        int current = GetConfiguredDamage(skillLevel: Math.Max(1, nextLevel - 1));
        int next = GetConfiguredDamage(skillLevel: nextLevel);
        return [(UIText.LocalizeUI("Damage"), current.ToString(), next.ToString(), "")];
    }

    protected override object[] SkillDescriptionArgs
    {
        get
        {
            bool configured = TryGetConfiguredBalance(out var balance);
            int intervalFrames = configured ? IntervalFrames(balance.Entry) : 10;
            float singleMultiplier = configured
                ? SkillHitBalance.FireLaserSingleTargetMultiplier(balance.Entry, balance.CharacterLevel) : 1f;
            return
            [
                FireLaser.ChargeTicks / 60f,
                intervalFrames / 60f,
                SkillValueText.Damage(balance?.DamagePerHit ?? 0, SkillValueKind.Fire),
                MagicPointCost,
                SkillHitBalance.FireLaserBuildup,
                (SkillHitBalance.FireLaserFrostDamageMultiplier - 1f) * 100f,
                (singleMultiplier - 1f) * 100f
            ];
        }
    }

    public override void Initialize()
    {
        base.Initialize();
        MaxCD = SkillCooldown;
    }

    public override void DeserializeData(TagCompound tag)
    {
        base.DeserializeData(tag);
        MaxCD = SkillCooldown;
    }

    public override bool CanUseSkill() =>
        Player.whoAmI == Main.myPlayer && !channelActive && CurrentCD <= 0f
        && !Player.GetModPlayer<ActionModPlayer>().HasAction
        && Player.ownedProjectileCounts[ModContent.ProjectileType<FireLaser>()] == 0
        && base.CanUseSkill();

    protected override bool OnCast(IEntitySource source)
    {
        if (!CanUseSkill() || !TryGetConfiguredBalance(out SkillBalanceResult balance))
            return false;

        // 配置的攻击周期用于伤害与耗魔；技能冷却由通用施放流程独立计时。
        int intervalFrames = IntervalFrames(balance.Entry);
        float singleMultiplier = SkillHitBalance.FireLaserSingleTargetMultiplier(balance.Entry, balance.CharacterLevel);
        float rotation = (Main.MouseWorld - Player.MountedCenter).ToRotation() * Player.gravDir;
        if (!Player.GetModPlayer<ActionModPlayer>().StartAction(
                new Action_FireLaser(balance.DamagePerHit, (float)balance.Entry.ManaCost, intervalFrames, singleMultiplier, this),
                interruptCurrentAction: false, rotation: rotation))
            return false;

        channelActive = true;
        MaxCD = SkillCooldown;
        return true;
    }

    internal void EndChannel()
    {
        channelActive = false;
    }

    public override bool PreUpdateCD()
    {
        bool update = base.PreUpdateCD();
        MaxCD = SkillCooldown;
        return update;
    }
}
