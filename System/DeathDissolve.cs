using System;
using System.Collections.Generic;
using KL.Drawing.PlayerPoses;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using 伊蕾娜.ElainaModSkills.Skills.Fire;

namespace 伊蕾娜.System;

/// <summary>随本次死亡姿势一起释放。只在 UpdateDead 推进，世界绘制可重复采样。</summary>
internal sealed partial class DeathDissolve
{
    internal static int DelayTicks => 2 * 60;
    internal static int DissolveTicks => 90;
    private static int EdgeTicks => 16;
    private static int WhiteTicks => 6;
    private static int WarmupTicks => 7;
    private static float WakeTicks => 125f;
    private static float WakeLength => 76f;
    private static float DustDrag => .72f;
    private static float WingDrag => .28f;
    private static Color EdgePink => new(255, 115, 177);
    private static Color EdgeWhite => new(255, 245, 250);
    private static Color LightPink => new(255, 83, 151, 0);
    private static Color SparkWhite => new(255, 241, 244);
    private static Color SparkPink => new(255, 135, 185);
    private static Color SparkPale => new(255, 195, 222);
    private static Color SparkLilac => new(223, 149, 251);
    private static Vector2 HaloSize => new(66, 47);
    private static Vector2 GroundSize => new(87, 13);
    private static float HaloIntensity => .44f;
    private static float EdgeReach => 18f;
    private static int AfterglowTicks => 29;
    private static int GlowInTicks => 12;
    private static int GlowOutTicks => 49;
    private static float SparkSize => 1f;
    private static float SparkTravel => 1f;
    private static float SparkLifetime => 1f;
    private static float GlintSize => 4.2f;
    private static float PulseRate => .315f;
    private static int FlashTicks => 3;
    private static int SizeEaseTicks => 8;
    private static float SparkGlowRatio => .32f;
    private static float GlintRatio => .053f;
    private static float GlowStrength => .29f;
    private static float FadePortion => 1f / 2.1f;
    private static float GroundOffset => 8;

    internal sealed class Art(Func<string, Texture2D> load)
    {
        internal readonly Texture2D Pixel = load("Effects/Tex/Baked/WhitePixel");
        internal readonly Texture2D Glow = load("ElainaModSkills/UICore/Assets/GlowDot");
        internal readonly Texture2D Star = load("ElainaModSkills/UICore/Assets/Star4");
    }

    internal readonly record struct Pixel(Vector2 Offset, Color Color, int Index);
    private readonly record struct Mote(int Birth, Vector2 Offset, float Life, float Drift, float Rise,
        float Wave, float Phase, float Size, float Shine, float Tint, float Curl, bool Hat);
    private readonly record struct Speck(Vector2 Position, Color Color, float Size, float Glow, float Glint);

    private readonly Art art;
    private readonly FireButterflyDrawing wings;
    private readonly Pixel[][] body;
    private readonly Pixel[] hat;
    private readonly int direction, delay, duration;
    private readonly float[] wake;
    private readonly List<Mote> motes = new();
    private readonly List<Flight> flights = new();
    private readonly List<Speck> specks = new();
    private Vector2 previousWaist;
    private int elapsed;
    internal bool Started => elapsed >= 0;
    internal bool BodyGone => elapsed >= duration;

    internal DeathDissolve(Art art, FireButterflyDrawing wings, Pixel[][] body, Pixel[] hat, int direction)
    {
        this.art = art;
        this.wings = wings;
        this.body = body;
        this.hat = hat;
        this.direction = direction;
        routes = Routes;
        delay = DelayTicks;
        duration = DissolveTicks;
        elapsed = -delay;
        wake = new float[duration];
    }

    private static float Noise(int index)
    {
        uint i = (uint)index;
        i = (i ^ (i >> 16)) * 0x7feb352du;
        i = (i ^ (i >> 15)) * 0x846ca68bu;
        return (i ^ (i >> 16)) / 4294967296f;
    }

    internal static Pixel[][] ReadStrip(Texture2D strip)
    {
        const int cell = PlayerDeathPose.Cell;
        var frames = new Pixel[Enum.GetValues<DeathPoseFrame>().Length][];
        if (strip.Width != cell || strip.Height != frames.Length * cell) throw new InvalidOperationException("死亡帧条尺寸不匹配");
        for (int i = 0; i < frames.Length; i++) frames[i] = ReadPixels(strip, new Rectangle(0, i * cell, cell, cell));
        return frames;
    }

    internal static Pixel[] ReadPixels(Texture2D texture, Rectangle source)
    {
        var colors = new Color[source.Width * source.Height];
        texture.GetData(0, source, colors, 0, colors.Length);
        var pixels = new List<Pixel>();
        var keys = new List<float>();
        for (int i = 0; i < colors.Length; i++)
        {
            if (colors[i].A == 0) continue;
            int x = i % source.Width - source.Width / 2, y = i / source.Width - source.Height / 2;
            keys.Add(-x + .19f * y + 2.6f * MathF.Sin(y * .49f + x * .32f) + 1.8f * MathF.Sin(x * .64f - y * .31f)
                + 4.1f * (Noise(i) - .5f) + 3f * (Noise(i / 2) - .5f));
            pixels.Add(new Pixel(new Vector2(x + .5f, y + .5f), colors[i], i));
        }
        if (pixels.Count == 0) throw new InvalidOperationException($"死亡动作空帧 {source}");
        var result = pixels.ToArray();
        Array.Sort(keys.ToArray(), result);
        return result;
    }

    private static float Ease(float t) => MathHelper.SmoothStep(0, 1, Math.Clamp(t, 0, 1));
    private Vector2 Mirror(Vector2 p) => new(p.X * direction, p.Y);
    private int First(Pixel[] pixels, int tick) => (tick * pixels.Length + duration - 1) / duration;

    internal void Update(int age, DeathPoseFrame frame, Vector2 waist, Vector2 hatCenter, float hatAngle)
    {
        elapsed = age - delay;
        if (!Started) return;
        if (BodyGone && motes.Count == 0 && flights.Count == 0) return;
        // 每批碎片记住出生时的轮廓。下坠时保留一部分惯性，触地后不重复发射。
        float step = waist.Y - previousWaist.Y;
        previousWaist = waist;
        if (step != 0)
            for (int i = 0; i < Math.Min(elapsed, duration); i++)
                wake[i] = Math.Max(-WakeLength, wake[i] - step * (1 - MathF.Exp(-(elapsed - i) / WakeTicks)));
        int live = 0;
        for (int i = 0; i < motes.Count; i++)
        {
            var mote = motes[i];
            if (elapsed - mote.Birth >= mote.Life) continue;
            if (live != i) motes[live] = mote;
            live++;
        }
        motes.RemoveRange(live, motes.Count - live);
        for (int i = flights.Count - 1; i >= 0; i--)
            if (elapsed - flights[i].Birth >= flights[i].Route.Life + TrailTicks) flights.RemoveAt(i);
        if (BodyGone) return;
        Emit(body[(int)frame], default, 0, false);
        if (hat != null) Emit(hat, hatCenter, hatAngle, true);
    }

    private void Emit(Pixel[] pixels, Vector2 center, float angle, bool accessory)
    {
        int first = First(pixels, elapsed), end = First(pixels, elapsed + 1);
        var source = pixels[Math.Min(first, pixels.Length - 1)].Offset;
        for (int i = first; i < end; i++)
        {
            var pixel = pixels[i];
            if (pixel.Offset.Y < source.Y) source = pixel.Offset;
            var origin = center + Mirror(pixel.Offset).RotatedBy(angle);
            int seed = elapsed * 17083 + pixel.Index * 4;
            float R(int n) => Noise(seed + n);
            float lift = R(1);
            motes.Add(new Mote(elapsed, origin, SparkLifetime * (13 + lift * lift * 79 + R(2) * 13),
                (R(3) - .43f) * (6.5f + lift * 34) + (pixel.Offset.X - .5f) * .245f,
                2 + lift * lift * (22 + 32.5f * R(4)) + R(5) * 5, 1 + 4 * R(6), R(7) * MathHelper.TwoPi,
                .35f + .76f * R(8), R(9), R(10), 4 + R(11) * 5, accessory));
        }
        if (!accessory) ReleaseWings(source);
    }

    private void Glow(SpriteBatch batch, Vector2 position, Vector2 size, float strength)
    {
        if (strength <= 0) return;
        var tex = art.Glow;
        batch.Draw(tex, position, null, LightPink * strength, 0, tex.Size() / 2, size / tex.Size(), SpriteEffects.None, 0);
    }

    private void DrawPixels(SpriteBatch batch, Pixel[] pixels, Vector2 center, float angle, Color lighting)
    {
        float ramp = .5f + .5f * Ease(elapsed / (float)WarmupTicks);
        var rotation = Matrix.CreateRotationZ(angle);
        for (int i = First(pixels, elapsed + 1); i < pixels.Length; i++)
        {
            var pixel = pixels[i];
            int left = i * duration / pixels.Length - elapsed;
            var color = pixel.Color.MultiplyRGB(lighting);
            if (left <= EdgeTicks)
            {
                var pink = Color.Lerp(EdgePink, EdgeWhite, Ease(1 - left / (float)WhiteTicks));
                color = Color.Lerp(color, pink, ramp * Ease(1 - left / (float)EdgeTicks));
            }
            var offset = Vector2.Transform(Mirror(pixel.Offset), rotation);
            batch.Draw(art.Pixel, center + offset, null, color, angle, new Vector2(.5f), 1f, SpriteEffects.None, 0);
        }
    }

    internal void Draw(SpriteBatch batch, Vector2 screen, DeathPoseFrame frame, Vector2 waist,
        Vector2 hatPosition, float angle, bool grounded)
    {
        if (BodyGone && motes.Count == 0 && flights.Count == 0) return;
        var center = Terraria.Utils.Round(waist - screen);
        if (!BodyGone && hat != null)
            DrawPixels(batch, hat, Terraria.Utils.Round(hatPosition - screen), angle, Lighting.GetColor(hatPosition.ToTileCoordinates()));
        var edge = center + Vector2.UnitX * direction * EdgeReach * (1 - 2 * Math.Min(1, elapsed / (float)duration));
        float light = HaloIntensity * Ease((elapsed + 1f) / GlowInTicks) * Ease((duration + AfterglowTicks - elapsed) / (float)GlowOutTicks);
        Glow(batch, edge, HaloSize, light);
        if (grounded) Glow(batch, edge + Vector2.UnitY * GroundOffset, GroundSize, light);
        if (!BodyGone) DrawPixels(batch, body[(int)frame], center, 0, Lighting.GetColor(waist.ToTileCoordinates()));
        // 按贴图分层提交，避免每个小光点都在白像素、光晕和星芒之间切换批次。
        specks.Clear();
        CollectMotes(center, screen);
        foreach (var flight in flights) DrawTrail(batch, center, flight);
        foreach (var p in specks)
        {
            if (p.Glow > 0) Glow(batch, p.Position, new Vector2(4 + p.Size * 2.7f), p.Glow);
            if (p.Glint > 0) Glow(batch, p.Position, new Vector2(GlintSize * 2.2f), .45f * p.Glint);
        }
        foreach (var p in specks)
            if (p.Size > 0) batch.Draw(art.Pixel, p.Position, null, p.Color, 0, new Vector2(.5f), p.Size, SpriteEffects.None, 0);
        foreach (var p in specks)
            if (p.Glint > 0) batch.Draw(art.Star, p.Position, null, SparkWhite * p.Glint, 0, art.Star.Size() / 2,
                GlintSize / art.Star.Width, SpriteEffects.None, 0);
    }

    private void CollectMotes(Vector2 center, Vector2 screen)
    {
        foreach (var m in motes)
        {
            int age = elapsed - m.Birth;
            float t = age / m.Life, drift = Ease(t);
            var p = m.Hat ? m.Offset - screen : center + m.Offset + Vector2.UnitY * (wake[m.Birth] * DustDrag);
            p.X += direction * SparkTravel * (m.Drift + m.Wave * (MathF.Sin(m.Curl * t + m.Phase) - MathF.Sin(m.Phase))) * t;
            p.Y += SparkTravel * (-m.Rise * (.68f * t + .32f * drift) + .675f * MathF.Sin(m.Phase + 8 * t) * t);
            float pulse = .5f + .5f * MathF.Sin(age * PulseRate + m.Phase);
            float alpha = Ease((1 - t) / FadePortion) * (1 - .52f * drift * pulse);
            float size = SparkSize * MathHelper.Lerp(1, m.Size * (1 - .54f * t), Ease(age / (float)SizeEaseTicks));
            float glow = m.Shine > 1 - SparkGlowRatio || age < FlashTicks ? alpha * GlowStrength * (.45f + .55f * pulse) : 0;
            var tint = age <= FlashTicks || m.Tint < .24f ? SparkWhite : m.Tint < .45f ? SparkPale : m.Tint < .82f ? SparkPink : SparkLilac;
            float glint = m.Shine > 1 - GlintRatio ? alpha * Ease((pulse - .71f) / .29f) : 0;
            specks.Add(new Speck(p, tint * alpha, size, glow, glint));
        }
    }
}
