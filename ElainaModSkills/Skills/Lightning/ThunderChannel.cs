using System;
using Microsoft.Xna.Framework;
using static System.MathF;
using static 伊蕾娜.ElainaModSkills.Skills.Lightning.ThunderPalette;
using static 伊蕾娜.ElainaModSkills.Skills.Lightning.ThunderRules;

namespace 伊蕾娜.ElainaModSkills.Skills.Lightning;

internal sealed partial class ThunderBolt
{
    internal void Draw(ThunderBatch batch, int tick)
    {
        if (nodes[main.Last].Distance <= 0) return;
        float t = tick / 60f;
        if (t < .56f)
        {
            float impulse = t < 0 ? 0 : Exp(-t * 10.6f) * Pow(Size, 1.7f);
            float light = (.47f * Bell(t, -.069f, .058f) + impulse * .88f + .25f * Bell(t, echo, .035f)
                + .14f * Bell(t, .146f, .128f)) * Sqrt(Size);
            batch.Flash += .085f * impulse;
            batch.Glow(End, 520, 276, Air, .24f * light);
            batch.Glow((Source + End) * .5f, 675, (End.Y - Source.Y) * 2, Air, .086f * light);
        }
        if (t < .41f) DrawChannel(batch, tick, t);
        if (t >= 0 && t < .91f) DrawImpact(batch, t);
        if (t > .12f) DrawFragments(batch, t);
    }

    private void DrawChannel(ThunderBatch batch, int tick, float t)
    {
        bool leader = tick < 0;
        float head = Min(1, 1 + tick / (float)DescentTicks), age = Max(0, t);
        float surge = Bell(t, .019f, .044f), pulse = Bell(t, echo, .024f);
        float width = leader ? .26f : .97f + surge * .37f + pulse * .27f - .62f * Smooth(.136f, .351f, t);
        float energy = leader ? .55f : 1.02f + .29f * surge + .24f * pulse - .39f * Smooth(.11f, .25f, t);
        float erosion = Smooth(.133f, .406f, age), shake = Sin(Floor(age * 41) * 2.07f) * Size;
        float fade = 1 - Smooth(.22f, .41f, t);
        foreach (var f in forks)
        {
            float advance = leader ? (head - f.Start) / f.Travel : 1 + Min(0, 1 - f.Start - f.Travel) / f.Travel + age * 29;
            Stroke(batch, f, advance, 0, width, energy * (.58f + .25f * Cos(f.Phase + age * 44)) * fade,
                Smooth(.09f, .306f, t), hue, .45f, shake * 1.34f);
        }
        foreach (var thread in threads)
            Stroke(batch, thread, head, 0, width, .85f * energy * fade, erosion, hue, .12f, shake * 3.2f);
        Stroke(batch, main, head, 0, width, energy * fade, erosion, hue, 1, shake * .79f);
        // 接地点回扫至云端，和回闪共用主干，不产生额外伤害。
        if (t >= 0 && t < .096f)
        {
            float u = 1 - t / .076f;
            Stroke(batch, main, u + .25f, u - .18f, width * 1.24f, 1.82f, 0, hue, 1, 0);
        }
        batch.Glow(Source, 380 * Size, 286 * Size, Blue, (.114f + .1f * surge) * fade);
    }

    private void Stroke(ThunderBatch batch, Path path, float head, float tail, float width, float power,
        float erosion, float tint, float white, float shake, bool tip = false)
    {
        if (head <= 0 || tail >= 1 || width <= 0 || power < .015f) return;
        Vector2 a = nodes[path.First].P;
        for (int i = path.First + 1; i <= path.Last; i++)
        {
            ref var prev = ref nodes[i - 1];
            ref var p = ref nodes[i];
            if (prev.T >= head) break;
            Vector2 b = p.P + p.Wobble * shake;
            b.Y = Min(path.Life == 0 ? End.Y : Ground(b.X), b.Y);
            // 贴地电流在抖动后的首次越界处收头，后面的折线即使绕回也不再绘制。
            if (path.Life > 0 && (b.X < groundLeft || b.X > groundRight))
            {
                float edge = b.X < groundLeft ? groundLeft : groundRight;
                head = Min(head, MathHelper.Lerp(prev.T, p.T, (edge - a.X) / (b.X - a.X)));
                if (head <= tail) break;
            }
            if (p.T > tail && p.T > prev.T)
            {
                float start = Math.Clamp((tail - prev.T) / (p.T - prev.T), 0, 1);
                float end = Math.Clamp((head - prev.T) / (p.T - prev.T), 0, 1);
                Vector2 last = Vector2.Lerp(a, b, end);
                batch.Line(Vector2.Lerp(a, b, start), last, MathHelper.Lerp(prev.Width, p.Width, start) * width,
                    MathHelper.Lerp(prev.Width, p.Width, end) * width, MathHelper.Lerp(prev.Distance, p.Distance, start),
                    path.Field, tint, white, erosion, power);
                if (p.T >= head)
                {
                    if (tip) batch.Glow(last, 9 * Size, 6 * Size, Cyan, .41f * power);
                    if (path.First == 0 && head < 1 && tail == 0) batch.Glow(last, 46 * Size, 76 * Size, Cyan, .8f);
                }
            }
            a = b;
        }
    }
}
