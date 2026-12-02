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
    static float Winding => 1.18f;
    static float PhaseJitter => .28f;
    static float LastEntry => .15f;
    static float ShortestReach => .68f;
    static float PitchJitter => .12f;
    static float BackWidth => .48f;
    static float StartWidth => .55f;
    static float GustAngle => .19f;
    static float GustWaves => 2.3f;
    static float BackCoverage => .34f;
    static float StartCoverage => .42f;

    internal static Vector2 Orbit(float h, float angle, float growth, float release, float radiusScale = 1)
    {
        float scale = MathHelper.Lerp(StartScale, 1, growth) * (1 + ReleaseSpread * release) * radiusScale;
        float radius = MathHelper.Lerp(FootRadius, CrownRadius, h * h) * scale;
        float sway = AxisSway * h * MathF.Sin(h * MathHelper.TwoPi + growth);
        return new(sway + radius * MathF.Sin(angle), FootY - ColumnHeight * h + radius * OrbitDepth * MathF.Cos(angle));
    }

    internal static float Spin(float t) => MathHelper.TwoPi * (InitialTurns * t + SpeedGain * t * t);
    internal readonly record struct Sample(Vector2 Point, float Width, float Coverage, float Distance);

    // 一组条带的形状：Start 越大出现越晚，Radius 小于 1 更靠轴心，Spin 放大绕行角速度。
    internal readonly record struct StrandProfile(float Start, float Reach, float Pitch, float Radius, float Spin,
        float Width, float Coverage);

    // 直接按当前帧求螺旋，跳帧、重复绘制和首次在爆发帧可见的结果相同。
    internal sealed class Strand(Random random, int lane, int count, StrandProfile profile)
    {
        readonly float phase = MathHelper.TwoPi * (lane + random.NextSingle() * PhaseJitter) / count;
        readonly float delay = profile.Start + (1 - profile.Start) * LastEntry * lane / Math.Max(1, count - 1);
        readonly float reach = MathHelper.Lerp(1, ShortestReach, lane / (float)Math.Max(1, count - 1)) * profile.Reach;
        readonly float pitch = profile.Pitch * (1 + PitchJitter * (2 * random.NextSingle() - 1));
        readonly float radius = profile.Radius;
        readonly float spin = profile.Spin;
        readonly float width = profile.Width;
        readonly float coverage = profile.Coverage;

        internal void SampleStrip(Span<Sample> samples, float t, float release)
        {
            float growth = Math.Clamp((t - delay) / (1 - delay), 0, 1);
            float height = reach * MathHelper.SmoothStep(0, 1, growth);
            float turn = phase + Spin(t) * spin;
            float power = MathHelper.Lerp(StartCoverage, 1, growth) * coverage * (1 - release);
            float distance = 0;
            for (int i = 0; i < samples.Length; i++)
            {
                float u = i / (float)(samples.Length - 1);
                float h = height * u;
                // 螺旋向上时角度同向增大，条带从左下往右上抬升，与本体纹理同斜。
                float angle = turn + MathHelper.TwoPi * pitch * h + GustAngle * MathF.Sin(GustWaves * MathHelper.TwoPi * h + turn);
                Vector2 point = Orbit(h, angle, growth, release, radius);
                if (i > 0) distance += Vector2.Distance(point, samples[i - 1].Point);
                float front = .5f + .5f * MathF.Cos(angle);
                samples[i] = new(point, MathHelper.Lerp(BackWidth, 1, front) * MathHelper.Lerp(StartWidth, 1, growth) * width,
                    power * MathHelper.Lerp(BackCoverage, 1, front), distance);
            }
        }
    }

    // 风带：跟随蝶群上升的宽亮条带。
    internal readonly Strand[] Strands = new Strand[StrandCount];
    // 火焰外膜：更宽更慢，提前勾出龙卷本体的体积，让点火后的 shader 像是从这层火里长出来。
    internal readonly Strand[] Mantle = new Strand[MantleCount];
    // 火芯：贴着轴心的细亮丝，绕得更快，提供聚拢的张力。
    internal readonly Strand[] Core = new Strand[CoreCount];
    internal readonly int Duration;

    static int StrandCount => 3;
    static int MantleCount => 2;
    static int CoreCount => 2;

    static StrandProfile WindProfile => new(0f, 1f, Winding, 1f, 1f, 1f, 1f);
    static StrandProfile MantleProfile => new(.24f, 1f, Winding * .70f, 1.02f, .86f, 1f, .84f);
    static StrandProfile CoreProfile => new(.16f, .92f, Winding * 1.08f, .36f, 1.12f, 1f, .95f);

    internal FireTornadoAirflow(int seed, int duration)
    {
        Duration = duration;
        var random = new Random(seed);
        for (int i = 0; i < Strands.Length; i++) Strands[i] = new Strand(random, i, Strands.Length, WindProfile);
        for (int i = 0; i < Mantle.Length; i++) Mantle[i] = new Strand(random, i, Mantle.Length, MantleProfile);
        for (int i = 0; i < Core.Length; i++) Core[i] = new Strand(random, i, Core.Length, CoreProfile);
    }
}
