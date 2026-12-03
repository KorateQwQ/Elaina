using KL.Drawing;
using KL.Extensions;
using 伊蕾娜.Managers;
using DrawHelper = 伊蕾娜.Managers.DrawHelper;
using static 伊蕾娜.ElainaModSkills.Skills.Fire.FireTornadoTiming;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

public class FireTornado : ElainaBasicProjectile
{
    float tornadoScale = 1f;
    float totalFadeTime = 0;
    int Age => (int)Projectile.ai[0];
    int GatherDuration => (int)Projectile.ai[1];
    int time => Age - GatherDuration;
    bool burstPlayed;
    FireTornadoAirflow openingFlow;
    FireTornadoOpening.Flight[] openingFlights;
    // 龙卷主体中形状相同的四层共用，合并为一次绘制
    private readonly TornadoLayerShape bodyShape = new()
    {
        CameraZ = 2.5f,
        DrawScale = new Vector2(0.4f),
        RotationSpeed = -1.4f,
        HorizontalFadeRange = 0.02f,
        VerticalFadeRange = 0.1f,
        MaxInset = 0.25f,
        BezierP0 = new Vector2(-5, 0),
        BezierP1 = new Vector2(2.85f, 0.45f),
        BezierP2 = new Vector2(3f, 0.95f),
        BezierP3 = new Vector2(-8, 1),
        DisplaceNoiseScale = new Vector2(1.1f),
        DisplaceAmount = 0.05f,
        DisplaceNoiseBias = 0,
        DisplaceNoiseContrast = 1,
        DisplaceNoiseSpeed = new Vector2(-0.3f),
        //消融时火焰层边缘烧出亮橙色
        DissolveEdgeWidth = 0.04f,
        DissolveEdgeColor = new Vector4(1.3f, 0.5f, 0.1f, 1),
    };
    //火星生成的小数累计（仅客户端视觉，火星本身是 FireTornadoSparkDust，生命周期独立于弹幕）
    private float sparkCarry;
    private FireTornadoButterfly.Layout butterflyLayout;

    // 散场时火焰先烧尽，再消融暗色条带和碎片。
    private static float FireFadeSpeed => 1.8f;
    private static float DarkFadeDelay => .35f;

    public override void SetDefaults()
    {
        Projectile.timeLeft = FireTornadoOpening.GatherTicks + LifetimeTicks;
        base.SetDefaults();
    }

    public override void OnSpawn_AllClient()
    {
        // 首帧取样，之后随弹幕同步。
        if (GatherDuration == 0) Projectile.ai[1] = FireTornadoOpening.GatherTicks;
        if (Age == 0) Projectile.timeLeft = GatherDuration + LifetimeTicks;
        base.OnSpawn_AllClient();
    }

    public override void SendExtraAI(global::System.IO.BinaryWriter writer)
    {
        base.SendExtraAI(writer);
        writer.Write(Projectile.timeLeft);
    }

    public override void ReceiveExtraAI(global::System.IO.BinaryReader reader)
    {
        base.ReceiveExtraAI(reader);
        Projectile.timeLeft = reader.ReadInt32();
    }

    public override bool ShouldUpdatePosition() => time >= 0 && GatherDuration > 0;
    public override bool? CanDamage() => time < 0 || GatherDuration == 0 ? false : base.CanDamage();

    public override void AI()
    {
        Projectile.ai[0]++;
        base.AI();
        if (time < 0)
        {
            if (!Main.dedServ) openingFlights ??= FireTornadoOpening.CreateFlights(global::System.Random.Shared);
            return;
        }
        totalFadeTime = MathHelper.Clamp((FadeTicks + 1f - Projectile.timeLeft) / FadeTicks, 0, 1);
        if (!Main.dedServ)
        {
            if (time == 0 && !burstPlayed)
            {
                burstPlayed = true;
                float impact = MathHelper.SmoothStep(1, 0, Vector2.Distance(Main.LocalPlayer.Center, Projectile.Center) / FireTornadoOpening.CameraRange);
                if (impact > 0)
                {
                    ShakeScreen(Projectile.Center, new Vector2(Projectile.velocity.X < 0 ? -.8f : .8f, -.6f),
                        FireTornadoOpening.ShakeStrength * impact, FireTornadoOpening.ShakeFrequency, FireTornadoOpening.ShakeTicks);
                    CreateRadialBlur(Projectile.Center, FireTornadoOpening.BlurStrength * impact, FireTornadoOpening.BlurTicks,
                        iteration: FireTornadoOpening.BlurSamples);
                }
            }
            // 首次客户端 AI 也是远端同步生成的龙卷的取样入口。
            butterflyLayout ??= new FireTornadoButterfly.Layout(FireButterflyTuning.Capture());
            //生成量随火焰显现程度变化，淡出时停止生成，已有火星继续飞散
            sparkCarry += FireTornadoSparks.SpawnPerFrame * (1 - FireFadeProgress());
            for (; sparkCarry >= 1; sparkCarry--)
                FireTornadoSparkDust.Emit(Projectile, tornadoScale);
            int count = FireTornadoButterfly.Emissions(butterflyLayout.Settings, time + FadeTicks, Projectile.timeLeft, FadeTicks, out int first);
            for (int i = 0; i < count; i++)
                FireTornadoButterflyDust.Emit(Projectile, tornadoScale, first+i, butterflyLayout);
        }
    }

    //绘制请求在 DrawBehind 中提交
    public override bool PreDraw(ref Color lightColor)
    {
        return false;
    }

    private void DrawVisual()
    {
        Asset<Texture2D> wind = ModContent.Request<Texture2D>("KL/Effects/Tex/Wind/Eff_Noise_57");
        Asset<Texture2D> wind1 = ModContent.Request<Texture2D>("KL/Effects/Tex/Wind/wind1");
        Asset<Texture2D> wind2 = ModContent.Request<Texture2D>("KL/Effects/Tex/Wind/wind2");
        Asset<Texture2D> wind3 = ModContent.Request<Texture2D>("KL/Effects/Tex/Wind/Eff_Noise_705");

        Asset<Texture2D> cellnoise = ModContent.Request<Texture2D>("KL/Effects/Tex/cellnoise");
        Asset<Texture2D> FireNoi = ModContent.Request<Texture2D>("KL/Effects/Tex/Noise/Chap04_Eff_A203_WaterEffect_04");
        Asset<Texture2D> waterNoi = ModContent.Request<Texture2D>("KL/Effects/Tex/水波");
        Asset<Texture2D> displaceNoi = ModContent.Request<Texture2D>("KL/Effects/Tex/Noise/Eff_Noise_20");

        Asset<Texture2D> voronoiOrigin = ModContent.Request<Texture2D>("KL/Effects/Tex/voronoiOrigin");
        Vector2 windSlashOffset = new Vector2(0, 400);
        float totalTilt = -0.1f;
        float rotTime =time / 60f+0.5f;
        Asset<Texture2D> windSlash = ModContent.Request<Texture2D>("KL/Effects/Tex/222545rguggggwbpjh1j9h");
        //rotTime = 0;

        float slashRotation = rotTime * 7;
        float slashFadeTime = DrawManager.FrameTime(0.2f, 0.5f, 30, time);
        float slashHeight =  DrawManager.FrameTime(0.8f, 1.8f, 30, time);
        float slashWidth =  0.04f;

        if (Projectile.GetCurrentDrawLayer() == DrawSystem.DrawLayer.BehindNPCsAndTiles)
        {
            //底层环绕slash（亮色 Additive 层 + 暗色描边层，一次绘制）
            DrawSlash(windSlash.Value, windSlashOffset, slashRotation, slashFadeTime, slashWidth, slashHeight, true);
            EndBeginDraw();
            return;
        }


        float light = 1.0f;
        if (Projectile.timeLeft < 30) light = MathHelper.Lerp(1.0f, 1.0f, Projectile.timeLeft / 30f);

        //KL 合成到场景时各通道超过 1 会被单独截断，高亮乘数过大时橙色会烧成淡黄白，调色可用 Tools/FireTornadoLookPreview 预览。
        //底层垫色（防止画面过曝）+ 旋风 + 高亮旋风，形状相同，合并为一次绘制。
        //高亮旋风原本是 Additive，与之后的高亮残片同为 Additive，顺序可交换。
        bodyShape.Time = rotTime;
        bodyShape.NoiseTexture = displaceNoi.Value;
        bodyShape.DissolveTexture = PerLinNoiseX;
        bodyShape.DissolveThreshold = GetFireDissolveAmount();
        //火焰色带：按贴图亮度从烟熏暗棕过渡到深红、橙、黄，避免单一颜色的平涂色块
        bodyShape.RampTexture = ModContent.Request<Texture2D>("伊蕾娜/ElainaModSkills/Skills/Fire/FireTornadoFireRamp",
            AssetRequestMode.ImmediateLoad).Value;
        //淡入淡出只靠消融，颜色不随 totalFadeTime 变淡，否则主体会变成半透明的灰橙色
        EndBeginDraw(0,1,ss:SamplerState.LinearWrap);
        DrawTornadoLayers(Projectile.Center, bodyShape, [
            new TornadoLayer(waterNoi.Value, new Color(255,90,35,255), new Vector2(1.2f,2.3f)*2.0f) { UseRForAlpha = true, Tilt = 1.0f, BurnEdge = true },
            new TornadoLayer(wind1.Value, Color.White, new Vector2(1.2f,2.3f)*2.0f) { Tilt = 1.0f, RampGain = 0.7f, BurnEdge = true },
            new TornadoLayer(waterNoi.Value, Color.White, new Vector2(1.3f,2.3f)*2.0f) { Tilt = 2.0f, RampGain = 0.8f, BurnEdge = true },
            new TornadoLayer(wind1.Value, new Color(255,80,20,255), new Vector2(1.3f,2.3f)*2.0f) { EffectColor = new Vector4(1.2f*light), Tilt = 1.0f, Additive = true, BurnEdge = true },
        ]);

        //高亮残片
        EndBeginDraw(1,1,ss:SamplerState.LinearWrap);
        TornadoEffect(new Vector4(2.4f*light),true, rotTime,2.5f,new Vector2(0.4f),-0.4f,new Vector2(1),1.5f,horizontalFadeRange:0.02f,verticalFadeRange:0.02f,
            maxInset:0.25f,bezierP0:new Vector2(-5,0),bezierP1:new Vector2(1.85f,0.45f),bezierP2:new Vector2(1f,0.95f),bezierP3:new Vector2(-5,1),
            dissolveTex:PerLinNoiseX,dissolveTexTiling:new Vector2(0.5f),dissolveThreshold:GetFireDissolveAmount(0.5f),dissolveEdgeWidth:0.00f,
            noiseTex:displaceNoi.Value,displaceNoiseScale:new Vector2(1.1f),displaceAmount:0.05f,displaceNoiseBias:0,displaceNoiseContrast:1,displaceNoiseSpeed:new Vector2(-0.3f));
        
        DrawInWorld(cellnoise.Value,Projectile.Center+new Vector2(-0,0),color: new Color(255,95,25,255),new Vector2(0.4f,1.2f)*1.6f);

        //外圈黑色条带：消融边用高于 Bloom 阈值的窄亮边，表现被火风溶解的石块
        EndBeginDraw(2,1,ss:SamplerState.LinearWrap);
        TornadoEffect(new Vector4(1.0f),false,  rotTime,2.5f,new Vector2(0.4f),-0.5f,new Vector2(2.0f),1.4f,horizontalFadeRange:0.00f,verticalFadeRange:0.05f,
            maxInset:0.25f,bezierP0:new Vector2(-5,0),bezierP1:new Vector2(2.85f,0.45f),bezierP2:new Vector2(3f,0.95f),bezierP3:new Vector2(-10,1),
            dissolveTex:PerLinNoiseX,dissolveTexTiling:new Vector2(1),dissolveThreshold:GetDarkDissolveAmount(0.3f),dissolveEdgeColor:new Vector4(7*light,2.4f*light,0.4f,1),dissolveEdgeWidth:0.018f,
            noiseTex:displaceNoi.Value,displaceNoiseScale:new Vector2(1.1f),displaceAmount:0.05f,displaceNoiseBias:0,displaceNoiseContrast:1,displaceNoiseSpeed:new Vector2(-0.3f));
        
        DrawInWorld(wind3.Value,Projectile.Center+new Vector2(-0,0),color: new Color(50,20,0,255),new Vector2(1.2f,2.3f)*0.6f);


        //黑色石头粒子
        TornadoEffect(new Vector4(1),false,  rotTime,2.5f,new Vector2(0.4f),-0.9f,new Vector2(1.2f),1.5f,horizontalFadeRange:0.00f,verticalFadeRange:0.05f,
            maxInset:0.25f,bezierP0:new Vector2(-2.5f,0),bezierP1:new Vector2(2.85f,0.45f),bezierP2:new Vector2(3f,0.95f),bezierP3:new Vector2(-10,1),
            dissolveTex:PerLinNoiseX,dissolveTexTiling:new Vector2(1),dissolveThreshold:GetDarkDissolveAmount(0.6f),dissolveEdgeColor:new Vector4(5*light,1.7f*light,0.3f,1),dissolveEdgeWidth:0.018f,
            noiseTex:displaceNoi.Value,displaceNoiseScale:new Vector2(1.1f),displaceAmount:0.05f,displaceNoiseBias:0,displaceNoiseContrast:1,displaceNoiseSpeed:new Vector2(-0.3f));
        
        DrawInWorld(PerLinNoiseX,Projectile.Center+new Vector2(-0,0),color: new Color(20,10,0,255),new Vector2(2.0f,2.3f)*1.0f);
        
        
        //绘制底部最外图层气流圈
        DrawSlash(windSlash.Value, windSlashOffset, slashRotation, slashFadeTime, slashWidth, slashHeight, false);

        
        EndBeginDraw();
        EndBeginDraw();

        return;
    }

    // 气流圈的亮色 Additive 层与暗色层形状相同，开启 Bloom 时用 SphereDualLayerEffect 一次绘制
    private void DrawSlash(Texture2D windSlash, Vector2 offset, float slashRotation, float slashFadeTime, float slashWidth, float slashHeight, bool drawInner)
    {
        Vector2 position = Projectile.Center+offset+new Vector2(0,-slashHeight*150);
        Vector2 scale = new Vector2(1.5f,slashHeight)*tornadoScale;
        Vector4 rim = new Color(255,50,11,255).ToVector4()*2;
        Vector4 face = new Color(50,10,0,255).ToVector4();
        if (TornadoLayerRenderer.TargetClampsOutput(Main.graphics.GraphicsDevice))
        {
            //关闭 Bloom 时直接画在 8 位场景上，亮色层叠加后会被截断，合并后无法还原，仍逐层绘制
            EndBeginDraw(1,1,ss:SamplerState.LinearWrap);
            SphereEffect( worldRotation:new Vector3(0,0.2f,0),new Vector3(-slashRotation,0,0),clipImageY:true,sphereScale:new Vector2(0.4f,0.5f),sphereColor:rim,
                dissolveTex:PerLinNoiseX,dissolveAmount:GetDarkDissolveAmount(slashFadeTime-slashWidth),drawInner:drawInner);
            DrawInWorld(windSlash,position,color: Color.White,scale);
            EndBeginDraw(2,1,ss:SamplerState.LinearWrap);
            SphereEffect( worldRotation:new Vector3(0,0.2f,0),new Vector3(-slashRotation,0,0),clipImageY:true,sphereScale:new Vector2(0.4f,0.5f),sphereColor:face,
                dissolveTex:PerLinNoiseX,dissolveAmount:GetDarkDissolveAmount(slashFadeTime),drawInner:drawInner);
            DrawInWorld(windSlash,position,color: Color.White,scale);
            return;
        }

        EndBeginDraw(0,1,ss:SamplerState.LinearWrap);
        SphereDualLayerEffect(rim, GetDarkDissolveAmount(slashFadeTime-slashWidth),
            face, GetDarkDissolveAmount(slashFadeTime),
            worldRotation:new Vector3(0,0.2f,0), localRotation:new Vector3(-slashRotation,0,0), drawInner:drawInner,
            clipImageY:true, sphereScale:new Vector2(0.4f,0.5f), dissolveTex:PerLinNoiseX);
        DrawInWorld(windSlash,position,color: Color.White,scale);
    }

    float GetFireDissolveAmount(float currentDissolve = 0)
    {
        return MathHelper.Lerp(currentDissolve, 1, FireFadeProgress());
    }

    //火焰层的消融进度：0 为完全显现，1 为完全消融
    float FireFadeProgress()
    {
        return MathHelper.Clamp(totalFadeTime * FireFadeSpeed, 0, 1);
    }

    float GetDarkDissolveAmount(float currentDissolve)
    {
        float progress = MathHelper.Clamp((totalFadeTime - DarkFadeDelay) / (1 - DarkFadeDelay), 0, 1);
        return MathHelper.Lerp(currentDissolve, 1, progress);
    }

    private void DrawOpening()
    {
        var center = Projectile.Center - Main.screenPosition;
        var glow = ModContent.Request<Texture2D>($"伊蕾娜/{FireTornadoOpening.GlowPath}", AssetRequestMode.ImmediateLoad).Value;
        var dot = ModContent.Request<Texture2D>(ModContent.GetInstance<FireTornadoSparkDust>().Texture, AssetRequestMode.ImmediateLoad).Value;
        var drawing = ModContent.GetInstance<FireTornadoOpeningSystem>().Drawing;
        // AirFlow2 alpha 通道全为 255（纯黑背景），NonPremultiplied 会把黑色像素当不透明内容压进场景；
        // 改用 Additive，黑色像素贡献 0，只有亮色叠加发光。
        var additive = DrawSystem.GetBlendStateForBloom(BlendState.Additive);
        var transform = Main.GameViewMatrix.TransformationMatrix * Matrix.CreateOrthographicOffCenter(0, Main.screenWidth, Main.screenHeight, 0, 0, 1);
        EndBeginDraw(1, ss: SamplerState.LinearClamp);
        FireTornadoOpening.DrawGatherHalo(Main.spriteBatch, glow, center, Age, GatherDuration);
        EndBeginDraw();
        openingFlow ??= new FireTornadoAirflow(unchecked(Projectile.identity * 397 ^ Projectile.owner ^ (int)Projectile.Center.X), GatherDuration);
        drawing.DrawAirflow(transform, center, Age, openingFlow, additive);
        drawing.DrawTails(transform, center, Age, GatherDuration, openingFlights, glow);
        EndBeginDraw(1, ss: SamplerState.LinearClamp);
        FireTornadoOpening.DrawFire(Main.spriteBatch, dot, glow, center, Age, GatherDuration, openingFlights);
        EndBeginDraw();
        if (time < 0)
        {
            FireTornadoOpening.DrawWings(ModContent.GetInstance<FireTornadoButterflyDust>().Wings, transform, center, Age, GatherDuration, openingFlights);
            EndBeginDraw();
        }
        if (FireTornadoOpening.Exposure(time) > 0)
        {
            bodyShape.Time = time / 60f + .5f;
            bodyShape.NoiseTexture = ModContent.Request<Texture2D>("KL/Effects/Tex/Noise/Eff_Noise_20").Value;
            bodyShape.DissolveTexture = PerLinNoiseX;
            bodyShape.DissolveThreshold = 0;
            var wind = ModContent.Request<Texture2D>("KL/Effects/Tex/Wind/wind1").Value;
            EndBeginDraw(0, 1, ss: SamplerState.LinearWrap);
            DrawTornadoLayers(Projectile.Center, bodyShape,
                [FireTornadoShell.Body(wind, time, FireTornadoShell.Ink(time))]);
            DrawShellRing(false);
            EndBeginDraw(0, ss: SamplerState.LinearClamp);
            var atlas = ModContent.Request<Texture2D>($"伊蕾娜/{FireTornadoShell.GlowPath}", AssetRequestMode.ImmediateLoad).Value;
            FireTornadoShell.DrawGlow(Main.spriteBatch, atlas, center, time);
        }
        EndBeginDraw();
    }

    private void DrawShellRing(bool back)
    {
        float height = DrawManager.FrameTime(.8f, 1.8f, 30, time);
        float size = FireTornadoShell.Size * FireTornadoShell.Rise(time);
        var mask = ModContent.Request<Texture2D>($"伊蕾娜/{FireTornadoShell.RingPath}", AssetRequestMode.ImmediateLoad).Value;
        EndBeginDraw(0, 1, ss: SamplerState.LinearWrap);
        SphereDualLayerEffect(FireTornadoShell.Ink(time), 0, Vector4.Zero, 0,
            worldRotation: new Vector3(0, .2f, 0), localRotation: new Vector3(-(time / 60f + .5f) * 7, 0, 0),
            drawInner: back, clipImageY: true, sphereScale: new Vector2(.4f, .5f), dissolveTex: PerLinNoiseX);
        DrawInWorld(mask, Projectile.Center + new Vector2(0, 400 - height * 150) * size, Color.White, new Vector2(1.5f, height) * size);
        EndBeginDraw();
    }

    public override void DrawBehind(int index, List<int> behindNPCsAndTiles, List<int> behindNPCs, List<int> behindProjectiles, List<int> overPlayers,
        List<int> overWiresUI)
    {
        //KL 每帧在 CacheProjDraws 开始时清空请求，随后才绘制 BehindNPCsAndTiles 层；
        //DrawBehind 在这两者之间调用，在这里提交才能让背面气流圈画到图块后面。
        if (Age > 0 && time >= 0)
        {
            LayerDrawRequestSystem.RequestBloom("Elaina:FireTornado", LayerDrawRequestSystem.DrawTargetLayer.BehindNPCsAndTiles,
                LayerDrawRequestSystem.DrawTiming.After, DrawVisual);
            LayerDrawRequestSystem.RequestBloom("Elaina:FireTornado", LayerDrawRequestSystem.DrawTargetLayer.OverPlayers,
                LayerDrawRequestSystem.DrawTiming.Before, DrawVisual);
        }
        if (Age > 0 && time < FireTornadoOpening.FlashTicks)
            LayerDrawRequestSystem.RequestBloom("Elaina:FireTornado:Opening", LayerDrawRequestSystem.DrawTargetLayer.OverPlayers,
                LayerDrawRequestSystem.DrawTiming.Before, DrawOpening, order: 1);
        if (Age > 0 && FireTornadoOpening.Exposure(time) > 0)
            LayerDrawRequestSystem.RequestBloom("Elaina:FireTornado:ShellBack", LayerDrawRequestSystem.DrawTargetLayer.BehindNPCsAndTiles,
                LayerDrawRequestSystem.DrawTiming.After, () => DrawShellRing(true), order: 1);
        base.DrawBehind(index, behindNPCsAndTiles, behindNPCs, behindProjectiles, overPlayers, overWiresUI);
    }
}
