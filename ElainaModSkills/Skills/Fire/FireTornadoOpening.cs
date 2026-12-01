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
    static int ButterflyCount => 7;
    static float EntryScale => 1f;
    static float WingSize => 12f;
    static float FlapRate => .38f;
    static int TrailSamples => 12;
    static float TrailTicks => 10f;
    static float TailWidth => 4.5f;
    static float SparkCycle => 17f;
    static int SparksPerButterfly => 4;
    static Vector2 SparkSize => new(4.2f, 7.5f);
    static float SparkRise => 2.1f;
    // 红通道有更大的溢出量，扩散后的低强度像素呈橙红色。蓝通道只在最亮火纹处饱和。
    static Vector3 PeakHaloRadiance => new(96f, 3.2f, .85f);
    static Vector3 EmberHaloRadiance => new(5f, 2.1f, .48f);
    static float HaloRecoveryTicks => 7f;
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

    // 每一路各自的进场时刻、起点、两个转弯点与末段绕行角。坐标相对爆心。
    readonly record struct Flight(float Delay, Vector2 Start, Vector2 Bend, Vector2 Hook, float Curl);
    static Flight Route(int i) => i switch
    {
        0 => new(0, new(-158, 54), new(-210, -55), new(100, -122), 4.2f),
        1 => new(.09f, new(-229, 24), new(-104, 135), new(-108, -102), 5.3f),
        2 => new(.19f, new(128, -148), new(216, -34), new(-100, 40), 3.3f),
        3 => new(.32f, new(-61, -159), new(64, -150), new(174, 60), 4.6f),
        4 => new(.05f, new(233, 43), new(160, 133), new(179, -83), 3.9f),
        5 => new(.39f, new(-183, 91), new(-134, -30), new(-73, 115), 3.5f),
        _ => new(.24f, new(42, 136), new(-124, 141), new(-175, -47), 5.1f)
    };

    static Vector2 Path(Flight route, float progress, int side)
    {
        float t = Math.Clamp((progress - route.Delay) / (1 - route.Delay), 0, 1);
        float s = 1 - t;
        Vector2 incoming = s*s*s*route.Start + 3*s*s*t*route.Bend + 3*s*t*t*route.Hook;
        float angle = route.Curl * t*t;
        float cos = MathF.Cos(angle), sin = MathF.Sin(angle);
        return EntryScale * new Vector2(side * (incoming.X*cos - incoming.Y*sin), incoming.X*sin*.66f + incoming.Y*cos);
    }

    static void Stamp(SpriteBatch batch, Texture2D texture, Vector2 center, Vector2 size, Color color, float rotation = 0)
    {
        var dimensions = new Vector2(texture.Width, texture.Height);
        batch.Draw(texture, center, null, color, rotation, dimensions * .5f, size / dimensions, SpriteEffects.None, 0);
    }

    // 在一个 Deferred 批次中绘制所有条带和火花，再统一提交蝶翼几何。
    internal static void DrawFire(SpriteBatch batch, Texture2D dot, Texture2D glow, Vector2 center, int age, int duration, int side)
    {
        if (age >= duration) return;

        float t = age / (float)duration;
        for (int i = 0; i < ButterflyCount; i++)
        {
            var route = Route(i);
            float flightAge = age - route.Delay * duration;
            if (flightAge <= 0) continue;
            float history = Math.Min(TrailTicks, flightAge);
            Vector2 head = Path(route, t, side);
            for (int j = 1; j <= TrailSamples; j++)
            {
                float u = j / (float)TrailSamples;
                Vector2 tail = Path(route, (age - u * history) / duration, side);
                Vector2 delta = head - tail;
                float width = TailWidth * (1.06f - u);
                Color ink = Color.Lerp(Gold, Cinder, u) * (1 - .74f * u);
                Vector2 midpoint = center + (head + tail) * .5f;
                float rotation = MathF.Atan2(delta.Y, delta.X);
                Stamp(batch, dot, midpoint, new(delta.Length() + width, width), ink, rotation);
                head = tail;
            }

            for (int j = 0; j < SparksPerButterfly; j++)
            {
                float elapsed = (age + i * 5 + j * SparkCycle / SparksPerButterfly) % SparkCycle;
                if (elapsed > flightAge) continue;
                float life = elapsed / SparkCycle;
                float born = age - elapsed;
                Vector2 origin = Path(route, born / duration, side);
                Vector2 drift = new(MathF.Cos(i + j * 2f) * 1.35f, -SparkRise - .55f * MathF.Sin(j));
                Stamp(batch, dot, center + origin + elapsed * drift, SparkSize * (1 - .6f * life),
                    Color.Lerp(Core, Cinder, life) * (1 - life * life), drift.X * .4f);
            }
        }
        Stamp(batch, glow, center, new Vector2(20 + 88 * t * t), Gold * (t * t));
    }

    internal static void DrawWings(FireButterflyDrawing wings, Matrix transform, Vector2 center, int age, int duration, int side)
    {
        float t = age / (float)duration;
        for (int i = 0; i < ButterflyCount; i++)
        {
            var route = Route(i);
            float flightAge = age - route.Delay * duration;
            if (flightAge <= 0) continue;
            Vector2 point = Path(route, t, side);
            Vector2 tangent = Path(route, (age + 1f) / duration, side) - point;
            float heading = MathF.Atan2(tangent.X, -tangent.Y);
            var orientation = Matrix.CreateRotationY(.55f * MathF.Sin(i + t * MathHelper.TwoPi)) * Matrix.CreateRotationZ(-heading);
            wings.Draw(transform, center + point, orientation, WingSize * (1 + .15f * MathF.Sin(i)),
                flightAge * FlapRate + i, Math.Clamp(flightAge * .25f, 0, 1));
        }
    }
}
