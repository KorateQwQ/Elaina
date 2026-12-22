using System;
using KL.ActionsSystem;
using KL.Drawing;
using KL.SkillSystem;
using KL.SkillSystem.SilkyUI;
using Terraria.DataStructures;
using 伊蕾娜.ElainaActions;
using 伊蕾娜.ElainaAttribute;
using 伊蕾娜.Localization;

namespace 伊蕾娜.ElainaModSkills.Skills.Ice;

[SkillUIInfo(State = 19, Pixels = 780)]
public sealed class WinterSpireSkill : ElainaSkill
{
    private static int StageCap => 90;
    private static int UnlockLevel => 86;
    internal static double CrushRatio => .25;
    internal static int CrushDamage(int impact) => SkillBalanceConfig.ToHitDamage(impact * CrushRatio);
    internal static int CrushCooldown => 12;
    public override int MaxLevel => 1;
    public override SkillUnlockCondition UnlockCondition { get; set; } = new CompositeSkillUnlockCondition(
        DefaultUnlockCost, RequireConfiguredCharacterLevelCap(nameof(WinterSpireSkill), StageCap),
        RequireConfiguredCharacterLevel(nameof(WinterSpireSkill), UnlockLevel));
    public override string ConstellationRevealHint => CharacterLevelCapRevealHint(nameof(WinterSpireSkill), StageCap);
    protected override object[] SkillDescriptionArgs
    {
        get
        {
            TryGetConfiguredBalance(out var balance);
            int total = balance?.DamagePerHit ?? 0, fixedPart = balance?.FixedDamagePerHit ?? 0;
            double bonus = balance?.Investment.DamageBonusPercent ?? 0;
            return [SkillValueText.Damage(total, SkillValueKind.Ice, fixedPart, bonus), CrushCooldown / 60f,
                SkillValueText.Damage(CrushDamage(total), SkillValueKind.Ice, CrushDamage(fixedPart), bonus)];
        }
    }

    public override bool CanUseSkill() => Player.whoAmI == Main.myPlayer && Stack > 0 &&
        !Player.GetModPlayer<ActionModPlayer>().HasAction && base.CanUseSkill();

    protected override bool OnCast(IEntitySource source)
    {
        if (!CanUseSkill() || !TryGetConfiguredBalance(out var balance) || !Player.GetModPlayer<ActionModPlayer>().StartAction(new Action_SimpleSlash(), false,
            Player.direction < 0 ? MathHelper.Pi : 0)) return false;
        if (!PayCast(Player.GetModPlayer<ActionModPlayer>(), balance)) return false;
        // 重新试放只撤销自己的旧演出，不会取消其他玩家的冻结或伤害。
        int type = ModContent.ProjectileType<WinterSpire>();
        foreach (var p in Main.ActiveProjectiles)
            if (p.type == type && p.owner == Player.whoAmI) p.Kill();
        Vector2 size = Main.ScreenSize.ToVector2() / WorldScene.NormalZoom;
        int id = Projectile.NewProjectile(source ?? Player.GetSource_Misc(nameof(WinterSpireSkill)),
            Player.Center, Vector2.Zero, type, balance.DamagePerHit, 0, Player.whoAmI, 0, size.X, size.Y);
        return id < Main.maxProjectiles && base.OnCast(source);
    }
}
