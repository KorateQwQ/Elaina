using Microsoft.Xna.Framework;
using static System.MathF;
using static 伊蕾娜.ElainaModSkills.Skills.Lightning.ThunderRules;
using static 伊蕾娜.ElainaModSkills.Skills.Lightning.ThunderPalette;

namespace 伊蕾娜.ElainaModSkills.Skills.Lightning;

// 归一化蓄力进度映射到网页的 0.70 秒时间轴。爆裂后改用独立的雷暴帧数，星环留在出手点。
internal static class ThunderOpening
{
    private static float Scale => .83f;
    private static float Seal => 44f;
    private static float Spread => .048f;
    private static float ReferenceCharge => .70f;
    internal static float BurstLife => .82f;
    private static int IncomingCount => 144;
    private static int MoteCount => 228;
    private static float Expansion(float age) => 1 - Exp(-Max(0, age) / Spread);

    internal static void Gather(ThunderBatch batch, Vector2 p, float u, uint seed)
    {
        float s = Scale, t = u * ReferenceCharge;
        float power = Smooth(0, .22f, t) * (.55f + .45f * u);
        float r = (Seal + 57 * (1 - u * u)) * s, turn = -1.12f + u * .94f;
        batch.Glow(p, r * 2, r * 2, Blue, .32f * power);
        batch.Sprite(p, r, r, turn, 3, Blue, 1.08f * power, (1.32f + u) * s, .22f * (1 - u));
        batch.Star(p, (22 + 19 * u) * s, turn, 1.51f * power, .028f);
        batch.Glow(p, 44 * s, 44 * s, Cyan, power * .81f);
        batch.Glow(p, 94 * s, 94 * s, Cyan, Pow(u, 4) * .84f);
        var rng = new ThunderRandom(seed);
        int count = IncomingCount;
        for (int i = 0; i < count; i++)
        {
            float progress = Sqrt(.0064f + 1.16f * (i + rng.Next()) / count) - .08f;
            float birth = (ReferenceCharge - .30f) * progress;
            if (birth > t) break;
            float speed = MathHelper.Lerp(540, 1510, Pow(progress, 1.35f)) * rng.Next(.94f, 1.14f);
            float start = Min(435, speed * (ReferenceCharge - .05f - birth)) * (.38f + .62f * Sqrt(rng.Next()));
            float angle = rng.Next(0, Tau), size = rng.Next(1.22f, 3.13f), phase = rng.Next(0, Tau);
            float age = t - birth, f = age * speed / start;
            if (f >= 1) continue;
            float d = start * (1 - f) * (.38f * f + 1) * s;
            float tail = Min(d * .67f, speed * (.62f + .76f * f) * .026f * s);
            float alpha = Smooth(0, .054f, age) * Smooth(0, 13 * s, d) * (.85f + .15f * Sin(t * 22 + phase));
            batch.Droplet(p + Direction(angle) * d, size * s, angle + PI, tail, alpha, i % 8 == 0);
        }
    }

    internal static void Burst(ThunderBatch batch, Vector2 p, float age, uint seed)
    {
        if (age < 0 || age >= BurstLife) return;
        float s = Scale, front = Expansion(age), heat = 1 - front;
        float power = 1 - Smooth(.16f, .55f, age), spin = Exp(-age / .19f), turn = -.18f + 1.97f * (1 - spin);
        float r = MathHelper.Lerp(41, 394, front) * s;
        batch.Glow(p, r * 1.42f, r * 1.42f, Violet, power * .21f);
        batch.Glow(p, r * .77f, r * .77f, Blue, power * (.39f + heat));
        for (int i = 1; i <= 7; i++)
            batch.Star(p, r * (1 - .061f * i), turn - i * .081f * spin, power * spin * (8 - i) * .026f, .014f);
        batch.Star(p, r * 1.35f, turn, power * .69f, .009f);
        batch.Star(p, r, turn, power * (1.72f + 1.4f * heat), .012f + .024f * heat);
        float core = (67 + 146 * heat) * s;
        batch.Glow(p, core, core, White, power * (1 + heat));
        batch.Glow(p, (400 + 662 * heat) * s, 4 + 24 * heat, Cyan, power * (.22f + 2.1f * heat));
        float radius = MathHelper.Lerp(Seal, 574, front) * s;
        float ringPower = 1 - Smooth(.14f, .52f, age), dissolve = Smooth(.102f, .52f, age);
        batch.Sprite(p, radius, radius, turn * .6f, 3, Blue, (1.3f + heat) * ringPower, (2.8f + 13 * heat) * s, dissolve);
        batch.Sprite(p, radius * .953f, radius * .953f, turn * .82f, 3, Cyan, .64f * ringPower, (1.1f + 3 * heat) * s, dissolve + .17f);
        batch.Flash += .42f * Exp(-age / .051f) + .18f * Bell(age, .54f, .064f);
        float previous = Expansion(age - .017f);
        var rng = new ThunderRandom(seed);
        for (int i = 0; i < MoteCount; i++)
        {
            float angle = rng.Next(0, Tau), distance = rng.Next(.48f, 1.32f), phase = rng.Next(0, Tau);
            float size = rng.Next(.74f, 2.67f), u = age / rng.Next(.32f, .81f);
            if (u >= 1) continue;
            float d = (Seal * .83f + 492 * front + 94 * age) * s * distance;
            float alpha = (1 - Smooth(.32f, 1, u)) * (.73f + .27f * Sin(age * 26 + phase)) * (1 + .75f * heat);
            float length = (11 + 492 * (front - previous)) * s * distance;
            batch.Droplet(p + Direction(angle) * d, (size * 1.26f + .34f) * s * (1 - .44f * u), angle, length, alpha, i % 6 == 0);
        }
    }
}
