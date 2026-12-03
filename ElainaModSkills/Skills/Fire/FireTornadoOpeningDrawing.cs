using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

internal sealed class FireTornadoOpeningDrawing(GraphicsDevice device, Texture2D airflow, Effect tailEffect) : IDisposable
{
    internal const string AirflowTexture = "Effects/Tex/Trail/AirFlow2";
    internal const string MantlePath = "Effects/Content/FireTornadoMantle";
    const int Segments = 64;

    // 风带：跟随蝶群的宽亮条带，开场的主要线条。
    static float WindHalfWidth => 23f;
    static float WindTextureSpeed => .021f;
    static float WindTextureLength => 238f;
    static float WindTaper => 1f;
    static Color Flame => new(255, 103, 30);
    static Color Filament => new(255, 208, 108);
    static Vector3 WindDiffuse => new(2.1f, 1.08f, .66f);
    static Vector3 WindFilamentDiffuse => new(2.3f, 1.7f, 1.1f);

    // 火芯：贴轴的细亮丝，转得更快，负责聚拢的张力。
    static float CoreHalfWidth => 10f;
    static float CoreTextureSpeed => .034f;
    static float CoreTextureLength => 160f;
    static float CoreTaper => 1.1f;
    static Color CoreFlame => new(255, 196, 100);
    static Color CoreFilament => new(255, 240, 200);
    static Vector3 CoreDiffuse => new(2.8f, 2.2f, 1.5f);
    static Vector3 CoreFilamentDiffuse => new(3.6f, 3f, 2.3f);

    static float GrowthDistance => 70f;
    static float FilamentOffset => .48f;
    static float FilamentWidth => .22f;
    static float TipCoverageGain => 4f;

    readonly record struct RibbonStyle(float HalfWidth, float Taper, float TextureSpeed, float TextureLength,
        Color Rim, Color Filament, Vector3 RimDiffuse, Vector3 FilamentDiffuse);

    static RibbonStyle WindStyle => new(WindHalfWidth, WindTaper, WindTextureSpeed, WindTextureLength,
        Flame, Filament, WindDiffuse, WindFilamentDiffuse);
    static RibbonStyle CoreStyle => new(CoreHalfWidth, CoreTaper, CoreTextureSpeed, CoreTextureLength,
        CoreFlame, CoreFilament, CoreDiffuse, CoreFilamentDiffuse);

    readonly BasicEffect effect = new(device) { Texture = airflow, VertexColorEnabled = true, TextureEnabled = true };
    readonly SamplerState sampler = new() { AddressU = TextureAddressMode.Wrap, AddressV = TextureAddressMode.Clamp, Filter = TextureFilter.Linear };
    readonly VertexPositionColorTexture[] strip = new VertexPositionColorTexture[(Segments + 1) * 2];
    readonly FireTornadoAirflow.Sample[] samples = new FireTornadoAirflow.Sample[Segments + 1];

    internal void DrawAirflow(Matrix projection, Vector2 center, int age, FireTornadoAirflow flight, BlendState additive)
    {
        device.DepthStencilState = DepthStencilState.None;
        device.RasterizerState = RasterizerState.CullNone;
        float t = age / (float)flight.Duration;
        float release = FireTornadoOpening.ReleaseProgress(age - flight.Duration);
        effect.Projection = projection;
        device.BlendState = additive;
        device.SamplerStates[0] = sampler;
        Vector3 gain = FireTornadoOpening.GatherGain(t);
        DrawLight(center, flight.Strands, WindStyle, t, release, age, gain);
        DrawLight(center, flight.Core, CoreStyle, t, release, age, gain);
    }

    internal void DrawTails(Matrix projection, Vector2 center, int age, int duration,
        FireTornadoOpening.Flight[] flights, Texture2D glow)
    {
        if (age >= duration) return;
        tailEffect.CurrentTechnique = tailEffect.Techniques["Tail"];
        tailEffect.Parameters["Transform"].SetValue(projection);
        tailEffect.Parameters["TailEmissionGain"].SetValue(FireTornadoOpening.GatherGain(age / (float)duration));
        device.Textures[0] = glow;
        device.BlendState = BlendState.AlphaBlend;
        device.SamplerStates[0] = SamplerState.LinearClamp;
        tailEffect.CurrentTechnique.Passes[0].Apply();
        float pixelsPerUnit = Math.Abs(projection.M11) * device.Viewport.Width * .5f;
        foreach (var route in flights)
            if (FireTornadoOpening.BuildTail(strip, route, center, age, duration, pixelsPerUnit))
                device.DrawUserPrimitives(PrimitiveType.TriangleStrip, strip, 0, strip.Length - 2);
    }

    void DrawLight(Vector2 center, FireTornadoAirflow.Strand[] strands, RibbonStyle style,float t,float release,int age,Vector3 gain)
    {
        foreach (var strand in strands)
        {
            strand.SampleStrip(samples,t,release);
            if (samples[Segments].Distance == 0) continue;
            for (int pass=0;pass<2;pass++)
            {
                bool filament=pass==1;
                BuildStrip(center,style.HalfWidth,style.Taper,style.TextureLength,-age*style.TextureSpeed,
                    filament?style.Filament:style.Rim,filament);
                effect.DiffuseColor=(filament?style.FilamentDiffuse:style.RimDiffuse) * gain;
                effect.CurrentTechnique.Passes[0].Apply();
                device.DrawUserPrimitives(PrimitiveType.TriangleStrip,strip,0,strip.Length-2);
            }
        }
    }

    void BuildStrip(Vector2 center,float halfWidth,float taperPower,float period,float offset,Color tint,bool filament)
    {
        float growth=Math.Min(1,samples[Segments].Distance/GrowthDistance);
        float minRadius = LightFilterRadius / (Math.Abs(effect.Projection.M11) * device.Viewport.Width * .5f);
        for(int i=0;i<=Segments;i++)
        {
            var sample=samples[i];
            Vector2 tangent=samples[Math.Min(Segments,i+1)].Point-samples[Math.Max(0,i-1)].Point;
            Vector2 normal=new Vector2(-tangent.Y,tangent.X)/Math.Max(.001f,tangent.Length());
            float taper=MathF.Pow(Math.Max(0,MathF.Sin(MathHelper.Pi*i/Segments)),taperPower);
            Vector2 p=center+sample.Point, edge=normal*(halfWidth*taper*sample.Width*growth);
            if(filament){p+=edge*FilamentOffset;edge*=FilamentWidth;}
            float coverage=sample.Coverage*growth*Math.Min(1,taper*TipCoverageGain);
            // AirFlow2 的亮线只占横截面的一小部分。尾尖保留采样宽度，以覆盖率而非几何宽度收至零。
            float radius = edge.Length();
            if (radius < minRadius)
            {
                edge = normal * minRadius;
                coverage *= radius / minRadius;
            }
            var color=new Color(new Vector4(tint.ToVector3(),coverage));
            float u=sample.Distance/period+offset;
            strip[2*i]=new(new Vector3(p-edge,0),color,new(u,0));
            strip[2*i+1]=new(new Vector3(p+edge,0),color,new(u,1));
        }
    }

    static float LightFilterRadius => 5f;

    public void Dispose() { effect.Dispose(); sampler.Dispose(); }
}
