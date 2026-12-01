using KL.ActionsSystem;
using KL.SkillSystem;
using KL.SkillSystem.SilkyUI;
using Terraria.DataStructures;
using 伊蕾娜.ElainaActions;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

[SkillUIInfo(State = 8, Pixels = 300)]
public class FireTornadoSkill : ElainaSkill
{
    public override SkillUnlockCondition UnlockCondition { get; set; } =
        StudyBook<Spellbooks.FireBookIII>(DefaultUnlockCost);

    public override string ConstellationRevealHint => SpellbookRevealHint<Spellbooks.FireBookIII>();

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
        AnimAction animAction = new Action_SimpleShoot()
            .AddNode(new ShootActionNode(
                1,
                ModContent.ProjectileType<FireTornado>(),
                player => player.MountedCenter + FireTornadoOpening.CastOffset * new Vector2(CastSide(player), player.gravDir),
                damage:10,//DpsHelper.GetSkillDamage(GetType().Name,1)
                2,
                player => Vector2.UnitX * CastSide(player) * FireTornadoOpening.TravelSpeed));
        
        Player localPlayer = Main.LocalPlayer;
        localPlayer.GetModPlayer<ActionModPlayer>().StartAction(animAction);

        CurrentCD = 1;
        return base.OnCast(source);
    }

    private static int CastSide(Player player) => Main.MouseWorld.X == player.MountedCenter.X
        ? player.direction : Main.MouseWorld.X > player.MountedCenter.X ? 1 : -1;
}
