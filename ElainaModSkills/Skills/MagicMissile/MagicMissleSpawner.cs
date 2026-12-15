using System;
using System.Collections.Generic;
using KL.Drawing;
using KL.Extensions;
using KL.Utils;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;
using 伊蕾娜.Managers;

namespace 伊蕾娜.ElainaModSkills.Skills.MagicMissile;

public class MagicMissleSpawner : KLProjectile
{
    enum State
    {
        Spawn,
        Normal,
        Dead
    }

    State state = State.Spawn;
    private int time = 0;
    private Vector2 traceToward;

    // 使用ai[0]来存储状态，方便外部技能读取
    // 0 = Spawn, 1 = Normal, 2 = Dead
    State CurrentState
    {
        get => (State)Projectile.ai[0];
        set => Projectile.ai[0] = (int)value;
    }
    private TrailManager.TrailHandle managedTrail;
    protected override bool SampleTrailInDrawBehind => true;

    private static Texture2D trail;
    private static Texture2D starLine;
    private static Texture2D starNoise;
    private static Effect fuzzyEdge;
    private static Texture2D circleTexture;
    private static Texture2D circleNoise;
    private static Texture2D ballTexture;
    private static Effect ballEffect;
    // 全色 Bloom 下白芯会照亮粉色外圈，给外圈的绿色通道留出余量。
    private static Vector4 BallOuterColor => DrawSystem.GetShouldBloom()
        ? new(1.08f, .34f, .84f, 1f) : new(2.16f, .93f, 1.78f, 1f);
    private static Vector4 BallCoreColor => DrawSystem.GetShouldBloom()
        ? new(1.12f, .94f, 1.06f, 1f) : new(2.16f, 2.22f, 2.18f, 1f);
    private static Vector3 StarHdrColor => DrawSystem.GetShouldBloom()
        ? new(.68f, .43f, .62f) : new(1.17f, .89f, 1.12f);
    private static float RingBrightness => DrawSystem.GetShouldBloom() ? 1.25f : 2.5f;

    public override void Load()
    {
        if (Main.netMode != NetmodeID.Server)
        {
            trail = AssetManager.GetTexture("KL/Effects/Tex/Trail/streak_026_4r");
            starLine = AssetManager.GetTexture("KL/Effects/Tex/Sparkle/ShotLine");
            starNoise = AssetManager.GetTexture("KL.Effects.Tex.voronoiOrigin");
            fuzzyEdge = AssetManager.GetEffect("KL.Effects.Content.FuzzyEdge");
            circleTexture = AssetManager.GetTexture("伊蕾娜.ElainaModSkills.Skills.MagicMissile.noi_1");
            circleNoise = AssetManager.GetTexture("KL.Effects.Tex.cellnoise");
            ballTexture = AssetManager.GetTexture("KL/Effects/Tex/水波");
            ballEffect = AssetManager.GetEffect("伊蕾娜/Effects/Content/MagicMissileEffect");
        }
        base.Load();
    }

    public override void SetDefaults()
    {
        //TrailLength = 100;
        Projectile.width = 100;
        Projectile.height = 100;
        Projectile.timeLeft = 60;
        Projectile.rotation = Main.rand.NextFloat(-3.14f, 3.14f);
        Projectile.tileCollide = false;
        Projectile.friendly = false;
        TrailLength = 20;
        TrailSampleCount = 50;

        base.SetDefaults();
    }

    public override void AI()
    {
        //Projectile.Center = Main.MouseWorld;
        //Projectile.rotation = (Projectile.Center - Owner.MountedCenter).ToRotation();
        time++;

        // 从ai[0]恢复状态
        state = CurrentState;

        switch (state)
        {
            case State.Spawn:
            {
                if(time>20)
                {
                    state = State.Normal;
                    CurrentState = state; // 同步到ai[0]
                    //time = 0;
                }
            }break;
            case State.Normal:
            {
                Projectile.timeLeft = 60;
                if (time > 1000000)
                {
                    RPC("ToDeadState",KLNetModule.NetSendType.ClientToAll);
                }
                FindTarget();
            }break;
            case State.Dead:
            {
                Projectile.velocity = Vector2.Zero;
                if(time>40)Projectile.Kill();
            }break;
        }

        if(state!=State.Dead)TraceLocation();
        base.AI();
    }

    void FindTarget()
    {
        if(!HasAuthority()||time<40)return;
        NPC npc = null;
        int id = Projectile.FindTargetWithLineOfSight(1000);
        if(id<0||id>=Main.npc.Length)return;
        npc = Main.npc[id];

        if (npc!=null&& npc.IsAttackable(true, true))
        {

            RPC("ToDeadState",KLNetModule.NetSendType.ClientToAll);
            const float missileSpeed = 30f;
            Vector2 aimPoint = PredictiveAim.GetAimPoint(Projectile.Center, npc, missileSpeed);
            Vector2 velocity = (aimPoint - Projectile.Center).SafeNormalize(Vector2.One) * missileSpeed;
            Projectile.NewProjectile(Projectile.GetSource_FromAI(), Projectile.Center, velocity, ModContent.ProjectileType<MagicMissile>(), Projectile.damage, 2);
        }
    }

    public void ToDeadState()
    {            
        time = 0;
        state = State.Dead;
        CurrentState = state; // 同步到ai[0]
        
    }

    public override bool PreDraw(ref Color lightColor)
    {
        base.PreDraw(ref lightColor);
        LayerDrawRequestSystem.RequestBloom("Elaina:MagicMissileSpawner", SkillProjectileBloom.Layer,
            SkillProjectileBloom.Timing, DrawVisual, order: SkillProjectileBloom.Body);
        return false;
    }

    void DrawVisual()
    {
        int startTime = 5;
        switch (state)
        {
            case State.Spawn:
            {
                DrawMagicBall();

                if(time>startTime)
                {
                    DrawStartStar(startTime);
                    DrawStartCircle(startTime);
                }
            }break;
            case State.Normal:
            {
                DrawStartStar(startTime);
                DrawMagicBall();

            }break;
            case State.Dead:
            {
                DrawStartStar(startTime);
                DrawStartCircle(startTime);
            }break;
        }
        EndBeginDraw();
    }
    
    private static void DrawManagedTrail((Texture2D Texture, int TimeOffset) state, Vector2[] points, float _)
    {
        if (points.Length < 2)
            return;
        TrailEffect(state.Texture, points, new Vector4(new Color(255, 100, 239, 255).ToVector3()*3.2f,1), new Color(255, 200, 239, 0).ToVector4(), 13, 0.1f, drawTimes: 1,
            uTime: new Vector2((1-state.TimeOffset%1200/40f), 0), startAlpha: 1.0f, endAlpha: 1.0f, blendState: 2);
    }
    public override void DrawBehind(int index, List<int> behindNPCsAndTiles, List<int> behindNPCs, List<int> behindProjectiles, List<int> overPlayers,
        List<int> overWiresUI)
    {
        base.DrawBehind(index, behindNPCsAndTiles, behindNPCs, behindProjectiles, overPlayers, overWiresUI);
        if (trail != null && OldCenter is { Length: > 1 })
        {
            var trailState = (
                Texture: trail,
                TimeOffset: VisualTime);

            TrailManager.CreateOrUpdateTrail(
                ref managedTrail,
                OldCenter,
                lifetime: 10,
                trailState,
                DrawManagedTrail,
                layer: SkillProjectileBloom.Layer, timing: SkillProjectileBloom.Timing,
                bloom: true, order: SkillProjectileBloom.Tail);
        }
    }
    void DrawStartStar(int start)
    {
        Texture2D line = starLine;
        Texture2D noise = starNoise;
        Effect effect = fuzzyEdge;

        int startTime = time - start;
        if(startTime>40)return;

        float progress = startTime / 20f;
        float easedProgress = 1f - (1f - progress) * (1f - progress);
        float rotation = MathHelper.Lerp(0.7f, 2.2f, easedProgress);
        if (startTime > 20f)
        {
            rotation = MathHelper.Lerp(2.2f, 2.6f, (startTime-20)/20f);
        }
        
        Color color = new Color(255, 160, 239,255);

        Vector2 totalScale =new Vector2(MathHelper.Lerp(0.35f, 1.2f, startTime / 20f),MathHelper.Lerp(0.2f, 0.2f, startTime / 20f));
        float middleHeight = 1f;
        float subHeight = 0.1f;

        // FuzzyEdge 参数：保持 + 消融效果
        Vector4 imageColor = new Vector4(StarHdrColor * MathHelper.Lerp(10.5f, 7.5f, startTime / 20f),1);

        // edgeNoiseStrength 控制消融：前 12 帧保持完整，后 8 帧慢慢消融
        float edgeNoiseStrength;
        int keepTime = 5;
        if (startTime < keepTime)
        {
            // 保持阶段：噪声强度保持很低，星星完整显示
            edgeNoiseStrength = 0.0f;
        }
        else
        {
            // 消融阶段：噪声强度从 0 增加到 0.7，使用缓动函数让消融更自然
            float fadeProgress = (startTime - keepTime) / 30f; // 0-1 的消融进度

            edgeNoiseStrength = MathHelper.Lerp(0.0f, 0.6f, 1f - (1f - fadeProgress) * (1f - fadeProgress));
        }
        Vector2 edgeNoiseScale = new Vector2(1f,0.5f);
        Vector2 edgeNoiseOffset = new Vector2(0.4f, 0);
        int edgeDirection = 0;

        // 星芒只叠加光；普通透明混合会让贴图低亮度尖端及消融残片压暗背景。
        EndBeginDraw(1,1);
        effect.SetValue("ImageColor", imageColor);
        effect.SetValue("Intensity", edgeNoiseStrength);
        effect.SetValue("NoiseOffset", new Vector2(0.0f,0));
        effect.SetValue("NoiseScale", edgeNoiseScale);
        effect.SetValue("UseErosion", true);
        effect.SetValue("Symmetric", false);

        effect.SetTexture(1, noise);
        effect.Apply();
        DrawInWorld(line,Projectile.Center,color,totalScale,Projectile.rotation+rotation);

        EndBeginDraw(1,1);
        effect.SetValue("NoiseOffset", new Vector2(0.5f,0));
        effect.Apply();

        DrawInWorld(line,Projectile.Center,color,totalScale,Projectile.rotation+rotation+3.14f/2);

    }


    void DrawStartCircle(int start)
    {
        Texture2D line = circleTexture;
        Texture2D noise = circleNoise;

        Color color = new Color(255, 160, 239,255);
        int startTime = time - start;

        float radius = MathHelper.Lerp(20, 40, startTime / 20f)*0.01f;
        float noiseStr = MathHelper.Lerp(0.0f, 0.25f, startTime / 40f);

        float count = 35 * MathHelper.Lerp(1, 0, startTime / 20f);

        float length =MathHelper.Lerp(1, 0, startTime / 20f);
        
        EndBeginDraw(1,1);
        CircleRingEffect(0.06f,outerRadius:radius,ringColor:new Vector4(color.ToVector3()*RingBrightness,1),texScale:new Vector2(0.5f,4),
            swapUV:true,noiseTex:noise,edgeNoiseStrength:noiseStr);
        DrawInWorld(line,Projectile.Center);

    }
    
    void DrawMagicBall()
    {

        Texture2D waterNoise = ballTexture;
        Effect effect = ballEffect;

        Lighting.AddLight(Projectile.Center, new Vector3(1f,0.7f,0.8f)*DrawManager.FrameTime(0.5f,1.5f,60));

        // 新的 shader 参数（根据截图）
        float circleRadius = 0.4f;
        Vector2 circleCenter = new Vector2(0.5f, 0.5f);
        float circleSoftness = 0.05f;
        float distortionStrength = 0.01f;
        Vector2 uTime = new Vector2(0f, 0f);
        float clipValue = 0.0f;

        // 设置 shader 参数
        effect.Parameters["CircleRadius"].SetValue(circleRadius);
        effect.Parameters["CircleCenter"].SetValue(circleCenter);
        effect.Parameters["CircleSoftness"].SetValue(circleSoftness);
        effect.Parameters["DistortionStrength"].SetValue(distortionStrength);
        effect.Parameters["uTime"].SetValue(new Vector2(0, VisualTime * 0.8f / 60f)); // 使用截图中的动画参数 (0.2, 0.2)
        effect.Parameters["clipValue"].SetValue(clipValue);

        //Main.graphics.GraphicsDevice.Textures[1] = headClip.Value;  // clipImage

        // Q弹缩放动画：从0放大撑开后回到0.2
        float totalScale = 0.20f;
        int startTime = time;
        if (state == State.Spawn && startTime <= 15)
        {
            float progress = startTime / 15f; // 0-1 的进度
            // 使用弹性函数：先超调到更大值，然后回弹
            float overshoot = MathF.Sin(progress * MathF.PI); // 先增大后减小
            float elastic = progress * (1f + 0.8f * overshoot); // 添加弹性效果
            totalScale = 0.20f * elastic;
        }
        
        EndBeginDraw(2, shader: effect, ss: SamplerState.LinearWrap);
        effect.Parameters["CircleColor"].SetValue(BallOuterColor);
        effect.Parameters["DistortionStrength"].SetValue(0.04f);

        DrawInWorld(waterNoise, Projectile.Center, scale: new Vector2(totalScale)*1.1f);
        
        EndBeginDraw(2, shader: effect, ss: SamplerState.LinearWrap);
        effect.Parameters["CircleColor"].SetValue(BallCoreColor);
        effect.Parameters["DistortionStrength"].SetValue(0.04f);

        DrawInWorld(waterNoise, Projectile.Center, scale: new Vector2(totalScale*0.8f));
    }
    public override void OnKill(int timeLeft)
    {
        base.OnKill(timeLeft);
    }

    void TraceLocation()
    {
        int slotIndex = (int)Projectile.ai[1] - 1;
        Vector2 target;

        if (slotIndex >= 0 && slotIndex < MultiMissileSkill.MissileCount)
        {
            // 目标使用不受玩家旋转影响的固定相对槽位，再通过速度追踪制造滞后。
            target = MultiMissileSkill.GetSlotPosition(Owner, slotIndex);
        }
        else
        {
            // 兼容没有槽位编号的其他生成方式。
            target = Owner.MountedCenter + traceToward;

            if (Owner.gravDir < 0)
            {
                Vector2 relativeOffset = traceToward;
                relativeOffset.Y = -relativeOffset.Y;
                target = Owner.MountedCenter + relativeOffset;
            }
        }

        Vector2 targetVec = target - Projectile.Center;
        float distance = targetVec.Length();
        if (distance < 1f)
        {
            Projectile.velocity = Vector2.Zero;
            return;
        }

        if (distance > 2000f)
        {
            Projectile.Center = target;
            Projectile.velocity = Vector2.Zero;
            return;
        }

        // 近距离保留滞后；相距200像素时略快于主人，避免高速移动时持续掉队。
        const float catchUpDistance = 200f;
        float catchUpSpeed = Math.Max(Owner.velocity.Length() * 1.1f, 20f);
        float speed = MathHelper.SmoothStep(1f, catchUpSpeed, Math.Min(distance / catchUpDistance, 1f));
        // 超过追赶距离后继续加速，不再把远距离速度封顶。
        speed += Math.Max(distance - catchUpDistance, 0f) * 0.1f;
        // 单次移动不越过目标，避免靠近槽位时来回抖动。
        Projectile.velocity = targetVec / distance * Math.Min(speed, distance);
    }
    public override void OnSpawn(IEntitySource source)
    {
        traceToward = Projectile.Center - Owner.MountedCenter;
        
        base.OnSpawn(source);
    }
}
