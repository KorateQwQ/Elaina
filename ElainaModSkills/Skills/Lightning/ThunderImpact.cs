using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using static System.MathF;
using static 伊蕾娜.ElainaModSkills.Skills.Lightning.ThunderPalette;
using static 伊蕾娜.ElainaModSkills.Skills.Lightning.ThunderRules;

namespace 伊蕾娜.ElainaModSkills.Skills.Lightning;

internal sealed partial class ThunderBolt
{
    private readonly record struct Arc(Vector2 Offset, Vector2 Radius, int Side, bool Jump, float Angle,
        float Delay, float Life, int Frame, float Rate);
    private readonly record struct Spike(float Angle, float Length, float Width, float Delay, float Life, float Slant, float Light);
    private readonly record struct Particle(Vector2 Origin, Vector2 Velocity, float Life, float Delay, float Radius, float Phase, bool Glint);
    private readonly record struct RimPoint(Vector2 Offset, float Width, float Shift);

    private readonly List<Arc> arcs = new(24);
    private readonly List<Spike> spikes = new(14);
    private readonly List<Particle> sparks = new(96), fragments = new(240);
    private readonly RimPoint[] rim = new RimPoint[129];
    private float frontSize, frontPhase;
    private static float SparkSpeed => .5f;
    private static float Gravity => 1280f;
    private static float MaxDrop => 88f;
    private static float MaxGroundStep => 32f;
    private static float GroundSpan => 460f;
    private float[] ground = [];
    private float firstX, groundLeft, groundRight;

    // 从接地点逐格跟随同一层地表，既能爬长坡，也不会把头顶的悬台接到脚下。
    private void SampleGround()
    {
        int half = (int)Ceiling(GroundSpan * Size / 16f) + 1;
        int count = half * 2 + 1;
        if (ground.Length != count) ground = new float[count];
        firstX = End.X - half * 16;
        ground[half] = End.Y;
        groundLeft = FollowGround(half, -1);
        groundRight = FollowGround(half, 1);
    }

    private float FollowGround(int center, int side)
    {
        // Surface 未命中时返回查询下界，多查一像素以区分空列和恰好可达的台阶。
        float step = MaxGroundStep, range = step + 1, bottom = End.Y + MaxDrop;
        for (int i = center + side; i >= 0 && i < ground.Length; i += side)
        {
            float x = firstX + i * 16, previous = ground[i - side];
            float y = ThunderTerrain.Surface(x, Max(Source.Y, previous - range), previous + range, collisionFrom);
            if (Abs(y - previous) > step || y > bottom)
            {
                // 空中的冲击波仍可越过边缘，但不再向另一层地形弯折。
                if (side < 0) Array.Fill(ground, previous, 0, i + 1);
                else Array.Fill(ground, previous, i, ground.Length - i);
                return (Floor(x / 16) + (side < 0 ? 1 : 0)) * 16;
            }
            ground[i] = y;
        }
        return side < 0 ? firstX : firstX + (ground.Length - 1) * 16;
    }

    private float Ground(float x)
    {
        float sample = Math.Clamp((x - firstX) / 16, 0, ground.Length - 1);
        int i = Math.Min((int)sample, ground.Length - 2);
        return MathHelper.Lerp(ground[i], ground[i + 1], sample - i);
    }

    private void BuildImpact()
    {
        SampleGround();
        float s = Size, rootSize = Sqrt(s);
        Vector2 contact = End;
        int count = (int)(7 + s * 5);
        currents.Clear();
        for (int i = 0; i < count; i++)
        {
            float a = (i + rng.Next()) * Tau / count, speed = rng.Next(.095f, .24f);
            float length = rng.Next(152, 348) * s * (.96f + .19f * Sin(a)), lift = rng.Next(2, 22) * s;
            int first = used;
            Add(Vector2.Zero);
            Divide(Vector2.Zero, Direction(a) * length, 4, .244f);
            for (int j = first; j < used; j++)
            {
                ref Vector2 p = ref nodes[j].P;
                p.X += contact.X;
                float surface = j == first ? contact.Y : Ground(p.X);
                float y = p.Y * (p.Y > 0 ? .024f : .117f) - (lift + rng.Next(-7, 8) * s) * Sin(PI * (j - first) / 16);
                p.Y = surface + Min(0, y);
            }
            currents.Add(Trace(first, rng.Next(.95f, 2.18f) * rootSize, .19f, rng.Next(0, .046f), speed, rng.Next(.33f, .63f)));
        }
        arcs.Clear();
        for (int i = 0; i < count + 4; i++)
        {
            int side = i % 2 == 0 ? 1 : -1;
            bool jump = i % 3 == 0;
            arcs.Add(new(new Vector2(side * rng.Next(62, 246), jump ? rng.Next(-37, -12) : rng.Next(-11, 33)) * s,
                new Vector2(rng.Next(43, 87), jump ? rng.Next(36, 68) : rng.Next(16, 35)) * s,
                side, jump, rng.Next(-.23f, .23f), rng.Next(.015f, .144f), rng.Next(.24f, .45f), (int)rng.Next(0, 9), rng.Next(19, 27)));
        }
        BuildFront();
        spikes.Clear();
        for (int side = -1; side <= 1; side += 2)
        for (int group = 0; group < 2; group++)
        {
            bool high = group == 0;
            float dir = high ? rng.Next(.64f, 1.02f) : rng.Next(.24f, .47f);
            float reach = high ? rng.Next(168, 228) : rng.Next(106, 157);
            for (int j = 0; j < (high ? 4 : 3); j++)
            {
                float offset = j == 0 ? 0 : (j % 2 == 1 ? 1 : -1) * (.072f + j * .039f) * rng.Next(.74f, 1.24f);
                float tilt = Max(.13f, dir + offset);
                spikes.Add(new(side == 1 ? -tilt : tilt - PI, reach * (j == 0 ? 1 : rng.Next(.52f, .89f)),
                    rng.Next(12, 23) * (j == 0 ? 1 : .63f), rng.Next(0, .016f), rng.Next(.19f, .27f),
                    rng.Next(-.58f, .58f), rng.Next(.76f, 1.31f)));
            }
        }
        sparks.Clear();
        for (int i = 0; i < 34 + 28 * s; i++)
        {
            bool ray = i % 4 == 0;
            float a = rng.Next(-PI + .075f, -.075f);
            Vector2 v = Direction(a) * ((ray ? rng.Next(1690, 2580) : rng.Next(584, 1690)) * s * SparkSpeed);
            v.Y *= rng.Next(.71f, 1);
            sparks.Add(new(contact, v, ray ? rng.Next(.19f, .31f) : rng.Next(.22f, .47f), rng.Next(.002f, ray ? .031f : .078f),
                (ray ? rng.Next(1.13f, 1.72f) : rng.Next(.51f, 1.07f)) * rootSize, rng.Next(0, Tau), ray));
        }
        fragments.Clear();
        for (int i = 0; i < 110 + s * 65; i++)
        {
            Path path = i % 4 == 0 ? forks[(int)rng.Next(0, forks.Count)] : main;
            Vector2 p = nodes[(int)rng.Next(path.First, path.Last + 1)].P;
            float side = rng.Next(-1, 1);
            Vector2 v = new((side < 0 ? -1 : 1) * (46 + Abs(side) * 142) * s, rng.Next(-83, 72) * s);
            fragments.Add(new(p, v, rng.Next(.38f, .78f), rng.Next(.126f, .293f), rng.Next(.56f, 1.34f) * rootSize, rng.Next(0, Tau), i % 10 == 0));
        }
    }

    private void BuildFront()
    {
        int first = used;
        Add(-Vector2.UnitX);
        for (int i = 1; i <= 32; i++)
        {
            float a = PI * (i + rng.Next(-.33f, .33f)) / 32;
            Vector2 next = i == 32 ? Vector2.UnitX : -Direction(a) * rng.Next(.943f, 1.053f);
            Divide(nodes[used - 1].P, next, 2, .29f);
        }
        for (int i = 0; i < rim.Length; i++)
        {
            Vector2 p = nodes[first + i].P;
            p.Y = Min(0, p.Y);
            rim[i] = new(p, rng.Next(.61f, 1.43f), rng.Next(-.014f, .014f));
        }
        used = first;
        frontPhase = rng.Next(0, Tau);
        frontSize = rng.Next(179, 222);
    }

    private void DrawFront(ThunderBatch batch, float t)
    {
        float radius = frontSize * Size * Out(t / .414f, 2.5f);
        if (radius < 3 || t >= .41f) return;
        float alpha = (1 - Smooth(.117f, .394f, t)) * (.96f + .12f * Cos(48 * t));
        float width = Sqrt(Size) * (1.42f + 2.5f * Exp(-t * 16)), erosion = Smooth(.148f, .415f, t);
        Vector2 a = new(End.X - radius, Ground(End.X - radius));
        float wa = width, distance = 0;
        for (int i = 1; i < rim.Length; i++)
        {
            var node = rim[i];
            float stretch = i == rim.Length - 1 ? radius : radius * (1 + node.Shift * Sin(.82f * i + 53 * t));
            Vector2 b = End + node.Offset * stretch;
            float edge = Max(0, 1 + node.Offset.Y);
            float surface = Ground(b.X);
            b.Y = Min(surface, b.Y + (surface - End.Y) * edge * edge);
            float wb = width * node.Width;
            batch.Line(a, b, wa, wb, distance, frontPhase, hue, .7f, erosion, alpha);
            distance += Vector2.Distance(a, b);
            a = b;
            wa = wb;
        }
    }

    private void DrawImpact(ThunderBatch batch, float t)
    {
        float s = Size, burst = Exp(-t * 12), force = burst + .28f * Bell(t, echo, .026f);
        batch.Glow(End, 412 * s, 165 * s, Blue, .48f * Exp(-t * 5.2f));
        batch.Glow(End - Vector2.UnitY * (29 * s), 129 * s, 198 * s, Cyan, force * .73f);
        batch.Glow(End, 174 * s, 41 * s, White, force * 1.38f);
        batch.Glow(End, 600 * s, 7 * s, Cyan, force * .98f);
        batch.Sprite(End, (246 + 161 * burst) * s, (77 + 41 * burst) * s, 0, 2, Cyan, force * 1.2f, .022f, 1);
        DrawFront(batch, t);
        foreach (var k in spikes)
        {
            float age = t - k.Delay;
            if (age < 0 || age >= k.Life) continue;
            float f = age / k.Life, length = k.Length * s;
            float tip = length * (.64f * Out(age / .062f, 2.45f) + 1.04f * Out(f, 1.55f));
            float tail = length * .88f * Smooth(.24f, 1, f), fade = Smooth(.32f, 1, f);
            batch.Sprite(End + Direction(k.Angle) * ((tip + tail) * .5f), (tip - tail) * .5f, k.Width * s * (1.15f - .68f * f),
                k.Angle, 4, Cyan, k.Light * (1 - fade), k.Slant, .65f * fade);
        }
        foreach (var arc in arcs)
        {
            float age = t - arc.Delay;
            if (age <= 0 || age >= arc.Life) continue;
            float f = age / arc.Life, march = Out(f / .79f, 2.6f);
            float x = End.X + arc.Offset.X * (.26f + .74f * march);
            if (x < groundLeft || x > groundRight) continue;
            float y = Ground(x) + Min(0, arc.Offset.Y) * march - arc.Radius.Y * .45f;
            int frame = arc.Frame + (int)(age * arc.Rate);
            float power = Smooth(0, .038f, age) * (1 - Smooth(.24f, 1, f));
            batch.Sprite(new(x, y), arc.Radius.X, arc.Radius.Y, arc.Angle, 5, Cyan, power * 1.34f,
                arc.Jump ? 4 + frame % 5 : frame % 4, arc.Side);
        }
        foreach (var path in currents)
        {
            float age = t - path.Start;
            if (age < 0 || age >= path.Life) continue;
            float f = age / path.Life;
            float strength = (.95f + .32f * Sin(path.Phase + Floor(age * 31) * 2)) * (1 - Smooth(.48f, 1, f));
            Stroke(batch, path, Out(age / path.Travel, 1.73f), Smooth(.35f, 1.15f, f), .68f + .65f * Exp(-age * 7),
                strength, Smooth(.44f, 1.2f, f), hue * .72f, .74f, Sin(path.Phase + Floor(age * 35) * 3.1f) * s * 2.7f, age < path.Travel);
        }
        foreach (var m in sparks)
        {
            float age = t - m.Delay;
            if (age <= 0 || age >= m.Life) continue;
            float u = age / m.Life;
            Vector2 p = SparkOffset(m.Velocity, age);
            if (p.Y > 0) continue;
            Vector2 v = p - SparkOffset(m.Velocity, Max(0, age - (m.Glint ? .068f : .046f)));
            float length = v.Length(), r = m.Radius * (1 - .48f * u), pad = 3.75f * r + batch.Pixel;
            float light = (1 - Smooth(.48f, 1, u)) * (.96f + .13f * Cos(t * 37 + m.Phase)) * Smooth(0, .012f, age);
            if (length > 0) batch.Sprite(End + p - v * .5f, length * .5f + pad, pad, Atan2(v.Y, v.X), 1,
                m.Glint ? White : Cyan, light * (m.Glint ? 1.75f : 1.39f), r, length);
        }
    }

    private Vector2 SparkOffset(Vector2 velocity, float t) => velocity * ((1 - Exp(-4.85f * t)) / 4.85f)
        + Vector2.UnitY * (.5f * Gravity * Size * t * t);

    private void DrawFragments(ThunderBatch batch, float t)
    {
        foreach (var m in fragments)
        {
            float age = t - m.Delay;
            if (age < 0 || age >= m.Life) continue;
            float u = age / m.Life;
            Vector2 p = m.Origin + m.Velocity * ((1 - Exp(-3.1f * age)) / 3.1f);
            float blink = .46f + .54f * Pow(.5f + .5f * Sin(age * 23 + m.Phase), 3);
            float alpha = Smooth(0, .029f, age) * (1 - Smooth(.38f, 1, u)) * blink;
            float r = Max(.78f * batch.Pixel, m.Radius * (1 - .32f * u));
            batch.Glow(p, r * 6.1f, r * 6.1f, Blue, alpha * .57f);
            batch.Sprite(p, r * 2.35f, r * 3.48f, m.Phase, 0, White, alpha * 2.36f);
            if (m.Glint) batch.Star(p, r * 7.5f, m.Phase, alpha * .95f, .016f);
        }
    }
}
