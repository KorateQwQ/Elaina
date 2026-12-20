using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

internal enum ButterflyShape { Round, Swallowtail }

internal sealed partial class FireButterflyDrawing : IDisposable
{
    internal const string LinePath = "ElainaModSkills/Skills/Recall/Assets/PortalLine";
    static float PenRadius => 1.18f;
    // 预乘颜色中超过覆盖率的部分是自发光。亮边的颜色与覆盖率分开，保留透过翼膜的背景。
    readonly record struct Palette(Color Shade, Color Tip, Color Root, Vector3 Rim, Color Core, Color Halo, Color Drop)
    {
        internal Color Edge => new(new Vector4(Rim * RimAlpha, RimAlpha));
    }
    // 翼心自身要能补回青色天空被遮掉的亮度，不靠 Bloom 或加厚亮边填暗斑。
    static Palette Fire => new(new(187, 51, 29, 130), new(250, 163, 102, 175), new(207, 77, 53, 136),
        new(2.10f, 1.09f, .69f), new(255, 244, 221, 203), new(218, 126, 74, 40), new(239, 171, 126, 77));
    // 只给外缘和尾丝补 HDR 红光。按展开前的翼展分布，收翅时亮点不会滑到翼根。
    static Vector3 FireRimGain => new(11f, 2.5f, 1.1f);
    static float FireRootLight => .15f;
    static float RimLight(float span) => MathHelper.Lerp(FireRootLight, 1f, Math.Clamp(span, 0f, 1f));
    // 淡出时先收回 HDR 余量，否则饱和的红边会在翼膜消失后留下空轮廓。
    static float FullRimOpacity => .65f;
    static Vector4 HotRim(Vector4 rim, float opacity) => Vector4.Lerp(rim, rim * new Vector4(FireRimGain, 1f),
        MathHelper.SmoothStep(0f, 1f, Math.Clamp(opacity / FullRimOpacity, 0f, 1f)));
    // 化蝶与火龙卷共用燕尾的投影和翼膜，造型和粉白色板独立于火焰调参。
    static ButterflyShape PinkShape => ButterflyShape.Swallowtail;
    static Palette Pink => new(new(146, 34, 85, 130), new(224, 127, 183, 175), new(221, 83, 149, 136),
        new(1.5f, .32f, .67f), new(255, 222, 247, 203), new(219, 67, 141, 40), new(221, 143, 193, 77));
    static float RimAlpha => .28f;
    static float RimWidth => .64f;
    static float LeadingLight => .32f;
    static float HindLight => .40f;
    static float JointLight => .18f;
    static float RootFalloff => 3f;
    static float SeamFalloff => 1.8f;
    static Vector2 BodyHalo => new(1.9f, .42f);
    static Vector2 BodyCore => new(1.23f, .30f);
    static Vector2 TailLight => new(.62f, .33f);
    static float FoldBias => .48f;
    static float FoldAmplitude => .80f;
    static float TipLag => .35f;
    static float WingTwist => .17f;
    static float PerspectiveDistance => 480f;
    const int Steps = 9;
    static readonly Vector2[] Outline = Curve(new(.015f,.12f),
        new(.22f,.36f), new(.63f,.84f), new(.92f,.85f),
        new(1.14f,.87f), new(.97f,.35f), new(.80f,.15f),
        new(.73f,.07f), new(.66f,.035f), new(.60f,.01f),
        new(.77f,-.11f), new(.70f,-.32f), new(.49f,-.47f),
        new(.27f,-.64f), new(.14f,-.46f), new(.015f,-.12f));
    static readonly Vector2[] Division = Curve(new(.60f,.01f), new(.43f,-.045f), new(.18f,.065f), new(.022f,.045f));
    static readonly Vector2[] Axis = Curve(new(0,-.34f), new(0,-.12f), new(0,.10f), new(0,.27f));
    static readonly Vector2[] Antenna = Curve(new(0,.25f), new(.025f,.33f), new(.064f,.37f), new(.12f,.40f));

    // 燕尾蝶沿用原版的五段外缘。第四段的终点既是后翅上的点，也是尾突的起点。
    readonly record struct Arc(Vector2 First, Vector2 Second, Vector2 End);
    static Vector2 WingRoot => new(.008f, .105f);
    static Arc LeadingEdge => new(new(.31f,.238f), new(.918f,.743f), new(1.066f,.752f));
    static Arc WingTip => new(new(1.171f,.758f), new(1.039f,.437f), new(.879f,.251f));
    static Arc TrailingEdge => new(new(.76f,.112f), new(.61f,.014f), new(.466f,-.026f));
    static Arc HindWing => new(new(.471f,-.15f), new(.387f,-.27f), new(.306f,-.31f));
    static Arc HindReturn => new(new(.144f,-.392f), new(.095f,-.38f), new(.008f,-.106f));
    static Arc Seam => new(new(.32f,-.073f), new(.16f,-.052f), new(.008f,.021f));
    static Arc Tail => new(new(.342f,-.492f), new(.473f,-.578f), new(.492f,-.752f));
    static float TailWidth => .76f;
    static float MinTailRadius => .68f;
    static float TailBulb => 1.05f;
    static float TailTip => .25f;
    static float BodyLength => .54f;
    readonly WingPaths paths = new();

    // 轮廓、四瓣翼膜、蝶身的两层光和至多两个尾尖共用一个网格。每个扇面顶点至多引出一个三角形。
    const int GlowSteps = 20;
    static readonly Vector2[] Circle = UnitCircle();
    static int Points => 2 * (Outline.Length + Division.Length + Antenna.Length) + Axis.Length;
    static int VertexCapacity => 2 * Points + 2 * (Outline.Length + 2 * Division.Length + 2) + 4 * (GlowSteps + 1);
    readonly Vector2[] projected = new Vector2[Points];
    // Color 顶点会把超过 1 的 RGB 截掉。浮点色让 KL 在同一张网格里收到亮边的辐射量与原始覆盖率。
    readonly struct WingVertex(Vector2 position, Vector4 color, Vector2 uv) : IVertexType
    {
        public readonly Vector2 Position = position;
        public readonly Vector4 Color = color;
        public readonly Vector2 UV = uv;
        static readonly VertexDeclaration Declaration = new(
            new VertexElement(0, VertexElementFormat.Vector2, VertexElementUsage.Position, 0),
            new VertexElement(8, VertexElementFormat.Vector4, VertexElementUsage.Color, 0),
            new VertexElement(24, VertexElementFormat.Vector2, VertexElementUsage.TextureCoordinate, 0));
        public VertexDeclaration VertexDeclaration => Declaration;
    }
    readonly WingVertex[] vertices = new WingVertex[VertexCapacity];
    readonly short[] indices = new short[VertexCapacity * 3];
    readonly BasicEffect effect;

    public FireButterflyDrawing(GraphicsDevice device, Texture2D line) =>
        effect = new BasicEffect(device) { Texture = line, TextureEnabled = true, VertexColorEnabled = true };

    static Vector2[] UnitCircle()
    {
        var circle = new Vector2[GlowSteps];
        for (int i = 0; i < circle.Length; i++)
        {
            float angle = MathHelper.TwoPi * i / circle.Length;
            circle[i] = new Vector2(MathF.Cos(angle), MathF.Sin(angle));
        }
        return circle;
    }

    static Vector2[] Curve(Vector2 start, params Vector2[] controls)
    {
        var points = new Vector2[1 + Steps * controls.Length / 3];
        for (int k = 0; k < controls.Length; k += 3)
        {
            Sample(points, k / 3, start, new(controls[k], controls[k+1], controls[k+2]));
            start = controls[k+2];
        }
        return points;
    }

    static void Sample(Vector2[] path, int segment, Vector2 start, Arc arc)
    {
        int offset = segment * Steps;
        path[offset] = start;
        for (int i = 1; i <= Steps; i++)
        {
            float t = i / (float)Steps, s = 1 - t;
            path[offset+i] = s*s*s*start + 3*s*s*t*arc.First + 3*s*t*t*arc.Second + t*t*t*arc.End;
        }
    }

    // 浏览器导出也从这里取曲线；游戏复用每个绘制器的缓冲，不缓存可热重载的控制点。
    sealed class WingPaths
    {
        readonly Vector2[] longWing = new Vector2[Outline.Length];
        readonly Vector2[] seam = new Vector2[Division.Length];
        readonly Vector2[] tail = new Vector2[Antenna.Length];

        internal (Vector2[] Wing, Vector2[] Split, Vector2[] Detail) Get(ButterflyShape shape)
        {
            if (shape == ButterflyShape.Round) return (Outline, Division, Antenna);
            if (shape != ButterflyShape.Swallowtail) throw new ArgumentOutOfRangeException(nameof(shape));
            Sample(longWing, 0, WingRoot, LeadingEdge);
            Sample(longWing, 1, LeadingEdge.End, WingTip);
            Sample(longWing, 2, WingTip.End, TrailingEdge);
            Sample(longWing, 3, TrailingEdge.End, HindWing);
            Sample(longWing, 4, HindWing.End, HindReturn);
            Sample(seam, 0, TrailingEdge.End, Seam);
            Sample(tail, 0, HindWing.End, Tail);
            return (longWing, seam, tail);
        }
    }

    static Vector2 Project(Vector2 uv, int side, bool fold, Vector2 center, in Matrix orientation, float size, float flap)
    {
        float angle = fold ? FoldBias + FoldAmplitude * MathF.Sin(flap - TipLag * uv.X + WingTwist * uv.Y) : 0;
        Vector3 span = side * MathF.Cos(angle) * orientation.Right + MathF.Sin(angle) * orientation.Backward;
        Vector3 point = size * (uv.X * span + uv.Y * orientation.Up);
        return center + new Vector2(point.X, -point.Y) * (PerspectiveDistance / (PerspectiveDistance - point.Z));
    }

    public void Draw(Matrix transform, Vector2 center, Matrix orientation, float size, float flap, float opacity, bool bloom)
        => DrawShape(transform, center, orientation, size, flap, opacity, FireButterflyTuning.Shape, Fire, Vector3.One, bloom);

    internal void DrawPink(Matrix transform, Vector2 center, Matrix orientation, float size, float flap, float opacity,
        Vector3 emissionGain)
        => DrawShape(transform, center, orientation, size, flap, opacity, PinkShape, Pink, emissionGain, false);

    void DrawShape(Matrix transform, Vector2 center, Matrix orientation, float size, float flap, float opacity,
        ButterflyShape shape, Palette palette, Vector3 emissionGain, bool fireBloom)
    {
        if (opacity <= 0) return;
        bool swallowtail = shape == ButterflyShape.Swallowtail;
        var (wing, split, detail) = paths.Get(shape);
        int pointCount = 0, vertexCount = 0, indexCount = 0;
        int ProjectPath(Vector2[] path, int side, bool fold, float scale)
        {
            int start = pointCount;
            foreach (var uv in path) projected[pointCount++] = Project(uv, side, fold, center, orientation, scale, flap);
            return start;
        }

        // PortalLine 的中心是纯白。翼面和光芯固定采这里，仅描边沿纹理纵向采样。
        short Vertex(Vector2 point, Vector4 color, float v)
        {
            short index = (short)vertexCount;
            vertices[vertexCount++] = new(point, color, new(.5f, v));
            return index;
        }
        short Solid(Vector2 point, Color color) => Vertex(point, color.ToVector4(), .5f);
        void Triangle(short a, short b, short c)
        {
            indices[indexCount++] = a; indices[indexCount++] = b; indices[indexCount++] = c;
        }

        // 以分瓣线为公共边界，前后翅分开填色，避免凹口被整片三角扇填平。
        void Lobe(int side, int outer, int seamStart, bool upper)
        {
            var middle = upper ? Vector2.Lerp(split[0], wing[Steps], .39f) : (split[0] + wing[^1] + wing[4 * Steps]) / 3;
            short hub = Solid(Project(middle, side, true, center, orientation, size, flap), palette.Shade);
            short first = Solid(projected[seamStart], Color.Lerp(palette.Shade, palette.Tip, JointLight));
            short last = first;
            void Edge(int point, Color color)
            {
                short next = Solid(projected[point], color);
                Triangle(hub, last, next);
                last = next;
            }
            int step = upper ? -1 : 1;
            for (int i = 3 * Steps + step; i >= 0 && i < wing.Length; i += step)
            {
                var uv = wing[i];
                float light = upper ? Math.Clamp(uv.Y + (i <= Steps ? LeadingLight : 0), 0, 1) : HindLight;
                var tint = Color.Lerp(palette.Shade, palette.Tip, light);
                Edge(outer + i, Color.Lerp(tint, palette.Root, Math.Max(0, 1 - RootFalloff * uv.X)));
            }
            for (int i = split.Length - 1; i > 0; i--)
                Edge(seamStart + i, Color.Lerp(palette.Root, palette.Shade, split[i].X * SeamFalloff));
            Triangle(hub, last, first);
        }

        void Glow(Vector2 origin, Vector2 axis, Vector2 proportions, Color color)
        {
            axis *= proportions.X;
            var cross = new Vector2(-axis.Y, axis.X) * proportions.Y;
            short hub = Solid(origin, color);
            short first = Solid(origin + axis, Color.Transparent), last = first;
            for (int i = 1; i < Circle.Length; i++)
            {
                short next = Solid(origin + axis * Circle[i].X + cross * Circle[i].Y, Color.Transparent);
                Triangle(hub, last, next);
                last = next;
            }
            Triangle(hub, last, first);
        }

        int Side(int side)
        {
            int outer = ProjectPath(wing, side, true, size);
            int line = ProjectPath(split, side, true, size);
            ProjectPath(detail, side, swallowtail, size);
            Lobe(side, outer, line, false);
            Lobe(side, outer, line, true);
            return outer;
        }
        int farSide = orientation.Right.Z > 0 ? -1 : 1;
        int far = Side(farSide), near = Side(-farSide);
        int axisStart = ProjectPath(Axis, 1, false, swallowtail ? size * BodyLength : size);
        var body = Project(Axis[^1], 1, false, center, orientation, size * BodyLength, flap) - center;
        Glow(center, body, BodyHalo, palette.Halo);
        Glow(center, body, BodyCore, palette.Core);
        if (swallowtail)
        {
            void Drop(int start)
            {
                int tip = start + wing.Length + split.Length + detail.Length - 1;
                var end = projected[tip];
                var stem = projected[tip - 3];
                Glow((end + stem) / 2, end - stem, TailLight, palette.Drop);
            }
            Drop(far); Drop(near);
        }

        var rim = palette.Edge.ToVector4();
        var hotRim = fireBloom ? HotRim(rim, opacity) : rim;
        void Stroke(int start, Vector2[] path, float width, bool isTail, bool lit)
        {
            int length = path.Length;
            for (int i = 0; i < length; i++)
            {
                Vector2 tangent = projected[start + Math.Min(i+1,length-1)] - projected[start + Math.Max(0,i-1)];
                float taper = isTail ? TailProfile(i) : .55f + .45f * Math.Min(1f, Math.Min(i, length-1-i) / 3f);
                Vector2 edge = new Vector2(-tangent.Y, tangent.X) * (width * taper / Math.Max(.0001f, tangent.Length()));
                var tint = lit ? Vector4.Lerp(rim, hotRim, RimLight(path[i].X)) : rim;
                short n = Vertex(projected[start+i] - edge, tint, 0);
                Vertex(projected[start+i] + edge, tint, 1);
                if (i == 0) continue;
                Triangle((short)(n-2), (short)(n-1), n);
                Triangle(n, (short)(n-1), (short)(n+1));
            }
        }
        float radius = PenRadius * MathF.Sqrt(size / 16f) * RimWidth;
        // 小粒子的尾丝保留一个像素左右的覆盖，尾尖才不会变成孤立亮点。
        float detailRadius = swallowtail ? Math.Max(MinTailRadius, radius * TailWidth) : radius * .60f;
        void OutlineSide(int start)
        {
            Stroke(start, wing, radius, false, fireBloom);
            Stroke(start + wing.Length, split, radius * .75f, false, false);
            Stroke(start + wing.Length + split.Length, detail, detailRadius, swallowtail, fireBloom);
        }
        OutlineSide(far); OutlineSide(near);
        Stroke(axisStart, Axis, radius, false, false);
        effect.Projection = transform;
        effect.Alpha = opacity;
        effect.DiffuseColor = emissionGain;
        var device = effect.GraphicsDevice;
        device.BlendState = BlendState.AlphaBlend;
        device.SamplerStates[0] = SamplerState.LinearClamp;
        device.DepthStencilState = DepthStencilState.None;
        device.RasterizerState = RasterizerState.CullNone;
        effect.CurrentTechnique.Passes[0].Apply();
        device.DrawUserIndexedPrimitives(PrimitiveType.TriangleList, vertices, 0, vertexCount, indices, 0, indexCount/3);
    }

    static float TailProfile(int i) => i == Steps ? TailTip :
        1 + TailBulb * MathF.Max(0, 1 - MathF.Abs(i - (Steps - 1.5f)) * .5f);

    public void Dispose() => effect.Dispose();
}
