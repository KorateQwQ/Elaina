using System;
using KL.ActionsSystem;
using KL.DamageSystem.ElementalDamageClass;
using KL.SkillSystem;
using KL.SkillSystem.SilkyUI;
using Terraria.DataStructures;
using 伊蕾娜.ElainaActions;
using 伊蕾娜.ElainaAttribute;
using 伊蕾娜.Localization;

namespace 伊蕾娜.ElainaModSkills.Skills.Lightning;

[SkillUIInfo(State = 18, Pixels = 740)]
public sealed class LightningSkill : ElainaSkill
{
    // 保留数值编辑器和已导出配置的键。
    internal const string ConfigId = ThunderRules.ConfigId;
    protected internal override string BalanceId => ConfigId;
    protected override DamageClass SkillDamageClass => ModContent.GetInstance<ThunderDamage>();
    private static int StageCap => 90;
    private static int UnlockLevel => 86;
    public override SkillUnlockCondition UnlockCondition { get; set; } = new CompositeSkillUnlockCondition(
        DefaultUnlockCost, RequireConfiguredCharacterLevelCap(ConfigId, StageCap),
        RequireConfiguredCharacterLevel(ConfigId, UnlockLevel));
    public override string ConstellationRevealHint => CharacterLevelCapRevealHint(ConfigId, StageCap);

    private int StrikeDamage(int? level = null) => ThunderRules.StrikeDamage(GetConfiguredDamage(hitCount: 1, skillLevel: level));
    protected override object[] SkillDescriptionArgs
    {
        get
        {
            bool found = TryGetConfiguredBalance(out var balance, hitCount: 1);
            return [ThunderRules.DurationTicks / 60f, SkillValueText.Damage(found ? ThunderRules.StrikeDamage(balance.DamagePerHit) : 0,
                SkillValueKind.Lightning, found ? ThunderRules.StrikeDamage(balance.FixedDamagePerHit) : 0,
                balance?.Investment.DamageBonusPercent ?? 0), ThunderRules.LockChance * 100f];
        }
    }

    public override (string Label, string Current, string Next, string Unit)[] GetConstellationUpgradePreview(int nextLevel) =>
        [(UIText.LocalizeUI("Damage"), StrikeDamage(Math.Max(1, nextLevel - 1)).ToString(), StrikeDamage(nextLevel).ToString(), "")];

    protected override bool OnCast(IEntitySource source)
    {
        if (!TryGetConfiguredBalance(out var balance, hitCount: 1)) return false;
        var actions = Player.GetModPlayer<ActionModPlayer>();
        var action = new Action_Lightning(ThunderRules.CastTicks(balance.Entry.OccupySeconds),
            ThunderRules.StrikeDamage(balance.DamagePerHit), ThunderRules.DurationTicks);
        int side = Math.Sign(Main.MouseWorld.X - Player.MountedCenter.X);
        return actions.StartAction(action, rotation: (side == 0 ? Player.direction : side) < 0 ? MathHelper.Pi : 0f)
            && PayCast(actions, balance) && base.OnCast(source);
    }
}
