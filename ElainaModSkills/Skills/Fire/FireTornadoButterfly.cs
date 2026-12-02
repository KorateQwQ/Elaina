using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

internal static class FireTornadoTiming
{
    internal static int FadeTicks => 60;
    // 原 220 帧中扣除由新开场替代的 60 帧渐入。
    internal static int LifetimeTicks => 160;
}

/// <summary>常态蝶绕外缘上升，散场蝶从龙卷轴心沿同向扩张的螺旋飞出。</summary>
internal sealed class FireTornadoButterfly
{
    static float AmbientLife => 80f;
    static float CoreRadiusFraction => .035f;
    static float OpenTicks => 52f;
    static float LaunchBlendTicks => 14f;
    static float OpeningDrift => .0007f;
    static float CruiseRiseVariation => .05f;
    static float AmbientTurnPerTick => .028f;
    static float GlideVariation => .24f;
    static float LiftOnWingbeat => .42f;
    internal static float ReleaseSize => 1.27f;
    static float FadeInTicks => 9f;
    static float FadeOutTicks => 30f;
    static float MaxLean => .90f;
    static float SideViewAngle => 1.02f;
    static float WingPitch => -.20f;
    static float BackOpacity => .74f;

    internal static int Emissions(ButterflySettings settings, int age, int remaining, int fadeTicks, out int first)
    {
        first = -1;
        if (remaining > fadeTicks) return settings.AmbientInterval > 0 && age >= fadeTicks && (age - fadeTicks) % settings.AmbientInterval == 0 ? 1 : 0;
        int elapsed = fadeTicks - remaining - ButterflySettings.ReleaseStart;
        int span = Math.Min(fadeTicks - ButterflySettings.ReleaseStart - 1, settings.Interval * (settings.Count - 1));
        if (settings.Count == 0 || elapsed < 0 || elapsed > span) return 0;
        if (span == 0) { first = 0; return settings.Count; }
        int Through(int t) => t < 0 ? 0 : 1 + t * (settings.Count - 1) / span;
        first = Through(elapsed - 1);
        return Through(elapsed) - first;
    }

    FireTornadoSpark orbit;
    Vector2 motion;
    readonly Vector2 launchPoint;
    readonly float launchSpeed;
    Vector2 launchVelocity, offset;
    readonly float phase, speed, size, life, scale;
    readonly float flapSpeed;
    readonly bool release;
    readonly int ticksUntilEnd;
    readonly Vector2 anchor, drift;
    public int Age => (int)orbit.Age;
    public bool Alive => Age < life;
    public float Life => life;
    public float Opacity => MathHelper.SmoothStep(0, 1, Math.Clamp(Age / FadeInTicks, 0, 1)) *
        MathHelper.SmoothStep(0, 1, Math.Clamp((life - Age) / FadeOutTicks, 0, 1)) * MathHelper.Lerp(BackOpacity, 1, (1 + Depth) * .5f);
    public float Depth => MathF.Cos(orbit.Angle);
    public float Size => size * scale * (.87f + .13f * Depth);
    public float Flap => phase + Age * flapSpeed * speed;
    public Matrix Orientation
    {
        get
        {
            // 身体向实际横移方向侧倾；经过轮廓两侧、向纵深飞时，翼展自然收窄。
            float lean = Math.Clamp(MathF.Atan2(-motion.X, MathF.Max(1, -motion.Y)), -MaxLean, MaxLean);
            return Matrix.CreateRotationY(-SideViewAngle * MathF.Sin(orbit.Angle)) *
                Matrix.CreateRotationX(WingPitch) * Matrix.CreateRotationZ(lean);
        }
    }

    public FireTornadoButterfly(ButterflySettings settings, Random random, Vector2 anchor, Vector2 velocity, float scale, int releaseIndex, int ticksUntilEnd)
    {
        float Next() => (float)random.NextDouble();
        flapSpeed = settings.FlapSpeed;
        this.anchor = anchor;
        this.scale = scale;
        this.ticksUntilEnd = ticksUntilEnd;
        drift = velocity;
        release = releaseIndex >= 0;
        orbit = FireTornadoSparks.Create(random);
        if (release) orbit.HeightRatio = FireTornadoSparks.CenterHeightRatio;
        phase = Next() * MathHelper.TwoPi;
        speed = .83f + .35f * Next();
        orbit.AngularSpeed = (release ? settings.TurnSpeed : AmbientTurnPerTick) * speed;
        launchSpeed = MathHelper.Lerp(settings.SpeedMin, settings.SpeedMax, Next());
        // 起步后随同一股上升气流滑翔，保留错层出场的高度差。
        float cruiseSpeed = (settings.SpeedMin + settings.SpeedMax) * .5f;
        orbit.Rise = FireTornadoSparks.HeightRatioFromPixels(cruiseSpeed * (1 + CruiseRiseVariation * MathF.Sin(phase)));
        if (release) orbit.RadiusScale *= settings.Radius;
        size = MathHelper.Lerp(settings.SizeMin, settings.SizeMax, Next()) * (release ? ReleaseSize : 1);
        life = (release ? settings.Lifetime : AmbientLife) * (.94f + .16f * Next());
        launchPoint = offset = OrbitPosition();
    }

    Vector2 OrbitPosition()
    {
        float opening = release ? MathHelper.SmoothStep(CoreRadiusFraction, 1, Math.Clamp(Age / OpenTicks, 0, 1)) : 1;
        return FireTornadoSparks.Project(orbit.Angle, orbit.HeightRatio, orbit.RadiusScale * opening);
    }

    Vector2 spawnOffset;
    Vector2 LocalPosition => release ? offset - launchPoint + spawnOffset : offset;
    public Vector2 Position => anchor + drift * Math.Min(Age, ticksUntilEnd) + LocalPosition * scale;

    // 每次施法独立选点。少量蝶还会检查后续轨迹，大群只比较出生落点。
    internal sealed class Layout(ButterflySettings settings)
    {
        internal ButterflySettings Settings => settings;
        static int Candidates => 32;
        readonly List<(int Remaining, Vector2[] Path, float Size)> prior = new();

        public FireTornadoButterfly Create(Random random, Vector2 anchor, Vector2 velocity, float scale, int index, int remaining)
        {
            var flight = new FireTornadoButterfly(settings, random, anchor, velocity, scale, index, remaining);
            if (index < 0) return flight;
            if (settings.WidthSpread == 0 && settings.HeightSpread == 0) return flight;
            bool checkFlight = settings.Count <= 8;
            var path = RelativePath(flight, checkFlight);
            var chosenFlight = flight;
            var chosenPath = path;
            Vector2 best = Vector2.Zero;
            float bestScore = -1;
            int attempts = checkFlight ? Candidates * 24 : Candidates;
            for (int i = 0; i < attempts; i++)
            {
                // 若一整组落点都交叉，尝试另一条随机轨道，而不是固定出场顺序。
                if (i > 0 && i % Candidates == 0)
                {
                    flight = new FireTornadoButterfly(settings, random, anchor, velocity, scale, index, remaining);
                    path = RelativePath(flight, true);
                }
                float angle = (float)random.NextDouble() * MathHelper.TwoPi;
                float radius = .5f * MathF.Sqrt((float)random.NextDouble());
                var candidate = new Vector2(MathF.Cos(angle)*settings.WidthSpread, MathF.Sin(angle)*settings.HeightSpread)*radius;
                float score = float.MaxValue;
                foreach (var other in prior)
                {
                    int ahead = checkFlight ? other.Remaining-remaining : 0;
                    int samples = Math.Min(path.Length, other.Path.Length-ahead);
                    float wings = flight.size + other.Size;
                    for (int k=0; k<samples; k+=3)
                        score = Math.Min(score, Vector2.DistanceSquared(candidate + path[k], other.Path[k+ahead])/(wings*wings));
                    if (score <= bestScore) break;
                }
                if (score > bestScore) { best = candidate; bestScore = score; chosenFlight = flight; chosenPath = path; }
                if (bestScore >= 2.25f) break;
            }
            chosenFlight.spawnOffset = best;
            for (int k=0; k<chosenPath.Length; k++) chosenPath[k] += best;
            prior.Add((remaining,chosenPath,chosenFlight.size));
            return chosenFlight;
        }

        static Vector2[] RelativePath(FireTornadoButterfly flight, bool checkFlight)
        {
            var path = new Vector2[checkFlight ? (int)flight.Life + 1 : 1];
            if (!checkFlight) return path;
            var sample = (FireTornadoButterfly)flight.MemberwiseClone();
            for (int i = 1; i < path.Length; i++) { sample.Step(); path[i] = sample.LocalPosition; }
            return path;
        }
    }

    public void Step()
    {
        Vector2 previous = offset;
        // 沿用火星的圆柱投影和深度分层，蝶的位移按振翅与滑翔节奏推进。
        orbit.Age++;
        orbit.Angle += orbit.AngularSpeed * (1 + GlideVariation * MathF.Sin(Flap * .5f));
        orbit.HeightRatio += orbit.Rise * (1 + LiftOnWingbeat * MathF.Cos(Flap));
        orbit.RadiusScale += OpeningDrift;
        var target = OrbitPosition();
        if (Age == 1)
        {
            Vector2 direction = target - launchPoint;
            launchVelocity = direction.LengthSquared() > 0 ? Vector2.Normalize(direction) * launchSpeed : -Vector2.UnitY * launchSpeed;
        }
        float blend = MathHelper.SmoothStep(0, 1, Math.Clamp((Age - 1) / LaunchBlendTicks, 0, 1));
        offset = Vector2.Lerp(launchPoint + Age * launchVelocity, target, blend);
        motion = offset - previous;
    }
}
