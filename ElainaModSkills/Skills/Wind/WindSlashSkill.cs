using 伊蕾娜.Localization;
using KL.SkillSystem;
using static 伊蕾娜.Localization.UIText;
using System;
using KL.ActionsSystem;
using KL.SkillSystem.SilkyUI;
using Terraria.DataStructures;
using 伊蕾娜.ElainaActions;
using 伊蕾娜.ElainaAttribute;

namespace 伊蕾娜.ElainaModSkills.Skills.Wind;

[SkillUIInfo(State = 1, Pixels = 300)]

public class WindSlashSkill : ElainaSkill
{

    public override SkillUnlockCondition UnlockCondition { get; set; } =
        StudyBook<Spellbooks.WindBookI>(DefaultUnlockCost);

    public override string ConstellationRevealHint => SpellbookRevealHint<Spellbooks.WindBookI>();

    /// <summary>风刃击退力度；原版按 knockBackResist 衰减，Boss 等免疫击退的敌人不受影响。</summary>
    private const float SlashKnockback = 6f;

    public override (string Label, string Current, string Next, string Unit)[] GetConstellationUpgradePreview(int nextLevel)
    {
        // 与技能描述一致，使用含装备增伤的单次伤害
        int current = GetConfiguredDamage(skillLevel: Math.Max(1, nextLevel - 1));
        int next = GetConfiguredDamage(skillLevel: nextLevel);
        return [(LocalizeUI("Damage"), current.ToString(), next.ToString(), "")];
    }

    protected override bool OnCast(IEntitySource source)
    {
        if (!Player.GetModPlayer<ElainaAttributeModPlayer>().ConsumeMagicPoint(MagicPointCost))
            return false;

        AnimAction animAction = new Action_SimpleShoot(24);
        animAction.AddNode(new ShootActionNode(
            1,
            ModContent.ProjectileType<WindSlash>(),
            _ => WandCenter,
            damage: GetConfiguredDamage(),
            SlashKnockback,
            player => new Vector2(1, 0).RotatedBy((Main.MouseWorld - player.MountedCenter).ToRotation()) * 20f)
        );

        float startRotation = (Main.MouseWorld - Player.MountedCenter).ToRotation();
        Player.GetModPlayer<ActionModPlayer>().StartAction(animAction, rotation: startRotation);
        return base.OnCast(source);
    }

    internal static string DiffusionDescription => Terraria.Localization.Language.GetTextValue("Mods.伊蕾娜.SkillInfo.Snippets.WindDiffusion",
        KL.DamageSystem.ElementalStatusRules.WindDiffusionPoints);

    protected override object[] SkillDescriptionArgs => new object[]
    {
        SkillValueText.Damage(GetConfiguredDamage(), SkillValueKind.Magic),
        DiffusionDescription,
    };
}
