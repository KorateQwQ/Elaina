using 伊蕾娜.Localization;
using static 伊蕾娜.Localization.UIText;
using System;
using KL.ActionsSystem;
using KL.SkillSystem;
using KL.Utils;
using KL.SkillSystem.SilkyUI;
using Terraria.DataStructures;
using 伊蕾娜.ElainaActions;
using 伊蕾娜.ElainaAttribute;

namespace 伊蕾娜.ElainaModSkills.Skills.Ice;

[SkillUIInfo(State = 6, Pixels = 400)]
public class ShardbindSkill : ElainaSkill
{
    // 临时特效测试开关；测试结束后改为 false，恢复正常冷却和研习条件。
    internal static bool VisualTestMode => false;

    public override void Initialize()
    {
        base.Initialize();
        ApplyVisualTestCooldown();
    }

    public override bool PreUpdateCD()
    {
        bool update = base.PreUpdateCD();
        ApplyVisualTestCooldown();
        return update;
    }

    private void ApplyVisualTestCooldown()
    {
        if (!VisualTestMode) return;
        MaxCD = 1f;
        CurrentCD = Math.Min(CurrentCD, 1f);
        CooldownDuration = Math.Min(CooldownDuration, 1f);
    }

    private NPC quickCastTarget;

    internal static bool TryGetEquipped(Player player, out ShardbindSkill skill)
    {
        var skills = player.GetModPlayer<ElainaSkillModPlayer>();
        return skills.TryGetUnlockedModSkill(out skill) && skill.Skill != null
            && skills.ActiveSkill.Contains(skill.Skill);
    }

    internal bool HasCastResources() => Stack > 0 && base.CanUseSkill();

    internal bool TryQuickCast(NPC target)
    {
        var actions = Player.GetModPlayer<ActionModPlayer>();
        if (actions.CurrentAnimAction is not Action_IceCone { CanReleaseQuickCast: true }
            || !TryGetEquipped(Player, out var equipped) || !ReferenceEquals(equipped, this)
            || target == null || !IceConeTargetSystem.IsValidTarget(target) || !HasCastResources())
            return false;

        int previousToken = actions.CurrentActionToken;
        quickCastTarget = target;
        Skill.UseSkill(Player.GetSource_Misc(nameof(ShardbindSkill)),
            Player.GetModPlayer<ElainaSkillModPlayer>().Attributes);
        quickCastTarget = null;
        return actions.CurrentActionToken != previousToken;
    }

    private NPC CastTarget => quickCastTarget ?? IceConeTargetSystem.ResolveTarget();
    public override (string Label, string Current, string Next, string Unit)[] GetConstellationUpgradePreview(int nextLevel)
    {
        // 与技能描述一致，使用含装备增伤的单次伤害
        int current = GetConfiguredDamage(hitCount: 1, skillLevel: Math.Max(1, nextLevel - 1));
        int next = GetConfiguredDamage(hitCount: 1, skillLevel: nextLevel);
        return [(LocalizeUI("Damage"), current.ToString(), next.ToString(), "")];
    }

    public override Type[] PrerequisiteSkills => [typeof(IceConeSkill)];
    public override SkillUnlockCondition UnlockCondition { get; set; } = new CompositeSkillUnlockCondition(
        StudyBook<Spellbooks.IceBookII>(DefaultUnlockCost), RequireStageMastery<IceConeSkill>(KLGameStateManager.Plantera));

    public override string ConstellationRevealHint => SpellbookRevealHint<Spellbooks.IceBookII>();

    public override bool CanUseSkill()
    {
        return Player.whoAmI == Main.myPlayer
            && (!Player.GetModPlayer<ActionModPlayer>().HasAction
                || quickCastTarget != null && Player.GetModPlayer<ActionModPlayer>().CurrentAnimAction
                    is Action_IceCone { CanReleaseQuickCast: true })
            && CastTarget is { } target && IceConeTargetSystem.IsValidTarget(target)
            && HasCastResources();
    }

    protected override bool OnCast(IEntitySource source)
    {
        NPC target = CastTarget;
        var attributes = Player.GetModPlayer<ElainaAttributeModPlayer>();
        if (target == null || !CanUseSkill() || !attributes.ConsumeMagicPoint(MagicPointCost, false))
            return false;

        if (!ShootShardbind3D(Player, target)) return false;
        if (!attributes.ConsumeMagicPoint(MagicPointCost))
        {
            Player.GetModPlayer<ActionModPlayer>().InterruptCurrentAction();
            return false;
        }
        return base.OnCast(source);
    }
    
    public bool ShootShardbind3D(Player player, NPC target)
    {
        Vector2 targetWorldPosition = target.Center;
        uint selectedSpawnSerial = target.GetGlobalNPC<IceboundNPC>().SpawnSerial;
        float buildup = SkillHitBalance.ShardbindFinalBuildup;
        Vector2 aimDirection = (targetWorldPosition - player.MountedCenter).SafeNormalize(Vector2.UnitX * (player.direction == 0 ? 1 : player.direction));

        var actions = player.GetModPlayer<ActionModPlayer>();
        bool instant = quickCastTarget != null && AshenWitch.NextPageSkill.HasPage(player);
        AnimAction animAction = instant ? new Action_NextPageCast() : new Action_Shardbind();
        animAction.AddNode(new ShootActionNode(
                instant ? 0 : Action_Shardbind.SpawnFrame,
                ModContent.ProjectileType<ShardbindProj>(),
                _ => target.active ? target.Center : targetWorldPosition,
                GetConfiguredDamage(hitCount: 1),
                2f,
                _ => Vector2.Zero,
                projectile =>
                {
                    ConfigureBuildup(projectile, KL.DamageSystem.ElementType.Ice, buildup);
                    var controller = (ShardbindProj)projectile.ModProjectile;
                    controller.CastActionToken = instant ? 0 : actions.CurrentActionToken;
                    controller.BindTarget(target, selectedSpawnSerial);
                }));

        float startRotation = aimDirection.ToRotation() * player.gravDir;
        return actions.StartAction(animAction,
            interruptCurrentAction: quickCastTarget != null, rotation: startRotation);
    }

    protected override object[] SkillDescriptionArgs => [SkillValueText.Damage(GetConfiguredDamage(hitCount: 1), SkillValueKind.Ice), SkillHitBalance.ShardbindFinalBuildup, (SkillHitBalance.ShardbindWetDamageMultiplier - 1f) * 100f];
}
