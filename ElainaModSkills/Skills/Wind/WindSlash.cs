using System;
using KL.Drawing;
using KL.Extensions;
using KL.Utils;
using Terraria.ID;
using 伊蕾娜.ElainaModSkills.UICore;

namespace 伊蕾娜.ElainaModSkills.Skills.Wind;

public class WindSlash : ElainaBasicProjectile
{
    private static Effect windEffect;
    private static Texture2D flowTexture;

    public override void Load()
    {
        if (Main.netMode != NetmodeID.Server)
        {
            windEffect = Mod.Assets.Request<Effect>("Effects/Content/WindSlashFringe", AssetRequestMode.ImmediateLoad).Value;
            flowTexture = Mod.Assets.Request<Texture2D>("ElainaModSkills/Skills/Wind/Assets/WindSlashFlow", AssetRequestMode.ImmediateLoad).Value;
        }
        base.Load();
    }

    public override void Unload()
    {
        windEffect = null;
        flowTexture = null;
        base.Unload();
    }

    public override void SetDefaults()
    {
        InfusionElement = new(KL.DamageSystem.ElementType.Wind, SkillHitBalance.WindSlashBuildup);
        BeginConversionGroup();
        Projectile.tileCollide = false;
        Projectile.timeLeft = 600;
        Projectile.friendly = true;
        Projectile.penetrate = -1;
        Projectile.usesLocalNPCImmunity = true;
        // 每道风刃对同一敌人只结算一次，与配置中单次命中的伤害预算一致
        Projectile.localNPCHitCooldown = -1;
        base.SetDefaults();
        Projectile.DamageType = ModContent.GetInstance<KL.DamageSystem.ElementalDamageClass.WindDamage>();
    }

    public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers)
    {
        // 击退方向跟随风刃飞行方向，而不是敌人相对玩家的位置
        modifiers.HitDirectionOverride = Projectile.velocity.X >= 0 ? 1 : -1;
        base.ModifyHitNPC(target, ref modifiers);
    }

    public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox)
    {
        Vector2 toward = new Vector2(1, 0).RotatedBy(Projectile.velocity.ToRotation());
        return AABBvLineCollision(targetHitbox, Projectile.Center + toward * 100,
            Projectile.Center - toward * 100, 200);
    }

    public override void AI()
    {
        Projectile.localAI[0]++;
        Projectile.rotation = Projectile.velocity.ToRotation();
        if (HasAuthority())
        {
            CutTilesInWindHitbox();
        }
        Lighting.AddLight(Projectile.Center,new Color(255, 160, 239).ToVector3());
        base.AI();
    }

    private void CutTilesInWindHitbox()
    {
        Vector2 direction = new Vector2(1f, 0f).RotatedBy(Projectile.velocity.ToRotation());
        Vector2 widthDirection = direction.RotatedBy(MathHelper.PiOver2);
        const float collisionHalfWidth = 200f;
        const float sampleSpacing = 16f;
        int sampleCount = Math.Max(1, (int)(collisionHalfWidth / sampleSpacing));

        for (int i = 0; i <= sampleCount; i++)
        {
            float offset = MathHelper.Lerp(-collisionHalfWidth, collisionHalfWidth, i / (float)sampleCount);
            CutTile(Projectile.Center + widthDirection * offset, true);
        }
    }

    public override void DrawBehind(int index, List<int> behindNPCsAndTiles, List<int> behindNPCs, List<int> behindProjectiles, List<int> overPlayers,
        List<int> overWiresUI)
    {
        LayerDrawRequestSystem.RequestBloom(GetType().FullName, SkillProjectileBloom.Layer,
            SkillProjectileBloom.Timing, DrawTail, order: SkillProjectileBloom.Tail);
        LayerDrawRequestSystem.RequestBloom(GetType().FullName, SkillProjectileBloom.Layer,
            SkillProjectileBloom.Timing, DrawWind, order: SkillProjectileBloom.Body);

        base.DrawBehind(index, behindNPCsAndTiles, behindNPCs, behindProjectiles, overPlayers, overWiresUI);
    }

    private void DrawTail() => DrawLayer(true);
    private void DrawWind() => DrawLayer(false);

    private void DrawLayer(bool tail)
    {
        SpriteBatch batch = Main.spriteBatch;
        var state = UIBatch.Capture(batch);
        batch.End();
        WindSlashDrawing.Draw(batch.GraphicsDevice, windEffect, flowTexture, state.Transform,
            Projectile.Center - Main.screenPosition, Projectile.velocity.ToRotation(),
            Projectile.localAI[0], Projectile.identity, tail);
        state.Begin(batch);
    }
}
