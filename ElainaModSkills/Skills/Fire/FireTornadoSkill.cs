using KL.ActionsSystem;
using KL.SkillSystem;
using KL.SkillSystem.SilkyUI;
using Terraria.DataStructures;
using 伊蕾娜.ElainaActions;
using 伊蕾娜.ElainaAttribute;
using 伊蕾娜.ElainaModSkills.Skills.Wind;
using 伊蕾娜.Localization;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

[SkillUIInfo(State = 8, Pixels = 300)]
public class FireTornadoSkill : ElainaSkill
{
    private static int RequiredFireLaserLevel => 27;
    public override global::System.Type[] PrerequisiteSkills => [typeof(WindTornadoSkill), typeof(FireLaserSkill)];
    public override SkillUnlockCondition UnlockCondition { get; set; } = new CompositeSkillUnlockCondition(
        StudyBook<Spellbooks.FireBookIII>(DefaultUnlockCost), RequireMastery<FireLaserSkill>(() => RequiredFireLaserLevel));

    public override string ConstellationRevealHint => SpellbookRevealHint<Spellbooks.FireBookIII>();

    protected override object[] SkillDescriptionArgs
    {
        get
        {
            int total = GetConfiguredDamage(hitCount: 1);
            return [global::System.Math.Min(FireTornado.FullHitCount, total), SkillValueText.Damage(total, SkillValueKind.Fire)];
        }
    }

    public override void Initialize()
    {
        MaxCD = 1;
        base.Initialize();
    }

    public override void ResetEffects(Player player)
    {
        base.ResetEffects(player);
    }

    protected override bool OnCast(IEntitySource source)
    {
        if (!TryGetConfiguredBalance(out var balance, hitCount: 1)) return false;
        var actions = Player.GetModPlayer<ActionModPlayer>();
        bool quick = source?.Context == nameof(Action_FireLaser);
        bool instant = quick && AshenWitch.NextPageSkill.HasPage(Player);
        AnimAction action = instant ? new Action_NextPageCast() : new Action_FireTornado { UsesQuickCastInput = quick };
        int side = CastSide(Player);
        action.AddNode(new ShootActionNode(
                instant ? 0 : Action_FireTornado.SpawnFrame,
                ModContent.ProjectileType<FireTornado>(),
                FireTornado.OpeningCenter,
                damage: balance.DamagePerHit,
                knockback: 0,
                player => Vector2.UnitX * player.direction * FireTornadoOpening.TravelSpeed));
        if (!actions.StartAction(action, rotation: side < 0 ? MathHelper.Pi : 0f)) return false;

        Player.GetModPlayer<ElainaAttributeModPlayer>().ConsumeMagicPoint(MagicPointCost);
        CurrentCD = 1;
        return base.OnCast(source);
    }

    private static int CastSide(Player player) => Main.MouseWorld.X == player.MountedCenter.X
        ? player.direction : Main.MouseWorld.X > player.MountedCenter.X ? 1 : -1;
}
