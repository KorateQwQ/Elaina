using System;
using Microsoft.Xna.Framework;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

// 共用同一漏斗坐标：h=0 是风脚，h=1 是冠口。翼、余烬和风带不会各自飞向不同的爆心。
// 角度约定与 FireTornadoSparks 相同：x = sin(angle)，cos(angle) > 0 为正面。
// 角度随时间增大时正面向右移动，与龙卷贴图转向（RotationSpeed 为负）和常态火星同向。
internal sealed class FireTornadoAirflow
{
    static float FootY => 332f;
    static float ColumnHeight => 704f;
    static float FootRadius => 87f;
    static float CrownRadius => 258f;
    static float OrbitDepth => .24f;
    static float AxisSway => 16f;
    static float StartScale => .46f;
    static float ReleaseSpread => .24f;
    static float InitialTurns => .72f;
    static float SpeedGain => 1.24f;
    static float BackWidth => .55f;
    static float BackCoverage => .45f;
    static float WindRadius => 70f;
    static float CoreRadius => 40f;
    static Vector2 SourceDistance => new(625f, 790f);
    static float SourceHeightJitter => .075f;
    static float EntryStagger => .052f;
    static float EntryTurns => .55f;
    static float SpinGain => 1.36f;
    static float CoreSpinBoost => .28f;
    static float WakeDuration => .45f;
    static float Updraft => .36f;
    static float IntakeDepth => .38f;
    static float EddyHeight => .065f;
    static float LightUpTime => .10f;
    static float CapturedWidth => .67f;
    static float EntryBrightness => .68f;

    // 每股宽风保留自己的倾斜、腰径、速度、宽度与尾长；细火芯沿用紧轴轨迹。
    static Vector2 LeanRange => new(-.32f, .30f);
    static Vector2 RadiusRange => new(.66f, 1.43f);
    static Vector2 WidthRange => new(.70f, 1.32f);
    static Vector2 WakeRange => new(.71f, 1.23f);
    static Vector2 SpinRange => new(1.02f, 1.19f);
    static float Pick(Random random, Vector2 range) => MathHelper.Lerp(range.X, range.Y, random.NextSingle());

    internal static Vector2 Orbit(float h, float angle, float growth, float release, float radiusScale = 1)
    {
        float scale = MathHelper.Lerp(StartScale, 1, growth) * (1 + ReleaseSpread * release) * radiusScale;
        float radius = MathHelper.Lerp(FootRadius, CrownRadius, h * h) * scale;
        float sway = AxisSway * h * MathF.Sin(h * MathHelper.TwoPi + growth);
        return new(sway + radius * MathF.Sin(angle), FootY - ColumnHeight * h + radius * OrbitDepth * MathF.Cos(angle));
    }

    internal static float Spin(float t) => MathHelper.TwoPi * (InitialTurns * t + SpeedGain * t * t);
    internal readonly record struct Sample(Vector2 Point, float Width, float Coverage, float Distance, float Front);

    static float Ease(float value) => MathHelper.SmoothStep(0, 1, Math.Clamp(value, 0, 1));

    // 每条风丝从一个侧向来流点进入。u=1 是先被吸入的前端；u=0 是滞留在外侧的尾端。
    internal sealed class Strand(Random random, int order, float sourceHeight, float landingHeight, int side, float radius, bool wide)
    {
        readonly float lean = wide ? Pick(random, LeanRange) : 0;
        readonly float finalRadius = radius * (wide ? Pick(random, RadiusRange) : 1);
        readonly float width = wide ? Pick(random, WidthRange) : 1;
        readonly float wake = WakeDuration * (wide ? Pick(random, WakeRange) : 1);
        readonly float spin = wide ? Pick(random, SpinRange) : 1;
        readonly float entry = order * EntryStagger;
        readonly float inletRadius = MathHelper.Lerp(SourceDistance.X, SourceDistance.Y, random.NextSingle());
        readonly float inletHeight = sourceHeight + SourceHeightJitter * (random.NextSingle() - .5f);
        readonly float eddy = random.NextSingle() * MathHelper.TwoPi;
        readonly float phase = side * MathHelper.PiOver2 + (random.NextSingle() - .5f) * MathHelper.PiOver4;

        // p 是同一股风离开入口后的飞行时间。这里没有条带坐标，也不混合两条预设曲线。
        Vector2 Trace(float p, out float front, out float capture)
        {
            // 等比收径：任一圈的半径都比前一圈小，不随高度或摆动重新张开。
            capture = Math.Min(p, 1);
            float r = inletRadius * MathF.Pow(finalRadius / inletRadius, capture);
            float turns = EntryTurns * p + (SpinGain + CoreSpinBoost * (1 - radius / WindRadius)) * p * p;
            float angle = phase + MathHelper.TwoPi * turns * spin;
            float height = MathHelper.Lerp(inletHeight, landingHeight, capture) + Updraft * p * p
                + EddyHeight * capture * MathF.Sin(angle + eddy);
            float z = MathF.Cos(angle);
            front = .5f + .5f * z;
            float x = r * MathF.Sin(angle);
            return new(x, FootY - ColumnHeight * height + IntakeDepth * r * z + lean * x);
        }

        internal void SampleStrip(Span<Sample> samples, float t, float release)
        {
            float age = Math.Max(0, (t - entry) / (1 - entry));
            float history = Math.Min(age, wake);
            float light = Ease(age / LightUpTime) * (1 - release);
            float distance = 0;
            for (int i = 0; i < samples.Length; i++)
            {
                float u = i / (float)(samples.Length - 1);
                Vector2 point = Trace(age - history * (1 - u), out float front, out float capture);
                if (i > 0) distance += Vector2.Distance(point, samples[i - 1].Point);
                samples[i] = new(point, width * MathHelper.Lerp(1, CapturedWidth, capture) * MathHelper.Lerp(BackWidth, 1, front),
                    light * u * MathHelper.Lerp(EntryBrightness, 1, capture) * MathHelper.Lerp(BackCoverage, 1, front), distance, front);
            }
        }
    }

    // (来流高度，收束高度)：包含高处下掠、中部横卷、低处上挑，而非沿高度依次生成。
    static Vector2 LowWind => new(.24f, .07f);
    static Vector2 HighWind => new(.92f, .47f);
    static Vector2 MidWind => new(.45f, .35f);
    static Vector2 HighCore => new(.69f, .26f);
    static Vector2 LowCore => new(.32f, .46f);
    internal readonly Strand[] Strands;
    internal readonly Strand[] Core;
    internal readonly int Duration;

    internal FireTornadoAirflow(int seed, int duration)
    {
        Duration = duration;
        var random = new Random(seed);
        int side = random.Next(2) == 0 ? -1 : 1;
        Strand Route(int order, Vector2 heights, int direction, bool wide) =>
            new(random, order, heights.X, heights.Y, side * direction, wide ? WindRadius : CoreRadius, wide);
        Strands = [Route(0, LowWind, 1, true), Route(1, HighWind, -1, true), Route(3, MidWind, -1, true)];
        Core = [Route(2, HighCore, 1, false), Route(4, LowCore, 1, false)];
    }
}
