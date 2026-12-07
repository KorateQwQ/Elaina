using System;
using KL.DamageSystem;
using Terraria.ID;
using static 伊蕾娜.ElainaModSkills.Skills.Fire.FireTornadoTiming;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

public partial class FireTornado
{
    // 相对弹幕中心的世界像素，从上到下依次覆盖火冠、肩部、腰部与根部。
    private static Rectangle[] DamageBoxes =>
    [
        new(-115, -435, 230, 100),
        new(-225, -350, 450, 115),
        new(-195, -245, 390, 105),
        new(-158, -150, 316, 110),
        new(-126,  -50, 252, 315),
        new(-155,  250, 310, 130)
    ];

    private static int HitIntervalTicks => 10;
    private static int DamageTicks => Math.Min(LifetimeTicks + 1, LifetimeTicks - FadeTicks + (int)MathF.Ceiling(FadeTicks / FireFadeSpeed));
    internal static int FullHitCount => (DamageTicks + HitIntervalTicks - 1) / HitIntervalTicks;
    // 起止帧相对点火，含首帧、不含末帧。负的起始帧可让蓄力阶段提前牵引。
    private static int PullStartTick => 0;
    private static int PullEndTick => DamageTicks;
    private static float PullSpeed => 15f;          // 碰撞箱内每帧最多移动的像素数
    private static float PullOuterReach => 380f;   // 从最近的伤害箱边缘算起，牵引线性衰减至零

    private Rectangle[] damageBoxes;
    private int damageTicks;
    private int hitCount;
    private int totalDamage;
    private float frostDamageMultiplier;

    private void InitializeCombat()
    {
        damageBoxes = DamageBoxes;
        Projectile.localNPCHitCooldown = HitIntervalTicks;
        damageTicks = DamageTicks;
        hitCount = FullHitCount;
        frostDamageMultiplier = SkillHitBalance.FireTornadoFrostDamageMultiplier;
        InfusionElement = new(ElementType.Fire, SkillHitBalance.FireTornadoBuildup);
    }

    private void UpdateCombat()
    {
        int frame = time;
        if (frame >= 0 && frame < damageTicks)
        {
            int interval = Projectile.localNPCHitCooldown;
            int hitIndex = frame / interval;
            Projectile.damage = totalDamage / hitCount + (hitIndex < totalDamage % hitCount ? 1 : 0);
            if (frame % interval == 0)
                Projectile.GetGlobalProjectile<ElementalGlobalProjectile>().BeginBuildupBatch();
        }
        if (frame < PullStartTick || frame >= PullEndTick) return;

        // 与引擎本帧 Damage 使用同一个移动后原点。客户端预测位移，由服务器校正 NPC 位置。
        Vector2 center = Projectile.Center;
        if (ShouldUpdatePosition()) center += Projectile.velocity;
        foreach (NPC npc in Main.ActiveNPCs)
        {
            if (!npc.CanBeChasedBy(Projectile)) continue;
            Vector2 step = PullStep(center, npc);
            if (!npc.noTileCollide && step != Vector2.Zero)
                step = Collision.TileCollision(npc.position, step, npc.width, npc.height);
            if (step == Vector2.Zero) continue;
            npc.position += step;
            if (Main.netMode == NetmodeID.Server) npc.netUpdate = true;
        }
    }

    public override bool? CanDamage() => time >= 0 && time < damageTicks && Projectile.damage > 0 ? base.CanDamage() : false;

    public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox)
    {
        targetHitbox.Offset(-projHitbox.Center.X, -projHitbox.Center.Y);
        foreach (Rectangle box in damageBoxes)
            if (box.Intersects(targetHitbox)) return true;
        return false;
    }

    private Vector2 PullStep(Vector2 center, NPC npc)
    {
        Rectangle target = npc.Hitbox;
        target.Offset(-(int)center.X, -(int)center.Y);
        float nearestSquared = float.PositiveInfinity;
        foreach (Rectangle box in damageBoxes)
        {
            float dx = Math.Max(0, Math.Max(box.Left - target.Right, target.Left - box.Right));
            float dy = Math.Max(0, Math.Max(box.Top - target.Bottom, target.Top - box.Bottom));
            nearestSquared = Math.Min(nearestSquared, dx * dx + dy * dy);
        }
        float reach = PullOuterReach;
        if (nearestSquared > 0 && (reach <= 0f || nearestSquared >= reach * reach)) return Vector2.Zero;
        float strength = nearestSquared == 0 ? PullSpeed : PullSpeed * (1f - MathF.Sqrt(nearestSquared) / reach);
        Vector2 toCenter = center - npc.Center;
        float distance = toCenter.Length();
        return distance <= strength ? toCenter : toCenter * (strength / distance);
    }

    public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers)
    {
        if (ElementalStatusRules.IsFrozenOrFrostFractured(target))
            modifiers.SourceDamage *= frostDamageMultiplier;
        base.ModifyHitNPC(target, ref modifiers);
    }
}
