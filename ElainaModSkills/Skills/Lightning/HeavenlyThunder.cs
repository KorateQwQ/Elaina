using System;
using KL.DamageSystem;
using KL.Extensions;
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
        float top = Math.Max(0, center.Y - AboveCaster);
        float bottom = Math.Min((Main.maxTilesY - 1) * 16f, center.Y + BelowCaster);
        var (end, aimY) = Main.rand.NextFloat() < LockChance ? PickTarget(center.X, top, bottom) : default;
        if (aimY == 0)
        {
            float x = Math.Clamp(center.X + Main.rand.NextFloat(-HorizontalReach, HorizontalReach), 16f, (Main.maxTilesX - 1) * 16f);
            end = new(x, ThunderTerrain.Surface(x, top, bottom));
            if (end.Y <= top) return;
        }
        // 途经点与落点同列。同步种子和高度即可，不让其他端按各自的 NPC 位置重新瞄准。
        Projectile.NewProjectile(Projectile.GetSource_FromThis(), end, Vector2.Zero,
            ModContent.ProjectileType<ThunderStrike>(), Projectile.damage, 0, Projectile.owner,
            Main.rand.Next(1, 1 << 24), top, aimY);
    }

    private (Vector2 End, float AimY) PickTarget(float centerX, float top, float bottom)
    {
        (Vector2 End, float AimY) selected = default;
        Span<double> scores = stackalloc double[Main.maxNPCs];
        scores.Clear();
        double best = 0;
        foreach (NPC npc in Main.ActiveNPCs)
        {
            if (npc.life <= 0 || !npc.CanBeChasedBy(Projectile) || Math.Abs(npc.Center.X - centerX) > HorizontalReach) continue;
            Vector2 aim = npc.Center + npc.velocity * DescentTicks;
            if (Math.Abs(aim.X - centerX) > HorizontalReach || aim.X < 16 || aim.X > (Main.maxTilesX - 1) * 16f
                || aim.Y <= top || aim.Y > bottom) continue;
            // U^(1/权重) 取最大值，等价于按权重抽一次。共享主体只抽一次，遮挡的体节不占名额。
            ref double score = ref scores[npc.GetElementAnchorNPC().whoAmI];
            if (score == 0)
            {
                double roll = 1 - Main.rand.NextDouble();
                score = WaterExposureNPC.IsWet(npc) ? Math.Pow(roll, 1d / WetTargetWeight) : roll;
            }
            // 只有可能替换当前目标时才查地形，不给每只怪都扫描整列瓦片。
            if (score <= best) continue;
            float surface = ThunderTerrain.Surface(aim.X, top, bottom);
            float head = aim.Y - npc.height * .5f;
            if (surface <= top || head >= surface) continue;
            best = score;
            float exposedCenter = (Math.Max(top, head) + Math.Min(surface, aim.Y + npc.height * .5f)) * .5f;
            selected = (new(aim.X, surface), exposedCenter);
        }
        return selected;
    }
}
