using System;
using System.IO;
using System.Runtime.InteropServices;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace 伊蕾娜.ElainaModSkills.Skills.Ice;

// 与 export-game.cjs 的 60 Hz 曲线、母带逐帧对应。服务端只读这些时刻，不加载图形资源。
internal static class SpireTimeline
{
    internal static int Length => 681;
    internal static int Lift => 206;
    internal static int Cut => 321;
    internal static int White => 540;
    internal static int Reveal => 219;
    internal static int ClearWall => 335;
    internal static int Plunge => 359;
    internal static int Contact => 369;
    private static float RiseStart => 1.18f;
    private static float LeadHeight => .19f;
    private static float LaunchZoom => 1.16f;
    private static float AccelerationSeconds => 1.04f;
    private static float FlightSpeed => 1.74f;
    // 高度以未运镜时的视野为单位。先抬镜看清起飞，再加速追上冰核，穿云前不减速。
    internal static (float Follow, float Height, float Zoom) Ascent(int tick)
    {
        float t = tick / 60f;
        float follow = MathHelper.SmoothStep(0, 1, t / RiseStart);
        float flight = Math.Max(0, t - RiseStart);
        float ramp = Math.Min(flight, AccelerationSeconds);
        float height = LeadHeight * follow + FlightSpeed * (ramp * ramp / (2 * AccelerationSeconds) + flight - ramp);
        float zoom = MathHelper.SmoothStep(MathHelper.Lerp(1, LaunchZoom, follow), 1, flight / AccelerationSeconds);
        return (follow, height, zoom);
    }
    internal static bool Hit(int age) => age == Contact || age == Contact + 33 || age == Contact + 60 || age == Contact + 78;
    internal static bool Aerial(int age) => age >= Lift && age < Cut;
    internal static bool Field(int age) => age >= Cut && age < White;
    internal static bool Model(int age) => age >= Reveal && age < ClearWall || age >= Plunge && age < White;
}

internal sealed class SpireRenderer : IDisposable
{
    [StructLayout(LayoutKind.Sequential)]
    internal struct Shot
    {
        internal Vector4 Cam, Tower, Lens, Optical, Magic, Waves, Stage;
        internal readonly Vector2 Pivot(float aspect) => new(.5f + Cam.W / (1600 * aspect), Cam.Y / 800);
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct Chip : IVertexType
    {
        public Vector2 Corner;
        public Vector4 Box, Style;
        public float Defocus;
        private static readonly VertexDeclaration Format = new(
            new VertexElement(0, VertexElementFormat.Vector2, VertexElementUsage.Position, 0),
            new VertexElement(8, VertexElementFormat.Vector4, VertexElementUsage.TextureCoordinate, 0),
            new VertexElement(24, VertexElementFormat.Vector4, VertexElementUsage.TextureCoordinate, 1),
            new VertexElement(40, VertexElementFormat.Single, VertexElementUsage.TextureCoordinate, 2));
        public readonly VertexDeclaration VertexDeclaration => Format;
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    private struct Stamp
    {
        public short X, Y, W, H, Rotation;
        public byte Kind;
        public short Seed;
        public byte Alpha, Blur;
    }

    private readonly GraphicsDevice device;
    private readonly Effect fx;
    private readonly Texture2D ice, sky, veins, flakes;
    private readonly byte[] track;
    private readonly int[] offsets = new int[SpireTimeline.Length];
    private readonly VertexBuffer mesh;
    private readonly VertexDeclaration format;
    private readonly Chip[] chips;
    private readonly short[] indices;
    private RenderTarget2D canvas;
    private static float ShelfDepth => 58f;
    private static float Dusk => .65f;
    private static int BlurIntervals => 15;
    internal static float Aspect(int w, int h) => w / (2f * h);
    internal Shot Frame(int tick) => MemoryMarshal.Read<Shot>(track.AsSpan(offsets[tick]));

    internal SpireRenderer(GraphicsDevice gd, Effect shader, Texture2D icefield, Texture2D clouds,
        Texture2D material, Texture2D shards, byte[] bytes)
    {
        device = gd;
        fx = shader;
        ice = icefield;
        sky = clouds;
        veins = material;
        flakes = shards;
        track = bytes;
        int count = BitConverter.ToUInt16(track, 0);
        format = new VertexDeclaration(new VertexElement(0, VertexElementFormat.Vector3, VertexElementUsage.Position, 0),
            new VertexElement(12, VertexElementFormat.Vector3, VertexElementUsage.Normal, 0),
            new VertexElement(24, VertexElementFormat.Vector4, VertexElementUsage.TextureCoordinate, 0));
        mesh = new VertexBuffer(device, format, count, BufferUsage.WriteOnly);
        mesh.SetData(track, 2, count * format.VertexStride);
        int p = 2 + count * format.VertexStride, maximum = 0;
        for (int t = 0; t < offsets.Length; t++)
        {
            offsets[t] = p;
            p += Marshal.SizeOf<Shot>();
            for (int n; (n = BitConverter.ToUInt16(track, p)) != 0;)
            {
                maximum = Math.Max(n, maximum);
                p += 3 + n * Marshal.SizeOf<Stamp>();
            }
            p += 2;
        }
        if (p != track.Length || maximum > short.MaxValue / 4) throw new InvalidDataException("Spire.bin");
        chips = new Chip[maximum * 4];
        indices = new short[maximum * 6];
        ReadOnlySpan<int> order = [0, 1, 2, 2, 1, 3];
        for (int i = 0; i < indices.Length; i++) indices[i] = (short)(i / 6 * 4 + order[i % 6]);
        for (int i = 0; i < chips.Length; i++) chips[i].Corner = new((i & 1) * 2 - 1, (i & 2) - 1);
    }

    private void Bind(int tick, int w, int h, Vector4 other, Vector2 caster)
    {
        var f = Frame(tick);
        float aspect = Aspect(w, h), t = tick / 60f;
        bool air = tick >= SpireTimeline.Lift && tick < SpireTimeline.ClearWall;
        bool world = tick < SpireTimeline.Lift || tick >= SpireTimeline.White;
        Vector2 shift = Vector2.Zero;
        if (tick < SpireTimeline.Lift)
        {
            var start = Frame(0).Magic;
            shift = (new Vector2((caster.X - .5f) * 1600 * aspect, caster.Y * 800) - new Vector2(start.X, start.Y))
                * (1 - SpireTimeline.Ascent(tick).Follow);
        }
        Vector2 pivot = f.Pivot(aspect);
        if (air)
        {
            var direction = new Vector2(MathF.Sin(f.Tower.W), MathF.Cos(f.Tower.W));
            var focus = Vector2.Lerp(new Vector2(f.Optical.X, f.Optical.Y) - f.Lens.W * MathF.Tan(f.Lens.X) * direction,
                new Vector2(f.Tower.X, f.Tower.Y), .42f);
            focus = Vector2.Lerp(focus, new Vector2(-930,-100), MathHelper.SmoothStep(0,1,(t-5.13f)/.105f));
            pivot = new(.5f + focus.X / (1600 * aspect), focus.Y / 800);
        }
        float span = f.Optical.Z;
        bool external = Math.Abs(other.Z) > Math.Abs(span / BlurIntervals);
        float weight = (air ? .67f : .79f + .1f * f.Stage.X) * (1 - f.Stage.Y);
        var ray = external ? new Vector4(other.X, other.Y, other.Z * (other.W - 1), 1) : new Vector4(pivot, span, weight);
        fx.Parameters["cam"].SetValue(f.Cam);
        fx.Parameters["tower"].SetValue(f.Tower);
        fx.Parameters["lens"].SetValue(f.Lens);
        fx.Parameters["optical"].SetValue(f.Optical);
        fx.Parameters["magic"].SetValue(f.Magic);
        fx.Parameters["waves"].SetValue(f.Waves);
        fx.Parameters["stage"].SetValue(f.Stage);
        fx.Parameters["clock"].SetValue(new Vector4(t, aspect, ShelfDepth, 1 - Dusk * MathHelper.SmoothStep(0,1,(t-1.3f)/1.45f)));
        fx.Parameters["radial"].SetValue(ray);
        fx.Parameters["view"].SetValue(new Vector4(w,h,shift.X,shift.Y));
        fx.Parameters["mode"].SetValue(new Vector4(air ? 1 : 0, tick >= SpireTimeline.Cut ? 1 : 0, world ? 0 : 1, external || air ? 0 : 1));
    }

    private void Screen(SpriteBatch batch, string pass, Texture2D texture, BlendState blend, int top = 0)
    {
        int w = device.Viewport.Width, h = device.Viewport.Height;
        if (top >= h) return;
        batch.Begin(SpriteSortMode.Immediate, blend, pass is "MistPass" or "SkyPass" ? SamplerState.LinearWrap : SamplerState.LinearClamp,
            DepthStencilState.None, RasterizerState.CullNone);
        device.Textures[1] = sky;
        device.SamplerStates[1] = SamplerState.LinearWrap;
        fx.CurrentTechnique = fx.Techniques[pass];
        fx.CurrentTechnique.Passes[0].Apply();
        batch.Draw(texture, new Rectangle(0,top,w,h-top), Color.White);
        batch.End();
    }

    internal void Background(SpriteBatch batch, int tick, bool shelf)
    {
        var v = device.Viewport;
        Bind(tick, v.Width, v.Height, default, default);
        if (shelf)
            Screen(batch,"ShelfPass",ice,BlendState.AlphaBlend,Math.Max(0,(int)(Frame(tick).Cam.Y * v.Height / 800)));
        else if (SpireTimeline.Aerial(tick)) Screen(batch,"SkyPass",sky,BlendState.Opaque);
        else Screen(batch,"PlainPass",ice,BlendState.Opaque);
    }

    internal void Draw(SpriteBatch batch, RenderTarget2D scene, int tick, Vector4 other, Vector2 caster)
    {
        int w = scene.Width, h = scene.Height;
        if (canvas == null || canvas.Width != w || canvas.Height != h || canvas.IsDisposed)
        {
            canvas?.Dispose();
            canvas = new RenderTarget2D(device, w,h,true,SurfaceFormat.Color,DepthFormat.Depth24);
        }
        Bind(tick,w,h,other,caster);
        device.SetRenderTarget(canvas);
        device.Clear(ClearOptions.DepthBuffer, Color.Transparent, 1, 0);
        batch.Begin(SpriteSortMode.Deferred,BlendState.Opaque,SamplerState.PointClamp,DepthStencilState.None,RasterizerState.CullNone);
        batch.Draw(scene,Vector2.Zero,Color.White);
        batch.End();
        if (SpireTimeline.Model(tick))
        {
            device.DepthStencilState = DepthStencilState.Default;
            device.Textures[0] = veins;
            device.SamplerStates[0] = SamplerState.LinearWrap;
            fx.CurrentTechnique = fx.Techniques["MountainPass"];
            fx.CurrentTechnique.Passes[0].Apply();
            device.SetVertexBuffer(mesh);
            device.DrawPrimitives(PrimitiveType.TriangleList, 0, mesh.VertexCount/3);
            device.SetVertexBuffer(null);
            device.DepthStencilState = DepthStencilState.None;
        }
        if (tick >= SpireTimeline.Plunge) Screen(batch,"MistPass",sky,BlendState.AlphaBlend);
        Particles(tick);
        device.SetRenderTarget(scene);
        Screen(batch,tick < SpireTimeline.Lift ? "CastPass" : "FinishPass",canvas,BlendState.Opaque);
        device.Textures[1] = null;
        device.SamplerStates[1] = SamplerState.LinearClamp;
    }

    private void Particles(int tick)
    {
        var data = track.AsSpan(offsets[tick]+Marshal.SizeOf<Shot>());
        device.Textures[0] = flakes;
        device.SamplerStates[0] = SamplerState.LinearClamp;
        device.Textures[1] = veins;
        device.SamplerStates[1] = SamplerState.LinearWrap;
        fx.CurrentTechnique = fx.Techniques["ParticlePass"];
        fx.CurrentTechnique.Passes[0].Apply();
        while (true)
        {
            int count = BitConverter.ToUInt16(data);
            if (count == 0) break;
            device.BlendState = data[2] == 1 ? BlendState.Additive : BlendState.NonPremultiplied;
            int size = count * Marshal.SizeOf<Stamp>();
            var records = MemoryMarshal.Cast<byte, Stamp>(data.Slice(3, size));
            for (int i = 0; i < count; i++)
            {
                var r = records[i];
                var box = new Vector4(r.X/8f,r.Y/8f,r.W/16f,r.H/16f);
                var style = new Vector4(r.Rotation/5000f,r.Kind,r.Seed/4096f,r.Alpha/128f);
                for (int j = 4*i; j < 4*i+4; j++)
                {
                    chips[j].Box = box;
                    chips[j].Style = style;
                    chips[j].Defocus = r.Blur/255f;
                }
            }
            device.DrawUserIndexedPrimitives(PrimitiveType.TriangleList,chips,0,count*4,indices,0,count*2);
            data = data[(3+size)..];
        }
    }

    public void ReleaseTarget()
    {
        canvas?.Dispose();
        canvas = null;
    }
    public void Dispose()
    {
        ReleaseTarget();
        mesh.Dispose();
        format.Dispose();
    }
}
