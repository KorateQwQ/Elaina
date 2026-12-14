using KL.Extensions;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

internal static class FireHitRules
{
    internal static bool IsEnemy(NPC npc) =>
        !npc.friendly && npc.life > 0 && npc.IsAttackable(dontHurtCritters: true);

    // 共享生命的体节各自承伤。按攻击实际覆盖的部位判断，受击间隔错开也算多个目标。
    internal static bool IsOnlyTarget(ModProjectile attack, NPC target)
    {
        Projectile projectile = attack.Projectile;
        foreach (NPC npc in Main.ActiveNPCs)
        {
            if (npc.whoAmI == target.whoAmI || !IsEnemy(npc))
                continue;

            Rectangle hitbox = npc.Hitbox;
            hitbox.Location = (npc.position + npc.netOffset).ToPoint();
            if (attack.Colliding(projectile.Hitbox, hitbox) == true && CombinedHooks.CanHitNPCWithProj(projectile, npc) != false)
                return false;
        }
        return true;
    }
}
