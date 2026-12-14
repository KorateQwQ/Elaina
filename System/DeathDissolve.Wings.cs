using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using 伊蕾娜.ElainaModSkills.Skills.Fire;

namespace 伊蕾娜.System;

internal sealed partial class DeathDissolve
{
    private readonly record struct Route(int Tick, float X, float Y, int Life, float Sway, float Scale);
    private readonly record struct Flight(int Birth, Vector2 Source, Route Route, float Radius, float Phase, float Rate);

    // 位移为世界像素，原片中每个角色像素占两格。出生时刻按消融时长等比调整。
    private static Route[] Routes => [
        new(0, 39.5f, -59.5f, 122, 4, .80f), new(10, -17, -73, 123, 5, .95f),
        new(23, 59.5f, -33.5f, 124, 6, .68f), new(35, -60, -54.5f, 125, 5, .85f),
        new(45, 24.5f, -68, 127, 6, .88f), new(56, -38.5f, -34.5f, 115, 5.5f, .95f),
        new(67, 49.5f, -52, 116, 6, .62f), new(75, -16, -64.5f, 127, 3.5f, .73f),
        new(86, 29, -65.5f, 145, 6, 1.04f)
    ];
    // 路线表时间坐标的分母，与可调的实际消融时长分开。
    private const int ReferenceTicks = 90;
    private static int FadeInTicks => 10;
    private static int FadeOutTicks => 30;
    private static int OpenTicks => 14;
    private static int FoldTicks => 28;
    private static int TrailTicks => 15;
    private static int TrailInterval => 2;
    private static float WingScale => 1f;
    private static float SwayRate => 7.5f;
    private static float Pitch => -.2f;
    private static float Yaw => .64f;
    private static float TurnRate => .052f;
    private static float MaxLean => .88f;
    private static float WingGlow => .40f;
    private static float OutlineWidth => 1.12f;
    private static float CoreWidth => .55f;
    private static Vector3 OutlineInk => new(1.5f, .32f, .67f);
    private static Vector3 CoreInk => new(1.35f, .87f, .97f);
    private static float TrailSize => .56f;
    private static int TrailInTicks => 12;
    private static int TrailOutTicks => 14;
    private static int FlashLead => 24;
    private static int FlashIn => 18;
    private static int FlashEnd => 9;
    private static int FlashOut => 14;
    private readonly Route[] routes;

    private void ReleaseWings(Vector2 source)
    {
        for (int i = 0; i < routes.Length; i++)
        {
            var route = routes[i];
            if (elapsed != route.Tick * duration / ReferenceTicks) continue;
            float size = MathHelper.Lerp(FireButterflyTuning.SizeMin, FireButterflyTuning.SizeMax, Noise(751 + i));
            flights.Add(new Flight(elapsed, source, route, size * route.Scale, Noise(961 + i) * MathHelper.TwoPi,
                FireButterflyTuning.FlapSpeed * (.74f + .24f * Noise(287 + i))));
        }
    }

    private Vector2 Position(Flight b, int age)
    {
        float t = Math.Clamp(age / (float)b.Route.Life, 0, 1);
        float beat = b.Phase + age * b.Rate;
        float swing = MathF.Sin(b.Phase + SwayRate * t) - MathF.Sin(b.Phase);
        float arc = MathF.Sin(MathHelper.Pi * t);
        float x = b.Route.X * (t + .08f * arc) + b.Route.Sway * swing * Ease(t * 5)
            + MathF.Sin(beat * .5f) - MathF.Sin(b.Phase * .5f);
        float y = b.Route.Y * (t + .055f * arc) - .9f * (MathF.Sin(beat) - MathF.Sin(b.Phase)) - 1.75f * swing;
        return Mirror(b.Source + new Vector2(x, y)) + Vector2.UnitY * (wake[b.Birth] * WingDrag);
    }

    private static float Opacity(Flight b, int age) => Ease((age + 1f) / FadeInTicks) * Ease((b.Route.Life - age) / (float)FadeOutTicks);
    private static float Size(Flight b, int age) => b.Radius * WingScale * (.23f + .77f * Ease(age / (float)OpenTicks)) *
        (.42f + .58f * Ease((b.Route.Life - age) / (float)FoldTicks));

    private void DrawTrail(SpriteBatch batch, Vector2 center, Flight b)
    {
        int age = elapsed - b.Birth;
        var pos = center + Position(b, age);
        Glow(batch, pos, new Vector2(Size(b, age) * 4.3f), WingGlow * Opacity(b, age));
        for (int i = TrailInterval; i < TrailTicks && i <= age; i += TrailInterval)
        {
            int prior = age - i;
            if (prior >= b.Route.Life) continue;
            var p = center + Position(b, prior) + new Vector2(direction * .135f * i * MathF.Sin(i * 10.5f + b.Phase), .1125f * i);
            float strength = (1 - i / (float)TrailTicks) * Ease(prior / (float)TrailInTicks) * Ease((b.Route.Life - prior) / (float)TrailOutTicks);
            specks.Add(new Speck(p, SparkPale * (.86f * strength), TrailSize, .19f * strength, 0));
        }
        int remaining = b.Route.Life - age;
        float flash = Ease((FlashLead - remaining) / (float)FlashIn) * Ease((remaining + FlashEnd) / (float)FlashOut);
        if (flash > 0) specks.Add(new Speck(pos, Color.Transparent, 0, 0, flash));
    }

    internal void DrawWings(GraphicsDevice device, Vector2 screen, Matrix transform, Vector2 waist)
    {
        if (flights.Count == 0) return;
        var center = Terraria.Utils.Round(waist - screen);
        var sampler = device.SamplerStates[0];
        var rasterizer = device.RasterizerState;
        var texture = device.Textures[0];
        var indices = device.Indices;
        foreach (var b in flights)
        {
            int age = elapsed - b.Birth;
            float alpha = Opacity(b, age);
            if (alpha <= 0) continue;
            var delta = Position(b, age + 3) - Position(b, Math.Max(0, age - 3));
            float lean = Math.Clamp(MathF.Atan2(-delta.X, Math.Max(2.5f, -delta.Y)), -MaxLean, MaxLean);
            var orientation = Matrix.CreateRotationY(direction * Yaw * MathF.Sin(b.Phase + age * TurnRate)) *
                Matrix.CreateRotationX(Pitch) * Matrix.CreateRotationZ(lean);
            float size = Size(b, age), beat = b.Phase + age * b.Rate;
            var position = center + Position(b, age);
            wings.DrawTinted(transform, position, orientation, size, beat, alpha, OutlineInk, OutlineWidth);
            wings.DrawTinted(transform, position, orientation, size, beat, alpha, CoreInk, CoreWidth);
        }
        device.Indices = indices;
        device.Textures[0] = texture;
        device.RasterizerState = rasterizer;
        device.SamplerStates[0] = sampler;
    }
}
