using System;
using KL.Drawing;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

/// <summary>轨迹按施法时间采样。蝶翼、尾迹和脱落的余烬共享同一条空间曲线。</summary>
internal static class FireTornadoOpening
{
    internal const string GlowPath = "ElainaModSkills/Skills/MagicMissile/SoftGlow";
    internal static int GatherTicks => 72;
    internal static int FlashTicks => 10;
    // 聚拢增亮仅用于风带和轴心火丝。
    static Vector3 GatherPeakGain => new(9f, 6.4f, 3.2f);
    static float GatherLightPower => 2.05f;
    internal static Vector3 GatherGain(float progress) => Vector3.Lerp(Vector3.One, GatherPeakGain,
        MathF.Pow(MathHelper.Clamp(progress, 0, 1), GatherLightPower));
    internal static int FlashLead => 3;
    internal static float ReleaseProgress(int frame) => MathHelper.Clamp(frame / (float)FlashTicks, 0, 1);
    internal static float Exposure(int frame) => frame < 0
        ? MathHelper.SmoothStep(0, 1, 1 + frame / (float)FlashLead)
        : 1 - ReleaseProgress(frame);
    internal static Vector2 CastOffset => new(148, -58);
    internal static float TravelSpeed => 2f;
    internal static float CameraRange => 1250f;
    internal static float ShakeStrength => 9f;
    internal static float ShakeFrequency => 11f;
    internal static int ShakeTicks => 12;
    internal static float BlurStrength => .009f;
    internal static int BlurTicks => 9;
    internal static int BlurSamples => 12;
    static int ButterflyCount => 12;
    // 蝶翼与结尾放出的蝶同一尺寸区间，直接读那两个调参值，热重载后下一次施法生效。
    static Vector2 WingSizeRange => new Vector2(FireButterflyTuning.SizeMin, FireButterflyTuning.SizeMax) *
        FireTornadoButterfly.ReleaseSize;
    static float WingGlowRatio => 1.7f;
    static float TailWidthRatio => .28f;
    internal static float TailBrightness => 3.5f;
    static float FastTrailWidthRatio => .34f;
    static float FlapRate => .38f;
    static float TrailTicks => 10f;
    static float TailHalfWidthScale => .60f;
    static float TailFilterRadius => 1.35f;
    // 以翼长为单位，蝶身后方先留出翼根，再展开成完整的光带。
    static float TailRootInset => .14f;
    static float TailFullLightDistance => .92f;
    static float TailFullWidthDistance => 1.7f;
    static float SparkCycle => 17f;
    static int SparksPerButterfly => 4;
    static Vector2 SparkSize => new(2.5f, 4.4f);
    static float SparkRise => 2.1f;
    // 红通道有更大的溢出量，扩散后的低强度像素呈橙红色。蓝通道只在最亮火纹处饱和。
    static Vector3 PeakHaloRadiance => new(96f, 3.2f, .85f);
    static Vector3 EmberHaloRadiance => new(5f, 2.1f, .48f);
    static float HaloRecoveryTicks => 7f;
    static float GatherVeilStartDiameter => 760f;
    static float GatherVeilEndDiameter => 920f;
    static float GatherCoreRatio => .60f;
    static Vector2 GatherCenterY => new(145f, -12f);
    static Color GatherVeilTint => new(255, 96, 30, 209);
    static Color GatherCoreTint => new(255, 192, 88, 222);
    static float GatherPeakRiseTicks => 14f;
    static Color GatherPeakTint => new(255, 209, 118, 210);

    internal static void DrawGatherHalo(SpriteBatch batch, Texture2D glow, Vector2 center, int age, int duration)
    {
        float t = MathHelper.SmoothStep(0, 1, MathHelper.Clamp(age / (float)duration, 0, 1));
        float energy = t * (1 - MathHelper.SmoothStep(0, 1, ReleaseProgress(age - duration)));
        if (energy <= 0) return;
        Vector2 axis = center + Vector2.UnitY * MathHelper.Lerp(GatherCenterY.X, GatherCenterY.Y, t);
        Vector2 size = new(MathHelper.Lerp(GatherVeilStartDiameter, GatherVeilEndDiameter, t));
        // Additive uses source alpha; fade alpha alone to preserve the soft profile.
        static Color Fade(Color tint, float opacity) => new(tint.R, tint.G, tint.B, (byte)(tint.A * opacity));
        Stamp(batch, glow, axis, size, Fade(GatherVeilTint, energy));
        Stamp(batch, glow, axis, size * GatherCoreRatio, Fade(GatherCoreTint, energy * t));
        float peak = MathHelper.SmoothStep(0, 1, 1 + (age - duration) / GatherPeakRiseTicks);
        if (peak > 0)
            Stamp(batch, glow, axis, size * GatherCoreRatio, Fade(GatherPeakTint, energy * peak));
    }
    static Vector3 HaloRadiance(int frame) => Vector3.SmoothStep(PeakHaloRadiance, EmberHaloRadiance,
        MathHelper.Clamp(frame / HaloRecoveryTicks, 0, 1));
    static Vector3 CoreRadiance => new(16f, 6f, 5f);
    static float PeakPower(int frame) => Exposure(frame) * Exposure(frame);
    static Vector2 BurstScale(int frame)
    {
        float rise = frame >= 0 ? 1 : Exposure(frame);
        return new(MathHelper.Lerp(.10f, 1, rise), MathHelper.Lerp(.045f, 1, rise));
    }

    internal static TornadoLayer BurstMantle(Texture2D texture, int frame)
    {
        return new TornadoLayer(texture, Color.White, new Vector2(2.6f, 4.6f) * BurstScale(frame)) {
            Tilt = 2, UseRForAlpha = true, Additive = true, EffectColor = new Vector4(HaloRadiance(frame) * PeakPower(frame), 1) };
    }

    internal static TornadoLayer BurstFlame(Texture2D wind, int frame)
    {
        return new TornadoLayer(wind, Color.White, new Vector2(2.4f, 4.6f) * BurstScale(frame)) {
            Tilt = 1, Additive = true, EffectColor = new Vector4(CoreRadiance * PeakPower(frame), 1) };
    }

    internal static Vector4 RingRim(Vector4 normal, int frame) => normal + new Vector4((HaloRadiance(frame) + CoreRadiance) * PeakPower(frame), 0);
    internal static Vector4 RingFace(Vector4 normal, int frame) => normal + new Vector4(HaloRadiance(frame) * (.46f * PeakPower(frame)), 0);
    static Color Cinder => new(222, 47, 9);
    static Color Gold => new(255, 187, 62);
    static Color Core => new(255, 246, 201);

    // 火蝶沿着不同高度的风壁上升；保留头部切线给翼朝向和尾迹采样。
    internal readonly record struct Flight(float Delay, float Height, float Phase, Vector2 Start, Vector2 Launch,
        float Approach, Vector2 Join, Vector2 JoinTangent, float Size);
    static float ArrivalWindow => .38f;
    static Vector2 ApproachRange => new(.32f, .47f);
    static Vector2 StartDistance => new(490, 775);
    static Vector2 StartY => new(-410, 365);
    static Vector2 LaunchReach => new(.56f, .94f);
    static float Crosswind => .50f;
    static float IncomingTailScale => .70f;
    static Vector2 ButterflyAltitude => new(.18f, .98f);

    // 同一根轨道既用于并入切线，也用于并入后的蝶翼、火迹和余烬。
    static Vector2 Orbit(float height, float phase, float t) => FireTornadoAirflow.Orbit(
        height * MathHelper.SmoothStep(0, 1, t), phase + FireTornadoAirflow.Spin(t), t, 0);

    internal static Flight[] CreateFlights(Random random)
    {
        float Pick(Vector2 range) => MathHelper.Lerp(range.X, range.Y, random.NextSingle());
        var flights = new Flight[ButterflyCount];
        int side = 1;
        for (int i = 0; i < flights.Length; i++)
        {
            // 每对分居两侧，但先到的一侧、出发高度和入轨相位互不绑定。
            if ((i & 1) == 0) side = random.Next(2) == 0 ? -1 : 1;
            else side = -side;
            float delay = ArrivalWindow * (i + random.NextSingle()) / flights.Length;
            float approach = Pick(ApproachRange), t = delay + approach;
            float phase = random.NextSingle() * MathHelper.TwoPi, height = Pick(ButterflyAltitude);
            Vector2 join = Orbit(height, phase, t), start = new(side * Pick(StartDistance), Pick(StartY));
            Vector2 delta = join - start;
            Vector2 launch = delta * Pick(LaunchReach) + new Vector2(-delta.Y, delta.X) * ((2 * random.NextSingle() - 1) * Crosswind);
            const float epsilon = .0005f; // 中心差分，仅用于求导，不是动作时长。
            Vector2 tangent = (Orbit(height, phase, t + epsilon) - Orbit(height, phase, t - epsilon)) * (approach / (2 * epsilon));
            flights[i] = new(delay, height, phase, start, launch, approach, join, tangent, Pick(WingSizeRange));
        }
        return flights;
    }

    internal static Vector2 Path(Flight route, float progress)
    {
        if (progress >= route.Delay + route.Approach) return Orbit(route.Height, route.Phase, progress);
        float u = Math.Clamp((progress - route.Delay) / route.Approach, 0, 1);
        return Vector2.Hermite(route.Start, route.Launch, route.Join, route.JoinTangent, u);
    }

    static void Stamp(SpriteBatch batch, Texture2D texture, Vector2 center, Vector2 size, Color color, float rotation = 0)
    {
        var dimensions = new Vector2(texture.Width, texture.Height);
        batch.Draw(texture, center, null, color, rotation, dimensions * .5f, size / dimensions, SpriteEffects.None, 0);
    }

    // 连续采样同一条飞行曲线。每一节共享一对边缘顶点；纵向不重复采样笔触两端。
    internal static bool BuildTail(Span<VertexPositionColorTexture> vertices, Flight route, Vector2 center,
        int age, int duration, float pixelsPerUnit)
    {
        float history = Math.Min(TrailTicks, age - route.Delay * duration);
        if (history <= 0 || age >= duration) return false;
        Vector2 At(float tick) => center + Path(route, tick / duration);
        Vector2 head = At(age);
        float speed = Vector2.Distance(head, At(age - 1));
        float width = Math.Max(route.Size * TailWidthRatio, speed * FastTrailWidthRatio) * TailHalfWidthScale
            * IncomingTailScale;
        int last = vertices.Length / 2 - 1;
        // 高速入场时均匀采样的首段能跨过整片后翅。靠近蝶身多取样，不改变历史时长。
        float u = 0;
        Vector2 p = head, previous = p;
        for (int i = 0; i <= last; i++)
        {
            float f = Math.Min(i + 1, last) / (float)last;
            float nextU = f * f;
            Vector2 next = At(age - nextU * history);
            Vector2 tangent = next - previous;
            // 先画的 HDR 尾迹仍会穿透半透明后翅。按实际距离收束，转弯回到蝶身附近时同样生效。
            float distance = Vector2.Distance(p, head) / route.Size;
            float light = MathHelper.SmoothStep(0, 1, (distance - TailRootInset) / (TailFullLightDistance - TailRootInset));
            float ideal = width * (1 - u);
            float narrow = ideal * MathHelper.SmoothStep(0, 1, distance / TailFullWidthDistance);
            float footprint = Math.Max(narrow, TailFilterRadius / pixelsPerUnit);
            Vector2 edge = new Vector2(-tangent.Y, tangent.X) * (footprint / Math.Max(.0001f, tangent.Length()));
            // 前端由 light 控制亮度，避免最细处再衰减一次而断开；远端仍按原有笔触宽度过滤。
            var tint = Color.Lerp(Gold, Cinder, u) * ((1 - u * u) * light * Math.Min(1, ideal / footprint));
            vertices[2*i] = new(new Vector3(p - edge, 0), tint, new(.5f, 0));
            vertices[2*i+1] = new(new Vector3(p + edge, 0), tint, new(.5f, 1));
            previous = p;
            p = next;
            u = nextU;
        }
        return true;
    }

    internal static void DrawFire(SpriteBatch batch, Texture2D dot, Texture2D glow, Vector2 center, int age, int duration, Flight[] flights)
    {
        if (age >= duration) return;

        float t = age / (float)duration;
        for (int i = 0; i < flights.Length; i++)
        {
            var route = flights[i];
            float flightAge = age - route.Delay * duration;
            if (flightAge <= 0) continue;
            Vector2 head = Path(route, t);
            Stamp(batch, glow, center + head, new Vector2(route.Size * WingGlowRatio), Gold * t);

            for (int j = 0; j < SparksPerButterfly; j++)
            {
                float elapsed = (age + i * 5 + j * SparkCycle / SparksPerButterfly) % SparkCycle;
                if (elapsed > flightAge) continue;
                float life = elapsed / SparkCycle;
                float born = age - elapsed;
                Vector2 origin = Path(route, born / duration);
                Vector2 drift = new(MathF.Cos(i + j * 2f) * 1.35f, -SparkRise - .55f * MathF.Sin(j));
                Stamp(batch, dot, center + origin + elapsed * drift, SparkSize * (1 - .6f * life),
                    Color.Lerp(Core, Cinder, life) * (1 - life * life), drift.X * .4f);
            }
        }
    }

    internal static void DrawWings(FireButterflyDrawing wings, Matrix transform, Vector2 center, int age, int duration, Flight[] flights, bool bloom)
    {
        float t = age / (float)duration;
        for (int i = 0; i < flights.Length; i++)
        {
            var route = flights[i];
            float flightAge = age - route.Delay * duration;
            if (flightAge <= 0) continue;
            Vector2 point = Path(route, t);
            Vector2 tangent = Path(route, (age + 1f) / duration) - point;
            float heading = MathF.Atan2(tangent.X, -tangent.Y);
            var orientation = Matrix.CreateRotationY(.55f * MathF.Sin(i + t * MathHelper.TwoPi)) * Matrix.CreateRotationZ(-heading);
            wings.Draw(transform, center + point, orientation, route.Size * (1 + .10f * MathF.Sin(i)),
                flightAge * FlapRate + i, Math.Clamp(flightAge * .25f, 0, 1), bloom);
        }
    }
}
