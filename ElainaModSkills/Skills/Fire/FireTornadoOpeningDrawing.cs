using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

internal sealed class FireTornadoOpeningDrawing(GraphicsDevice device, Texture2D airflow, Texture2D fireAtlas) : IDisposable
{
    internal const string AirflowTexture = "Effects/Tex/Trail/AirFlow2";
    internal const string FireAtlasPath = "ElainaModSkills/Skills/Fire/FireTornadoRibbon";
    const int Segments = 64;

    // 风带：跟随蝶群的宽亮条带，开场的主要线条。
    static float WindHalfWidth => 65f;
    static float WindTextureSpeed => .021f;
    static float WindTextureLength => 238f;
    static float WindTaper => 1f;
    static Color Flame => new(255, 103, 30);
    static Color Filament => new(255, 208, 108);
    static Vector3 WindDiffuse => new(2.1f, 1.08f, .66f);
    static Vector3 WindFilamentDiffuse => new(2.3f, 1.7f, 1.1f);

    // 火焰外膜：更宽、贴图滚得更慢，提前勾出龙卷本体的体积。
    static float MantleHalfWidth => 112f;
    static float MantleTextureSpeed => .010f;
    static float MantleTextureLength => 320f;
    static float MantleTaper => .55f;
    static Color MantleFlame => new(255, 78, 18);
    static Color MantleFilament => new(255, 152, 56);
    static Vector3 MantleDiffuse => new(2.3f, 1f, .52f);
    static Vector3 MantleFilamentDiffuse => new(2.7f, 1.55f, .9f);

    // 火芯：贴轴的细亮丝，转得更快，负责聚拢的张力。
    static float CoreHalfWidth => 17f;
    static float CoreTextureSpeed => .034f;
    static float CoreTextureLength => 160f;
    static float CoreTaper => 1.1f;
    static Color CoreFlame => new(255, 196, 100);
    static Color CoreFilament => new(255, 240, 200);
    static Vector3 CoreDiffuse => new(2.8f, 2.2f, 1.5f);
    static Vector3 CoreFilamentDiffuse => new(3.6f, 3f, 2.3f);

    // 燃烧前沿从风脚向冠口爬升；时间均以本次聚拢时长为单位。
    static float MantleIgnition => .20f;
    static float WindIgnition => .26f;
    static float CoreIgnition => .39f;
    static float ClimbDelay => .19f;
    static float CatchDuration => .33f;
    static float SkinWidth => 1.20f;
    static float EdgeRadiance => 1.67f;
    static float GrowthDistance => 70f;
    static float FilamentOffset => .48f;
    static float FilamentWidth => .22f;
    static float TipCoverageGain => 4f;

    readonly record struct RibbonStyle(float HalfWidth, float Taper, float TextureSpeed, float TextureLength, float Ignition,
        Color Rim, Color Filament, Vector3 RimDiffuse, Vector3 FilamentDiffuse);

    static RibbonStyle WindStyle => new(WindHalfWidth, WindTaper, WindTextureSpeed, WindTextureLength, WindIgnition,
        Flame, Filament, WindDiffuse, WindFilamentDiffuse);
    static RibbonStyle MantleStyle => new(MantleHalfWidth, MantleTaper, MantleTextureSpeed, MantleTextureLength, MantleIgnition,
        MantleFlame, MantleFilament, MantleDiffuse, MantleFilamentDiffuse);
    static RibbonStyle CoreStyle => new(CoreHalfWidth, CoreTaper, CoreTextureSpeed, CoreTextureLength, CoreIgnition,
        CoreFlame, CoreFilament, CoreDiffuse, CoreFilamentDiffuse);

    readonly BasicEffect effect = new(device) { VertexColorEnabled = true, TextureEnabled = true };
    readonly SamplerState sampler = new() { AddressU = TextureAddressMode.Wrap, AddressV = TextureAddressMode.Clamp, Filter = TextureFilter.Linear };
    readonly VertexPositionColorTexture[] strip = new VertexPositionColorTexture[(Segments + 1) * 2];
    readonly FireTornadoAirflow.Sample[] samples = new FireTornadoAirflow.Sample[Segments + 1];

    internal void DrawAirflow(Matrix projection, Vector2 center, int age, FireTornadoAirflow flight, BlendState additive, BlendState straightAlpha)
    {
        effect.Projection = projection;
        device.DepthStencilState = DepthStencilState.None;
        device.RasterizerState = RasterizerState.CullNone;
        device.SamplerStates[0] = sampler;
        float t = age / (float)flight.Duration;
        float release = FireTornadoOpening.ReleaseProgress(age - flight.Duration);
        // 外膜先画，风带压在上面，火芯最后叠亮，视觉上由外向内聚拢。
        DrawRibbons(center, flight.Mantle, MantleStyle, t, release, age, additive, straightAlpha);
        DrawRibbons(center, flight.Strands, WindStyle, t, release, age, additive, straightAlpha);
        DrawRibbons(center, flight.Core, CoreStyle, t, release, age, additive, straightAlpha);
    }

    enum Layer { Skin, Wind, Filament, Heat }

    void DrawRibbons(Vector2 center, ReadOnlySpan<FireTornadoAirflow.Strand> strands, in RibbonStyle style,
        float t, float release, int age, BlendState additive, BlendState straightAlpha)
    {
        foreach (var strand in strands)
        {
            strand.SampleStrip(samples, t, release);
            if (samples[Segments].Distance == 0) continue;
            float growth = Math.Min(1, samples[Segments].Distance / GrowthDistance);
            for (var layer = Layer.Skin; layer <= Layer.Heat; layer++)
            {
                bool fire = layer is Layer.Skin or Layer.Heat;
                if (fire ? t <= style.Ignition : t >= style.Ignition + ClimbDelay + CatchDuration) continue;
                bool filament = layer == Layer.Filament;
                float v0 = layer == Layer.Heat ? .5f : 0f;
                float v1 = layer == Layer.Skin ? .5f : 1f;
                var tint = fire ? Vector3.One : (filament ? style.Filament : style.Rim).ToVector3();
                for (int i = 0; i <= Segments; i++)
                {
                    var sample = samples[i];
                    float u = i / (float)Segments;
                    float burn = MathHelper.SmoothStep(0, 1, Math.Clamp((t - style.Ignition - ClimbDelay * u) / CatchDuration, 0, 1));
                    Vector2 p = center + sample.Point;
                    Vector2 tangent = samples[Math.Min(Segments, i + 1)].Point - samples[Math.Max(0, i - 1)].Point;
                    Vector2 normal = new Vector2(-tangent.Y, tangent.X) / Math.Max(.001f, tangent.Length());
                    float taper = MathF.Pow(Math.Max(0, MathF.Sin(MathHelper.Pi * u)), style.Taper);
                    float width = style.HalfWidth * taper * sample.Width * growth;
                    if (filament) { p += normal * (width * FilamentOffset); width *= FilamentWidth; }
                    if (fire) width *= MathHelper.Lerp(1, SkinWidth, burn);
                    Vector2 edge = normal * width;
                    float coverage = sample.Coverage * growth * Math.Min(1, taper * TipCoverageGain) * (fire ? burn : 1 - burn);
                    var color = new Color(tint.X, tint.Y, tint.Z, coverage);
                    float texU = sample.Distance / style.TextureLength - age * style.TextureSpeed;
                    strip[2*i] = new(new Vector3(p - edge, 0), color, new(texU, v0));
                    strip[2*i + 1] = new(new Vector3(p + edge, 0), color, new(texU, v1));
                }
                device.BlendState = layer == Layer.Skin ? straightAlpha : additive;
                effect.Texture = fire ? fireAtlas : airflow;
                effect.DiffuseColor = layer switch {
                    Layer.Skin => Vector3.One, Layer.Heat => new Vector3(EdgeRadiance),
                    Layer.Wind => style.RimDiffuse, _ => style.FilamentDiffuse
                };
                effect.CurrentTechnique.Passes[0].Apply();
                device.DrawUserPrimitives(PrimitiveType.TriangleStrip, strip, 0, strip.Length - 2);
            }
        }
    }

    public void Dispose() { effect.Dispose(); sampler.Dispose(); }
}
