using System;
using Microsoft.Xna.Framework;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

// 每股气流逐 tick 记录带头的位置。带身采样已经走过的路径。
internal sealed class FireTornadoAirflow
{
    static float OuterRadius => 226f;
    static float TurnRate => .132f;
    static float InwardPull => 1.16f;
    static float TailTicks => 25f;
    internal readonly record struct Sample(Vector2 Point, float Width, float Distance);

    internal sealed class Strand
    {
        readonly Sample[] history;
        readonly float startRadius, phase, speed, tilt, pitch, height, pull, turbulence;
        readonly int birth, duration;
        float radius, angle;
        int last;

        internal Strand(Random random, int lane, int duration)
        {
            float Between(float min, float max) => MathHelper.Lerp(min, max, random.NextSingle());
            this.duration = duration;
            birth = (int)(duration * (.03f + lane * .082f + Between(0, .045f)));
            last = birth;
            phase = Between(-MathHelper.Pi, MathHelper.Pi);
            angle = lane * 2.15f + phase * .55f;
            radius = startRadius = OuterRadius * Between(.87f, 1.18f);
            speed = TurnRate * Between(.83f, 1.2f);
            tilt = Between(-.48f, .48f);
            pitch = Between(.24f, .57f);
            height = Between(-.38f, .38f);
            pull = InwardPull * Between(.85f, 1.25f);
            turbulence = Between(.083f, .156f);
            history = new Sample[duration + 1];
            history[birth] = Head(0);
        }

        Sample Head(int age)
        {
            float wave = MathF.Sin(age * turbulence + phase);
            float x = MathF.Cos(angle) * (1 + .14f * wave);
            float y = height + tilt * x + pitch * MathF.Sin(angle) + .21f * wave + .10f * MathF.Sin(angle * 1.7f - phase);
            return new(new Vector2(x, y) * radius, (.40f + .60f * MathF.Abs(MathF.Sin(angle + phase))) * MathF.Sqrt(radius / startRadius), 0);
        }

        internal void Advance(int tick)
        {
            while (last < Math.Min(duration, tick))
            {
                int age = last - birth + 1;
                float pulse = MathF.Sin(age * turbulence + phase);
                angle += speed * (1.68f - .72f * radius / startRadius + .24f * pulse);
                radius *= Math.Max(0, 1 - pull * (1 + .30f * pulse) / (duration - last));
                var next = Head(age);
                var previous = history[last];
                history[++last] = next with { Distance = previous.Distance + Vector2.Distance(next.Point, previous.Point) };
            }
        }

        internal bool Visible(int tick) => tick > birth;

        internal Sample At(float u, int tick)
        {
            float tail = Math.Min(TailTicks, Math.Min(tick - birth, (duration - tick) * 1.8f + 2));
            float time = tick - (1 - u) * tail;
            int i = Math.Clamp((int)time, birth, last);
            int j = Math.Min(i + 1, last);
            var a = history[i];
            var b = history[j];
            float f = time - i;
            var point = Vector2.CatmullRom(history[Math.Max(i - 1, birth)].Point, a.Point, b.Point,
                history[Math.Min(j + 1, last)].Point, f);
            return new(point, MathHelper.Lerp(a.Width, b.Width, f), MathHelper.Lerp(a.Distance, b.Distance, f));
        }
    }

    internal readonly Strand[] Strands = new Strand[3];
    internal FireTornadoAirflow(int seed, int duration)
    {
        var random = new Random(seed);
        for (int i = 0; i < Strands.Length; i++) Strands[i] = new(random, i, duration);
    }
}
