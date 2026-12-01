using System;
using KL.DamageSystem;
using KL.Utils;
using KL.Utils.Net;
using Terraria.ID;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

/// <summary>燃烧伤害与火焰领域续时。</summary>
public sealed class FireCyclePlayer : KLModPlayer
{
    public override void PostUpdateEquips() => Player.GetModPlayer<ElementalInfusionPlayer>().BurnDamage =
        Math.Max(1, Player.GetModPlayer<ElainaStatePlayer>().GetLevel() / 10);

    /// <summary>服务器（单人为本地）调用：把领域延长广播给所有端，各端同时累加。</summary>
    public void BroadcastDomainExtension(int identity, int ticks)
    {
        if (Main.netMode == NetmodeID.MultiplayerClient) return;
        RPC(nameof(ApplyDomainExtension), [identity, ticks], KLNetModule.NetSendType.ServerToAll);
    }

    public void ApplyDomainExtension(int identity, int ticks)
    {
        if (FindOwnedProjectile(identity, ModContent.ProjectileType<FireBurstDomain>())?.ModProjectile is FireBurstDomain domain)
            domain.Extend(ticks);
    }

    private Projectile FindOwnedProjectile(int identity, int type)
    {
        foreach (Projectile candidate in Main.ActiveProjectiles)
            if (candidate.owner == Player.whoAmI && candidate.identity == identity && candidate.type == type)
                return candidate;
        return null;
    }
}
