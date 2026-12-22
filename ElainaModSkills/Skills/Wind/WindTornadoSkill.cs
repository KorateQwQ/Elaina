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

    protected override bool OnCast(IEntitySource source)
    {
        if (!TryGetConfiguredBalance(out var balance) || !Player.GetModPlayer<ElainaAttribute.ElainaAttributeModPlayer>()
            .ConsumeMagicPoint(balance.Investment.Cost)) return false;
        Projectile.NewProjectileDirect(source, WandCenter, Vector2.Zero, ModContent.ProjectileType<WindTornado>(),
            balance.DamagePerHit, 2, Player.whoAmI);
        
        return base.OnCast(source);
    }

    protected override DamageClass SkillDamageClass => ModContent.GetInstance<KL.DamageSystem.ElementalDamageClass.WindDamage>();
    protected override object[] SkillDescriptionArgs => [ConfiguredDamageText(SkillValueKind.Wind), SkillHitBalance.WindTornadoBuildup];

}
