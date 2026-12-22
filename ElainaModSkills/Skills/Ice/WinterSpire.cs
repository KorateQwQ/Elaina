using System;
using System.IO;
using KL.DamageSystem;
using KL.DamageSystem.ElementalDamageClass;
using KL.Drawing;
using KL.Extensions;
using Terraria.ID;
using Terraria.ModLoader.IO;

namespace 伊蕾娜.ElainaModSkills.Skills.Ice;

public sealed class WinterSpire : ModProjectile, IWorldScene
{
    public override string Texture => "伊蕾娜/ElainaModSkills/Skills/Ice/WinterSpireSkill";
    internal int Age => (int)Projectile.ai[0];
    private Player Caster => Main.player[Projectile.owner];
    private Vector2 landing;
    private bool locked;
    private bool initialized;
    private int impactDamage;
    private int crushDamage;
    private Vector2 origin, extent;
    private int tick;
    private static int CacheWarmup => 12;
    private static int LockLead => 12;
    private static Color Ambient => new(140, 182, 219);
    private static float DistantZoom => .65f;
    private static float CrushZoom => .9f;
    private static int MaxExtent => 8192;
    private Rectangle Area
    {
        get
        {
            int w = Math.Clamp((int)Projectile.ai[1], 1, MaxExtent);
            int h = Math.Clamp((int)Projectile.ai[2], 1, MaxExtent);
            return new((int)Projectile.Center.X - w / 2, (int)Projectile.Center.Y - h / 2, w, h);
        }
    }

    public override void SetDefaults()
    {
        Projectile.width = Projectile.height = 2;
        Projectile.netImportant = true;
        Projectile.tileCollide = false;
        Projectile.ignoreWater = true;
        Projectile.penetrate = -1;
        Projectile.usesLocalNPCImmunity = true;
        Projectile.localNPCHitCooldown = WinterSpireSkill.CrushCooldown;
        Projectile.timeLeft = SpireTimeline.Length + 1;
        Projectile.DamageType = ModContent.GetInstance<IceDamage>();
    }

    public override bool? CanDamage() => false;
    public override void OnSpawn(Terraria.DataStructures.IEntitySource source)
    {
        if (Main.netMode == NetmodeID.SinglePlayer) Snapshot(Projectile.damage);
    }

    private void Snapshot(int damage)
    {
        impactDamage = damage;
        crushDamage = WinterSpireSkill.CrushDamage(damage);
    }
    public override bool ShouldUpdatePosition() => false;
    public override bool PreDraw(ref Color lightColor) => false;
    public override void SendExtraAI(BinaryWriter writer)
    {
        writer.Write(locked);
        if (locked) writer.WriteVector2(landing);
    }
    public override void ReceiveExtraAI(BinaryReader reader)
    {
        bool hasLanding = reader.ReadBoolean();
        var point = hasLanding ? reader.ReadVector2() : default;
        if (Main.netMode == NetmodeID.Server)
        {
            // 客户端首次提交视野，后续弹幕同步不可移动作用域、改写落点、跳帧或重复触发冲击。
            if (!initialized)
            {
                origin = Projectile.Center;
                Snapshot(SkillBalanceSystem.GetPlayerDamage(Caster, nameof(WinterSpireSkill), 1,
                    ModContent.GetInstance<ElainaDamageClass.ElainaBasicDamage>()));
                extent = new(Math.Clamp((int)Projectile.ai[1], 1, MaxExtent), Math.Clamp((int)Projectile.ai[2], 1, MaxExtent));
                initialized = true;
            }
            Projectile.Center = origin;
            Projectile.velocity = Vector2.Zero;
            Projectile.ai[0] = tick;
            Projectile.ai[1] = extent.X;
            Projectile.ai[2] = extent.Y;
            Projectile.damage = impactDamage;
        }
        else
        {
            locked = hasLanding;
            landing = point;
        }
        Projectile.timeLeft = Math.Max(1, SpireTimeline.Length + 1 - Age);
    }

    private bool Alive => Projectile.owner < Main.maxPlayers && Caster.active && !Caster.dead;

    internal void Freeze()
    {
        // NPC 先于弹幕更新。冰原切镜只恢复绘制，完全白屏才解除控制。
        int next = Age + 1;
        if (!Alive || next < SpireTimeline.Lift || next >= SpireTimeline.White) return;
        var area = Area;
        foreach (NPC npc in Main.ActiveNPCs)
            if (npc.life > 0 && area.Intersects(npc.Hitbox))
                ForcedFreeze.Request(npc, SpireTimeline.White - next, Projectile.owner);
    }

    private void LockLanding()
    {
        // 空中镜头收尾时，优先选择原画面中心附近的首领部位。之后绝不追踪移动的目标。
        var area = Area;
        landing = Projectile.Center;
        float best = float.MaxValue;
        foreach (var npc in Main.ActiveNPCs)
        {
            if (!area.Intersects(npc.Hitbox) || !npc.CanBeChasedBy(Projectile)) continue;
            float score = Vector2.DistanceSquared(npc.Center, Projectile.Center);
            if (npc.GetElementAnchorNPC().boss) score -= (float)area.Width * area.Width + (float)area.Height * area.Height;
            if (score >= best) continue;
            best = score;
            landing = npc.Bottom;
        }
        locked = true;
        if (Main.netMode == NetmodeID.Server)
            NetMessage.SendData(MessageID.SyncProjectile, number: Projectile.whoAmI);
    }

    private void Crush(bool impact)
    {
        var area = Area;
        Span<bool> hit = stackalloc bool[Main.maxNPCs];
        hit.Clear();
        foreach (var npc in Main.ActiveNPCs)
        {
            if (!area.Intersects(npc.Hitbox) || npc.friendly || npc.dontTakeDamage || npc.immortal || npc.life <= 0 || npc.CountsAsACritter) continue;
            int group = npc.GetRealNpc() is { active: true } root ? root.whoAmI : npc.whoAmI;
            // 由原版在每次 AI 前递减本弹幕的免疫表。每个血条独立计时，重击不读写冷却。
            bool ready = Projectile.localNPCImmunity[group] == 0;
            if (hit[group] || !ready && !impact) continue;
            hit[group] = true;
            int direction = Math.Sign(npc.Center.X - landing.X);
            if (impact) Caster.ApplyDamageToNPC(npc, Projectile.damage, 0, direction, damageType: Projectile.DamageType);
            if (ready && npc.active && npc.life > 0 && Main.npc[group].active && Main.npc[group].life > 0)
            {
                Projectile.localNPCImmunity[group] = Projectile.localNPCHitCooldown;
                Caster.ApplyDamageToNPC(npc, crushDamage, 0, direction, damageType: Projectile.DamageType);
            }
        }
    }

    public override void AI()
    {
        if (!Alive || Age >= SpireTimeline.Length - 1)
        {
            Projectile.Kill();
            return;
        }
        Projectile.ai[0]++;
        if (Main.netMode == NetmodeID.MultiplayerClient) return;
        tick = Age;
        if (!locked && Age >= SpireTimeline.Cut - LockLead) LockLanding();
        if (Age >= SpireTimeline.Contact && Age < SpireTimeline.White) Crush(SpireTimeline.Hit(Age));
    }

    public bool VisibleTo(Player viewer) => Alive && !viewer.dead && Area.Intersects(viewer.Hitbox);
    public WorldDrawMask Hidden => SpireTimeline.Aerial(Age) ? WorldDrawMask.AllWorld :
        SpireTimeline.Field(Age) ? WorldDrawMask.Environment : WorldDrawMask.None;
    public bool SuspendEnvironmentCache => Hidden != WorldDrawMask.None && Age < SpireTimeline.White - CacheWarmup;
    public Color MinimumLight => SpireTimeline.Field(Age) ? Ambient : Color.Black;
    public bool ComposesRadialBlur => Hidden != WorldDrawMask.None;
    private static WinterSpireSystem System => ModContent.GetInstance<WinterSpireSystem>();
    public SceneCamera? Camera
    {
        get
        {
            if (Age < SpireTimeline.Lift)
            {
                var move = SpireTimeline.Ascent(Age);
                var focus = Vector2.Lerp(Main.screenPosition + Main.ScreenSize.ToVector2() / 2, Projectile.Center, move.Follow);
                return new(focus - Vector2.UnitY * (move.Height * Main.screenHeight / WorldScene.NormalZoom.Y), new(.5f), move.Zoom);
            }
            if (!SpireTimeline.Field(Age)) return null;
            var frame = System.Renderer.Frame(Age);
            float zoom = MathHelper.Lerp(DistantZoom, CrushZoom, MathHelper.Clamp((frame.Cam.Z - .725f) / .52f, 0, 1));
            return new(locked ? landing : Projectile.Center, frame.Pivot(SpireRenderer.Aspect(Main.screenWidth, Main.screenHeight)), zoom);
        }
    }

    public void DrawBackdrop(SpriteBatch batch) => System.Renderer.Background(batch, Age, false);
    public void DrawTerrain(SpriteBatch batch) => System.Renderer.Background(batch, Age, true);
    public void Composite(SpriteBatch batch, RenderTarget2D scene)
    {
        var blur = DrawSystem.StrongestRadialBlur(out float strength);
        var other = blur != null && SpireTimeline.Field(Age)
            ? new Vector4(blur.Position.GetScreenPosition() / Main.ScreenSize.ToVector2(), strength, blur.Iterations) : default;
        System.Renderer.Draw(batch, scene, Age, other, Projectile.Center.GetScreenPosition() / Main.ScreenSize.ToVector2());
    }
}

public sealed class WinterSpireControl : ModSystem
{
    public override void PreUpdateNPCs()
    {
        if (Main.netMode == NetmodeID.MultiplayerClient) return;
        foreach (var p in Main.ActiveProjectiles)
            if (p.ModProjectile is WinterSpire spire) spire.Freeze();
    }
}
