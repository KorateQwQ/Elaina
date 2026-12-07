using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using KL.Drawing;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

internal static class FireTornadoShell
{
    internal const string GlowPath = "ElainaModSkills/Skills/Fire/FireTornadoShellGlow";
    internal const string RingPath = "ElainaModSkills/Skills/Fire/FireTornadoShellRing";
    internal static float Size => 1.10f;
    static Vector3 Radiance => new(7.8f, 3.2f, 1.12f);
    static float Coverage => .86f;
    internal static Color GlowTint => new(255, 58, 13, 0);
    static float IgnitionScale => .88f;
    static Vector2 MantleScale => new(2.6f, 4.6f);
    static float Expansion => .28f;
    internal static float Rise(int frame)
    {
        if (frame < 0) return MathHelper.Lerp(IgnitionScale, 1, FireTornadoOpening.Exposure(frame));
        float remaining = 1 - FireTornadoOpening.ReleaseProgress(frame);
        return 1 + Expansion * (1 - remaining * remaining);
    }
    internal static Vector4 Ink(int frame)
    {
        float pulse = FireTornadoOpening.Exposure(frame);
        return new(Radiance, Coverage * pulse * pulse * pulse);
    }

    static float RingStartScale => .82f;
    static Vector2 RingDissolveRange => new(.72f, .23f);
    static Vector3 RingEmbers => new(1.65f, .32f, .055f);
    static Vector3 RingFlame => new(3.5f, 1.15f, .22f);
    static Vector2 BeatPeriodTicks => new(30f, 18f);
    static float EchoPhase => .39f;
    static float EchoStrength => .52f;
    static float BeatWidth => .32f;
    // 相对于当帧环面的尺寸倍率，依次为最小、最大。主拍横向撑开、纵向压低。
    static Vector2 RingWidthRange => new(.90f, 1.12f);
    static Vector2 RingHeightRange => new(.94f, 1.18f);
    // 环心相对施法锚点的最大抖幅（世界像素），X 为左右，Y 为上下。
    static Vector2 RingShakePixels => new(7f, 11f);
    static float TremorPeriodTicks =>1.8f;

    static float BeatLobe(float phase)
    {
        float wave = global::System.MathF.Sin(MathHelper.Pi * MathHelper.Clamp(phase / BeatWidth, 0, 1));
        return wave * wave;
    }

    static void PulseRing(int frame, int duration, float gather, ref Vector2 scale, ref Vector2 offset)
    {
        float age = duration + frame;
        var period = BeatPeriodTicks;
        // 对线性增加的拍频积分，让加速过程保持连续相位。
        float cycles = age * MathHelper.Lerp(1 / period.X, 1 / period.Y, .5f * age / duration);
        float phase = cycles - global::System.MathF.Floor(cycles);
        float beat = BeatLobe(phase) + EchoStrength * BeatLobe(phase - EchoPhase);
        float tremorPhase = MathHelper.TwoPi * age / TremorPeriodTicks
            + global::System.MathF.Sin(MathHelper.TwoPi * cycles);
        float settle = MathHelper.SmoothStep(0, 1, -frame / (float)FireTornadoOpening.FlashLead - 1);
        float strength = gather * settle;
        beat = MathHelper.Clamp(beat, 0, 1);
        var width = RingWidthRange;
        var height = RingHeightRange;
        scale.X *= MathHelper.Lerp(1, MathHelper.Lerp(width.X, width.Y, beat), strength);
        scale.Y *= MathHelper.Lerp(1, MathHelper.Lerp(height.Y, height.X, beat), strength);
        offset += RingShakePixels * strength * new Vector2(global::System.MathF.Sin(tremorPhase),
            global::System.MathF.Cos(tremorPhase + MathHelper.TwoPi * phase));
    }

    internal readonly record struct RingFrame(Vector2 Offset, Vector2 Scale, Vector4 Ink, float Dissolve);

    internal static RingFrame Ring(int frame, int duration, float height)
    {
        float gather = MathHelper.SmoothStep(0, 1, 1 + frame / (float)duration);
        float pulse = FireTornadoOpening.Exposure(frame);
        float size = Size * Rise(frame) * MathHelper.Lerp(RingStartScale, 1, gather);
        var offset = new Vector2(0, 400 - height * 150) * size;
        var scale = new Vector2(1.5f, height) * size;
        if (frame >= 0) return new(offset, scale, Ink(frame), 0);

        PulseRing(frame, duration, gather, ref scale, ref offset);
        var embers = new Vector4(Vector3.Lerp(RingEmbers, RingFlame, gather), Coverage * gather);
        var ink = Vector4.Lerp(embers, new Vector4(Radiance, Coverage), pulse * pulse * pulse);
        float dissolve = MathHelper.Lerp(RingDissolveRange.X, RingDissolveRange.Y, gather) * (1 - pulse);
        return new(offset, scale, ink, dissolve);
    }

    internal static TornadoLayer Body(Texture2D wind, int frame, Vector4 ink) =>
        new(wind, Color.White, MantleScale * (Size * Rise(frame)))
        { Tilt = 1, Additive = true, EffectColor = ink };

    // 烘焙时 1000×1400 世界像素缩至 83×116，四边各留 32 个低分辨率像素给柔光。
    const int TileWidth = 147, TileHeight = 180, Columns = 6;
    internal static void DrawGlow(SpriteBatch batch, Texture2D atlas, Vector2 center, int frame)
    {
        float pulse = FireTornadoOpening.Exposure(frame);
        if (pulse <= 0) return;
        int index = frame + FireTornadoOpening.FlashLead - 1;
        index = global::System.Math.Clamp(index, 0, atlas.Height / TileHeight * Columns - 1);
        var source = new Rectangle(index % Columns * TileWidth, index / Columns * TileHeight, TileWidth, TileHeight);
        var scale = new Vector2(1000f / 83, 1400f / 116);
        var origin = new Vector2(32) + new Vector2(500, 640) / scale;
        batch.Draw(atlas, center, source, GlowTint * (pulse * pulse), 0, origin, scale, SpriteEffects.None, 0);
    }
}
