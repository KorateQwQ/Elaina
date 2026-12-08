using KL.SkillSystem;
using 伊蕾娜.Localization;
using KL.SkillSystem.SilkyUI;
using Terraria.DataStructures;

namespace 伊蕾娜.ElainaModSkills.Skills.Wind;

[SkillUIInfo(State = 8, Pixels = 500)]
public class WindTornadoSkill : ElainaSkill
{
    private static int RequiredWindSlashLevel => 10;
    public override global::System.Type[] PrerequisiteSkills => [typeof(WindSlashSkill)];
    public override SkillUnlockCondition UnlockCondition { get; set; } = new CompositeSkillUnlockCondition(
        StudyBook<Spellbooks.WindBookII>(DefaultUnlockCost), RequireMastery<WindSlashSkill>(() => RequiredWindSlashLevel));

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
            HitDamage, 2, Player.whoAmI);
        
        return base.OnCast(source);
    }

    protected override DamageClass SkillDamageClass => ModContent.GetInstance<KL.DamageSystem.ElementalDamageClass.WindDamage>();
    private static int BaseHitDamage => 10;
    private int HitDamage => global::System.Math.Max(1, (int)Player.GetTotalDamage(SkillDamageClass).ApplyTo(BaseHitDamage));
    protected override object[] SkillDescriptionArgs => [SkillValueText.Damage(HitDamage, SkillValueKind.Wind), SkillHitBalance.WindTornadoBuildup];

    public override bool PreUpdateCD()
    {
        return base.PreUpdateCD();
    }
    
    public override void PostDrawSkillIcon(Vector2 position, Vector2 scale,Color color, Effect effect = null)
    {
        base.PostDrawSkillIcon(position, scale,color, effect);

    }
}
