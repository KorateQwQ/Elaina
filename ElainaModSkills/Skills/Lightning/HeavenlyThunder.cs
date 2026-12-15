using System;
using Terraria.Audio;
using Terraria.ID;
using static 伊蕾娜.ElainaModSkills.Skills.Lightning.ThunderRules;

namespace 伊蕾娜.ElainaModSkills.Skills.Lightning;

// ai[0] 为起手时快照的持续帧数，ai[1] 为已走帧数。独立于持杖动作，延迟加入也不重播星爆。
public sealed class HeavenlyThunder : ElainaBasicProjectile
{
    private int nextStrike;
    internal int Age => (int)Projectile.ai[1] - 1;
    internal Vector2 BurstCenter { get; private set; }
    internal float StormStrength => Darkness(Age / 60f, (Projectile.ai[0] - Age) / 60f);

    public override void SetDefaults()
    {
        base.SetDefaults();
        Projectile.width = Projectile.height = 2;
        Projectile.tileCollide = false;
        Projectile.ignoreWater = true;
        Projectile.netImportant = true;
        Projectile.penetrate = -1;
        Projectile.timeLeft = DurationTicks;
    }

    public override bool ShouldUpdatePosition() => false;
    public override bool? CanDamage() => false;
    public override bool PreDraw(ref Color lightColor) => false;

    public override void OnSpawn_AllClient()
    {
        BurstCenter = Projectile.Center;
        Projectile.timeLeft = Math.Max(1, (int)(Projectile.ai[0] - Projectile.ai[1]));
        nextStrike = Math.Max(0, FirstStrikeTicks - DescentTicks);
        if (!Main.dedServ && Projectile.ai[1] == 0)
            SoundEngine.PlaySound(SoundID.Item122 with { Volume = BurstVolume }, BurstCenter);
    }

    private static float BurstVolume => .56f;
    public override void AI()
    {
        if (!Owner.active || Owner.dead)
        {
            Projectile.Kill();
            return;
        }
        Projectile.ai[1]++;
        if (Age >= ThunderOpening.BurstLife * 60f) Projectile.Center = Owner.MountedCenter;
        // 只有拥有者排程、选点和发包。每一道都独立抽下一道的间隔。
        if (!HasAuthority() || Age < nextStrike || Projectile.timeLeft <= DescentTicks) return;
        nextStrike = Age + Interval(Main.rand.NextFloat());
        Vector2 center = Owner.MountedCenter;
        float x = Math.Clamp(center.X + Main.rand.NextFloat(-HorizontalReach, HorizontalReach), 16f, (Main.maxTilesX - 1) * 16f);
        float top = Math.Max(0, center.Y - AboveCaster);
        float bottom = Math.Min((Main.maxTilesY - 1) * 16f, center.Y + BelowCaster);
        float y = ThunderTerrain.Surface(x, top, bottom);
        if (y <= top) return;
        // 同步浮点数能无损表示的种子，所有端据此重建粗细、倾角和分支。
        Projectile.NewProjectile(Projectile.GetSource_FromThis(), new Vector2(x, y), Vector2.Zero,
            ModContent.ProjectileType<ThunderStrike>(), Projectile.damage, 0, Projectile.owner,
            Main.rand.Next(1, 1 << 24), top, Math.Min(StrikeLifetime, Projectile.timeLeft));
    }
}
