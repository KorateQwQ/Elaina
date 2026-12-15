using System;
using System.Runtime.InteropServices;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using KL.Drawing;

namespace 伊蕾娜.ElainaModSkills.Skills.Wind;

/// <summary>以刃尖为局部原点，+X 是飞行方向。尾面和开口环分别提交给同一轮 KL Bloom。</summary>
internal static class WindSlashDrawing
{
    // WindSlashPreview「疾风 / 原版粉」。时长包含冲出和回缩；每次绘制读取，支持热重载。
    private static float Curve => .90f;
    private static float Thickness => 1f;
    private static float Power => 1f;
    private static float Reach => 1f;
    private static float Glow => .94f;
    private static float Density => 1f;
    private static float GustRate => 15f;
    private static float GustDurationMs => 450f;
    private static float HalfHeight => 80f;
    private static float TipOffset => 51f;
    private static float AppearTicks => 10f;
    private static float InitialScale => .78f;
    private static float FlowTicks => 144f;
    private static float GustLifeVariation => .25f;
    private static float GustAttackTicks => 1.5f;
    private static float GustAttackSpread => .9f;

    // 与 HTML 的时间轴及 Shader 寄存器布局对应。每四帧一格，格内随机起风。
    private const int Cycle = 720, Slot = 4, Rows = 48, Extension = 8;
    private const int Lanes = 4, Groups = 3;
    private readonly record struct Gust(float Y, float Start, float Strength, float Width, float Gain,
        float Attack, float Life, float Priority);

    private static Gust[] CreateGusts()
    {
        uint seed = 12455;
        double Next() => (seed = unchecked(seed * 1664525u + 1013904223u)) / 4294967296.0;
        Gust[] result = new Gust[Cycle / Slot];
        double previous = 0;
        for (int i = 0; i < result.Length; i++)
        {
            double y = 1.6 * (Next() - .5);
            if (i > 0 && Math.Abs(y - previous) < .22) y += y > 0 ? -.8 : .8;
            previous = y;
            float strength = (float)Next();
            result[i] = new Gust((float)y, (float)(Slot * Next()), strength, (float)Next(),
                (float)Next(), (float)Next(), (float)Next(), (float)Next());
        }
        // 按时间槽存放，优先级决定降频时保留哪些阵风，不需要逐帧扫描整条时间轴。
        int[] order = new int[result.Length];
        for (int i = 0; i < order.Length; i++) order[i] = i;
        Array.Sort(order, (a, b) => result[a].Priority.CompareTo(result[b].Priority));
        for (int i = 0; i < order.Length; i++) result[order[i]] = result[order[i]] with { Priority = i };
        return result;
    }

    private static readonly Gust[] Gusts = CreateGusts();
    private static readonly Vector4[] GustData = new Vector4[Groups * 4];

    private static float Smooth(float t) => t * t * (3f - 2f * t);

    private static void SampleGusts(float frame)
    {
        Span<float> data = MemoryMarshal.Cast<Vector4, float>(GustData.AsSpan());
        data.Clear();
        float baseLife = GustDurationMs * 60f / 1000f;
        int count = (int)MathF.Round(GustRate * Cycle / 60f);
        int slots = (int)MathF.Ceiling(baseLife * (1f + GustLifeVariation) / Slot) + 1;
        if (slots > Lanes * Groups || count > Gusts.Length)
            throw new InvalidOperationException("WindSlash gust parameters exceed the shader or timeline capacity.");

        int current = (int)(frame / Slot);
        for (int i = 0; i < slots; i++)
        {
            int slot = current - i;
            ref readonly Gust g = ref Gusts[(slot + Gusts.Length) % Gusts.Length];
            if (g.Priority >= count) continue;
            float age = frame - slot * Slot - g.Start;
            float life = baseLife * (1f + GustLifeVariation * (g.Strength + g.Life - 1f));
            if (age <= 0f || age >= life) continue;

            float attack = Math.Min(GustAttackTicks + GustAttackSpread * g.Attack, life * .32f);
            float rise = Math.Min(1f, age / attack), fall = Math.Max(0f, (age - attack) / (life - attack));
            float extent = rise * (2f - rise) * (1f - Smooth(fall));
            // 每组四道风纹共用四个 float4。只有尖端伸缩，根部高度固定，方向不随噪声摆动。
            int lane = i / Lanes * (Lanes * 4) + i % Lanes;
            data[lane] = g.Y;
            data[lane + Lanes] = 1f / Math.Max(.001f, (1.24f + 1.15f * g.Strength) * extent);
            data[lane + 2 * Lanes] = (.08f + .048f * g.Strength + .046f * g.Width) * (.55f + .45f * extent);
            data[lane + 3 * Lanes] = (.69f + .2f * g.Strength + .31f * g.Gain) * Smooth(rise) * (1f - fall * fall);
        }
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct Vertex(Vector2 position, Vector4 coord) : IVertexType
    {
        public Vector2 Position = position;
        public Vector4 Coord = coord;
        private static readonly VertexDeclaration Declaration = new(
            new VertexElement(0, VertexElementFormat.Vector2, VertexElementUsage.Position, 0),
            new VertexElement(8, VertexElementFormat.Vector4, VertexElementUsage.TextureCoordinate, 0));
        public readonly VertexDeclaration VertexDeclaration => Declaration;
    }

    private sealed class Grid(int segments, float[] columns)
    {
        public readonly float[] Columns = columns;
        public readonly Vertex[] Vertices = new Vertex[(segments + 1) * columns.Length];
        public readonly short[] Indices = BuildIndices(segments, columns.Length);

        private static short[] BuildIndices(int segments, int stride)
        {
            short[] indices = new short[segments * (stride - 1) * 6];
            int n = 0;
            for (int r = 0; r < segments; r++)
            for (int j = 0; j < stride - 1; j++)
            {
                int v = r * stride + j;
                indices[n++] = (short)v;
                indices[n++] = (short)(v + 1);
                indices[n++] = (short)(v + stride);
                indices[n++] = (short)(v + stride);
                indices[n++] = (short)(v + 1);
                indices[n++] = (short)(v + stride + 1);
            }
            return indices;
        }
    }

    // 负半径一列只给外沿辉光留空间；半径 0 的 49 个前缘点和尾面首列完全重合。
    private static readonly Grid Ring = new(Rows + 2 * Extension, [-.4f, 0f, .14f, .36f, .62f]);
    private static readonly Grid Tail = new(Rows, [0f, .09f, .34f, .68f, 1f]);
    private static void BuildGrid(Grid grid, bool tail, float curve, float reach)
    {
        int extra = tail ? 0 : Extension, index = 0;
        for (int r = -extra; r <= Rows + extra; r++)
        {
            float theta = MathF.PI * (r / (float)Rows - .5f);
            var (sin, cos) = MathF.SinCos(theta);
            float front = curve * (cos - 1f);
            float back = -curve - reach * (1.72f - .26f * sin * sin);
            foreach (float u in grid.Columns)
            {
                float lag = tail ? (front - back) * u : curve * cos * u;
                float x = front - lag, y = tail ? sin : sin * (1f - u);
                grid.Vertices[index++] = new Vertex(new Vector2(x, y),
                    new Vector4(tail ? lag : u, tail ? sin : theta, u, -x));
            }
        }
    }

    internal static void Draw(GraphicsDevice device, Effect effect, Texture2D field, Matrix view,
        Vector2 center, float rotation, float age, int identity, bool tail)
    {
        float alpha = Smooth(Math.Clamp(age / AppearTicks, 0f, 1f));
        float scale = MathHelper.Lerp(InitialScale, 1f, alpha);
        // 同一发的两层使用同一时间。连续发射错开相位，不读全局视觉时间或消耗游戏随机数。
        float frame = (age + (identity % Cycle + Cycle) * 137) % Cycle;
        Grid grid = tail ? Tail : Ring;
        BuildGrid(grid, tail, Curve, Reach);
        var vp = device.Viewport;
        Matrix world = Matrix.CreateScale(HalfHeight * scale, HalfHeight * scale, 1f)
            * Matrix.CreateTranslation(TipOffset * scale, 0f, 0f) * Matrix.CreateRotationZ(rotation)
            * Matrix.CreateTranslation(center.X, center.Y, 0f);
        var p = effect.Parameters;
        p["Transform"].SetValue(world * view * Matrix.CreateOrthographicOffCenter(0, vp.Width, vp.Height, 0, 0, 1));
        p["Phase"].SetValue(frame % FlowTicks / FlowTicks);
        p["Appear"].SetValue(alpha);
        p["Glow"].SetValue(Glow);
        if (tail)
        {
            SampleGusts(frame);
            p["Gusts"].SetValue(GustData);
            p["Power"].SetValue(Power);
            p["Reach"].SetValue(Reach);
            p["Density"].SetValue(Density);
        }
        else p["Thickness"].SetValue(Thickness);

        device.BlendState = DrawSystem.GetBlendStateForBloom(BlendState.AlphaBlend);
        device.DepthStencilState = DepthStencilState.None;
        device.RasterizerState = RasterizerState.CullNone;
        device.Textures[0] = field;
        device.SamplerStates[0] = SamplerState.LinearWrap;
        effect.CurrentTechnique.Passes[tail ? 0 : 1].Apply();
        device.DrawUserIndexedPrimitives(PrimitiveType.TriangleList, grid.Vertices, 0, grid.Vertices.Length,
            grid.Indices, 0, grid.Indices.Length / 3);
    }
}
