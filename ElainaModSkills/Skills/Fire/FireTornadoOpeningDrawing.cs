using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

internal sealed class FireTornadoOpeningDrawing(GraphicsDevice device, Texture2D airflow) : IDisposable
{
    internal const string AirflowTexture = "Effects/Tex/Trail/AirFlow2";
    const int Segments = 64;
    static float RibbonHalfWidth => 25f;
    static float TextureSpeed => .021f;
    static float TextureLength => 238f;
    static Color Flame => new(255, 103, 30);
    static Color Filament => new(255, 208, 108);

    readonly BasicEffect effect = new(device) { Texture = airflow, VertexColorEnabled = true, TextureEnabled = true };
    readonly SamplerState sampler = new() { AddressU = TextureAddressMode.Wrap, AddressV = TextureAddressMode.Clamp, Filter = TextureFilter.Linear };
    readonly VertexPositionColorTexture[] strip = new VertexPositionColorTexture[(Segments + 1) * 2];
    readonly FireTornadoAirflow.Sample[] samples = new FireTornadoAirflow.Sample[Segments + 1];

    internal void DrawAirflow(Matrix projection, Vector2 center, int age, FireTornadoAirflow flight, int side, BlendState additive)
    {
        effect.Projection = projection;
        device.DepthStencilState = DepthStencilState.None;
        device.RasterizerState = RasterizerState.CullNone;
        device.SamplerStates[0] = sampler;
        device.BlendState = additive;
        var mirror = new Vector2(side, 1);
        foreach (var strand in flight.Strands)
        {
            if (!strand.Visible(age)) continue;
            strand.Advance(age);
            for (int i = 0; i <= Segments; i++) samples[i] = strand.At(i / (float)Segments, age);
            float growth = Math.Min(1, samples[Segments].Distance / 70f);
            for (int pass = 0; pass < 2; pass++)
            {
                for (int i = 0; i <= Segments; i++)
                {
                    var sample = samples[i];
                    Vector2 p = center + sample.Point * mirror;
                    Vector2 tangent = mirror * (samples[Math.Min(Segments, i + 1)].Point - samples[Math.Max(0, i - 1)].Point);
                    Vector2 normal = new Vector2(-tangent.Y, tangent.X) / Math.Max(.001f, tangent.Length());
                    float taper = MathF.Sin(MathHelper.Pi * i / Segments);
                    float width = RibbonHalfWidth * taper * sample.Width * growth;
                    if (pass == 1) { p += normal * (width * .48f); width *= .22f; }
                    Vector2 edge = normal * width;
                    // Additive（SourceAlpha, One）下 RGB 与 alpha 各乘一次会把 fade 系数算两遍；
                    // RGB 保持满值，覆盖度只走 alpha 通道。
                    float coverage = growth * Math.Min(1, taper * 4);
                    var tint = (pass == 0 ? Flame : Filament).ToVector3();
                    var color = new Color(tint.X, tint.Y, tint.Z, coverage);
                    float texU = sample.Distance / TextureLength - age * TextureSpeed;
                    strip[2*i] = new(new Vector3(p - edge, 0), color, new(texU, 0));
                    strip[2*i + 1] = new(new Vector3(p + edge, 0), color, new(texU, 1));
                }
                effect.DiffuseColor = pass == 0 ? new(2.4f, 1.35f, 1f) : new(2.5f, 2f, 1.4f);
                effect.CurrentTechnique.Passes[0].Apply();
                device.DrawUserPrimitives(PrimitiveType.TriangleStrip, strip, 0, strip.Length - 2);
            }
        }
    }

    public void Dispose() { effect.Dispose(); sampler.Dispose(); }
}
