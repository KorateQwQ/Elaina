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
    internal readonly record struct Sample(Vector2 Point, float Width, float Coverage, float Distance, float Front);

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
                    power * MathHelper.Lerp(BackCoverage, 1, front), distance, front);
            }
        }
    }

    // 风带：跟随蝶群上升的宽亮条带。
    internal readonly Strand[] Strands = new Strand[StrandCount];
    // 火焰外膜：更宽更慢，提前勾出龙卷本体的体积，让点火后的 shader 像是从这层火里长出来。
    internal readonly MantleBand[] Mantle = new MantleBand[MantleCount];
    // 火芯：贴着轴心的细亮丝，绕得更快，提供聚拢的张力。
    internal readonly Strand[] Core = new Strand[CoreCount];
    internal readonly int Duration;

    static int StrandCount => 3;
    static int MantleCount => 2;
    static int CoreCount => 2;

    static StrandProfile WindProfile => new(0f, 1f, Winding, 1f, 1f, 1f, 1f);
    // 外带是同一根转筒上的等距斜纹，不使用内圈的阵风、摆轴或独立生长轨道。
    static float MantleStart => .26f;
    static float MantleFullHeight => .75f;
    static float RevealFeather => .14f;
    static float MantleTurns => 1.40f;
    static float MantleRotation => 1.03f; // 整个聚拢阶段的转数，保持恒定角速度。
    static float MantleJitter => MathHelper.ToRadians(3f);
    static float MantleFootRadius => 158f;
    static float MantleCrownRadius => 236f;
    static float MantleDepth => .10f;
    static float MantleRearCoverage => .16f;
    static float PullStart => .70f;
    static float PulledRadiusRatio => .75f;

    internal sealed class MantleBand(Random random, int lane, int count)
    {
        // 两次随机采样只决定固定相位；不扰动斜率、转速或同一次施法中内圈的随机序列。
        readonly float phase = MathHelper.TwoPi * lane / count + MantleJitter * (random.NextSingle() - random.NextSingle());

        internal void SampleStrip(Span<Sample> samples, float t, float release)
        {
            float rise = MathHelper.SmoothStep(0,1,Math.Clamp((t-MantleStart)/(MantleFullHeight-MantleStart),0,1));
            float pull = MathHelper.SmoothStep(0,1,Math.Clamp((t-PullStart)/(1-PullStart),0,1));
            float radiusScale = MathHelper.Lerp(1,PulledRadiusRatio,pull);
            for (int i=0;i<samples.Length;i++)
            {
                float h=i/(float)(samples.Length-1);
                // 固定观察方向上 h 随时间增大：正面斜纹保持左低右高，呈向上输送的转灯观感。
                float angle=phase+MathHelper.TwoPi*(MantleTurns*h-MantleRotation*t);
                float radius=MathHelper.Lerp(MantleFootRadius,MantleCrownRadius,h)*radiusScale;
                float z=MathF.Cos(angle), front=.5f+.5f*z;
                var point=new Vector2(radius*MathF.Sin(angle),FootY-ColumnHeight*h+radius*MantleDepth*z);
                float shown=MathHelper.SmoothStep(0,1,Math.Clamp((rise*(1+RevealFeather)-h)/RevealFeather,0,1));
                float coverage=shown*(1-release)*MathHelper.Lerp(MantleRearCoverage,1,front*front);
                // 稳定的轴向材质坐标；不能用屏幕投影弧长，否则转到侧面纹理会来回滑。
                samples[i]=new(point,1,coverage,ColumnHeight*h,front);
            }
        }
    }
    static StrandProfile CoreProfile => new(.16f, .92f, Winding * 1.08f, .36f, 1.12f, 1f, .95f);

    internal FireTornadoAirflow(int seed, int duration)
    {
        Duration = duration;
        var random = new Random(seed);
        for (int i = 0; i < Strands.Length; i++) Strands[i] = new Strand(random, i, Strands.Length, WindProfile);
        for (int i = 0; i < Mantle.Length; i++) Mantle[i] = new MantleBand(random, i, Mantle.Length);
        for (int i = 0; i < Core.Length; i++) Core[i] = new Strand(random, i, Core.Length, CoreProfile);
    }
}
