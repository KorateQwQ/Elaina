

using 伊蕾娜.ElainaModSkills.ElainaDamageClass;

namespace 伊蕾娜.ElainaModSkills.Skills;

public abstract class ElainaBasicProjectile : KLProjectile
{
    public Color NormalMagicColor = new Color(255, 160, 239);
    
    public override string Texture => "伊蕾娜/Effects/Tex/background";
    // 范围、多段共用一次转换奖励；引导普攻在每次实际付费时重新开始。
    protected void BeginConversionGroup() => Projectile.GetGlobalProjectile<KL.DamageSystem.ElementalGlobalProjectile>().BeginConversionGroup();

    public override void SetDefaults()
    {
        Projectile.DamageType = ModContent.GetInstance<ElainaBasicDamage>();

        base.SetDefaults();
    }
    
    public override void OnSpawn_AllClient()
    {
        base.OnSpawn_AllClient();
    }

    public override bool PreAI()
    {
        return base.PreAI();
    }

    public override void AI()
    {
        base.AI();
    }

    public override void PostAI()
    {
        base.PostAI();
    }
}
