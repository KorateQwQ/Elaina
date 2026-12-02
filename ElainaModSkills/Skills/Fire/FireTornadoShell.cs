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
