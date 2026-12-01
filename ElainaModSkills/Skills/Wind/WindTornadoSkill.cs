using KL.SkillSystem;
using KL.SkillSystem.SilkyUI;
using Terraria.DataStructures;

namespace 伊蕾娜.ElainaModSkills.Skills.Wind;

[SkillUIInfo(State = 8, Pixels = 500)]
public class WindTornadoSkill : ElainaSkill
{
    public override SkillUnlockCondition UnlockCondition { get; set; } =
        StudyBook<Spellbooks.WindBookII>(DefaultUnlockCost);

    public override string ConstellationRevealHint => SpellbookRevealHint<Spellbooks.WindBookII>();

    public override void Initialize()
    {
        MaxCD = 5;
        MaxStack = 1;
        base.Initialize();
    }

    protected override bool OnCast(IEntitySource source)
    {
        CurrentCD = 0.1f;
        Projectile.NewProjectileDirect(source, WandCenter, Vector2.Zero, ModContent.ProjectileType<WindTornado>(),
            10, 2, Player.whoAmI);
        
        return base.OnCast(source);
    }

    protected override object[] SkillDescriptionArgs => [WindSlashSkill.DiffusionDescription];

    public override bool PreUpdateCD()
    {
        return base.PreUpdateCD();
    }
    
    public override void PostDrawSkillIcon(Vector2 position, Vector2 scale,Color color, Effect effect = null)
    {
        base.PostDrawSkillIcon(position, scale,color, effect);

    }
}
