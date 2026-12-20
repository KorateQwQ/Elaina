using System;
using KL.DamageSystem.ElementalDamageClass;
using Terraria.Audio;
using Terraria.ID;
using static 伊蕾娜.ElainaModSkills.Skills.Lightning.ThunderRules;

namespace 伊蕾娜.ElainaModSkills.Skills.Lightning;

public sealed class ThunderStrike : ElainaBasicProjectile
{
    private static float ThunderVolume => .52f;
    private static float LightIntensity => 1.35f;
    internal ThunderBolt Bolt { get; private set; }
    internal int Tick => (int)Projectile.localAI[0] - 1 - DescentTicks;

    public override void SetDefaults()
    {
        base.SetDefaults();
        Projectile.DamageType = ModContent.GetInstance<ThunderDamage>();
        Projectile.width = Projectile.height = 2;
        Projectile.friendly = true;
        Projectile.tileCollide = false;
        Projectile.ignoreWater = true;
        Projectile.penetrate = -1;
        Projectile.usesLocalNPCImmunity = true;
        Projectile.localNPCHitCooldown = -1;
        Projectile.timeLeft = StrikeLifetime;
    }

    public override bool ShouldUpdatePosition() => false;
    public override bool PreDraw(ref Color lightColor) => false;
    public override bool? CanDamage() => Tick == 0 && Bolt != null && Projectile.damage > 0 ? null : false;
    public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => Bolt != null && Bolt.Hits(targetHitbox);

    public override void OnSpawn_AllClient()
    {
        // 只使用生成时同步的高度，不按当前玩家或 NPC 位置重算。
        float casterY = Projectile.ai[1], aimY = Projectile.ai[2];
        Bolt = ThunderBolt.Rent((uint)Projectile.ai[0], Projectile.Center, ThunderTerrain.StrikeTop(casterY),
            !Main.dedServ, aimY, ThunderTerrain.CollisionFrom(casterY, aimY));
    }

    public override void AI()
    {
        Projectile.localAI[0]++;
        if (Tick == 0)
        {
            // 先导放电期间液体可能刚流入，伤害和接地特效一起截断。
            Bolt.RefreshContact(!Main.dedServ);
            if (!Main.dedServ) SoundEngine.PlaySound(SoundID.Thunder with { Volume = ThunderVolume }, Bolt.End);
        }
        if (!Main.dedServ && Tick >= 0)
            Lighting.AddLight(Bolt.End, ThunderPalette.Cyan * (LightIntensity * Bolt.Size * MathF.Exp(-Tick * .16f)));
    }

    public override void OnKill(int timeLeft)
    {
        Bolt?.Return();
        Bolt = null;
    }
}
