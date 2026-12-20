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
    private static float TestCooldown => 1f;
    private static float TestCost => 1f;
    internal static int ImpactDamage => 320;
    internal static int CrushDamage => 80;
    internal static int CrushCooldown => 12;
    protected override bool UsesLiveBalance => false;
    public override int MaxLevel => 1;
    public override SkillUnlockCondition UnlockCondition { get; set; } = SkillUnlockCondition.None;
    protected override object[] SkillDescriptionArgs => [SkillValueText.Damage(ImpactDamage, SkillValueKind.Ice), CrushCooldown / 60f, SkillValueText.Damage(CrushDamage, SkillValueKind.Ice)];

    public override void Initialize()
    {
        base.Initialize();
        MaxCD = TestCooldown;
        MagicPointCost = TestCost;
    }

    public override bool PreUpdateCD()
    {
        bool update = base.PreUpdateCD();
        MaxCD = TestCooldown;
        MagicPointCost = TestCost;
        return update;
    }

    public override bool CanUseSkill() => Player.whoAmI == Main.myPlayer && Stack > 0 &&
        !Player.GetModPlayer<ActionModPlayer>().HasAction && base.CanUseSkill();

    protected override bool OnCast(IEntitySource source)
    {
        if (!CanUseSkill() || !Player.GetModPlayer<ActionModPlayer>().StartAction(new Action_SimpleSlash(), false,
            Player.direction < 0 ? MathHelper.Pi : 0)) return false;
        if (!Player.GetModPlayer<ElainaAttributeModPlayer>().ConsumeMagicPoint(MagicPointCost))
        {
            Player.GetModPlayer<ActionModPlayer>().InterruptCurrentAction();
            return false;
        }
        // 重新试放只撤销自己的旧演出，不会取消其他玩家的冻结或伤害。
        int type = ModContent.ProjectileType<WinterSpire>();
        foreach (var p in Main.ActiveProjectiles)
            if (p.type == type && p.owner == Player.whoAmI) p.Kill();
        Vector2 size = Main.ScreenSize.ToVector2() / WorldScene.NormalZoom;
        int id = Projectile.NewProjectile(source ?? Player.GetSource_Misc(nameof(WinterSpireSkill)),
            Player.Center, Vector2.Zero, type, ImpactDamage, 0, Player.whoAmI, 0, size.X, size.Y);
        return id < Main.maxProjectiles && base.OnCast(source);
    }
}
