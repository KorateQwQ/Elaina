using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

internal sealed partial class FireButterflyDrawing : IDisposable
{
    internal const string LinePath = "ElainaModSkills/Skills/Recall/Assets/PortalLine";
    static float PenRadius => 1.18f;
    static Vector3 Ink => new(3.8f, 1.53f, .44f);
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
    static int Points => 2 * (Outline.Length + Division.Length + Antenna.Length) + Axis.Length;
    readonly Vector2[] projected = new Vector2[Outline.Length];
    readonly VertexPositionTexture[] vertices = new VertexPositionTexture[Points * 2];
    readonly short[] indices = new short[Points * 6];
    readonly BasicEffect effect;

    public FireButterflyDrawing(GraphicsDevice device, Texture2D line) =>
        effect = new BasicEffect(device) { Texture = line, TextureEnabled = true };

    static Vector2[] Curve(Vector2 start, params Vector2[] controls)
    {
        var points = new Vector2[1 + Steps * controls.Length / 3];
        points[0] = start;
        int used = 1;
        for (int k = 0; k < controls.Length; k += 3)
        {
            for (int i = 1; i <= Steps; i++)
            {
                float t = i / (float)Steps, s = 1 - t;
                points[used++] = s*s*s*start + 3*s*s*t*controls[k] + 3*s*t*t*controls[k+1] + t*t*t*controls[k+2];
            }
            start = controls[k+2];
        }
        return points;
    }

    public void Draw(Matrix transform, Vector2 center, Matrix orientation, float size, float flap, float opacity)
        => Draw(transform, center, orientation, size, flap, opacity, Vector3.One);

    internal void Draw(Matrix transform, Vector2 center, Matrix orientation, float size, float flap, float opacity, Vector3 emissionGain)
        => DrawTinted(transform, center, orientation, size, flap, opacity, Ink * emissionGain, 1f);

    internal void DrawTinted(Matrix transform, Vector2 center, Matrix orientation, float size, float flap, float opacity,
        Vector3 ink, float widthScale)
    {
        if (opacity <= 0) return;
        int vertexCount = 0, indexCount = 0;
        void Stroke(Vector2[] path, int side, float width, bool fold)
        {
            for (int i = 0; i < path.Length; i++)
            {
                Vector2 uv = path[i];
                float angle = fold ? FoldBias + FoldAmplitude * MathF.Sin(flap - TipLag * uv.X + WingTwist * uv.Y) : 0;
                Vector3 span = side * MathF.Cos(angle) * orientation.Right + MathF.Sin(angle) * orientation.Backward;
                Vector3 point = size * (uv.X * span + uv.Y * orientation.Up);
                projected[i] = center + new Vector2(point.X, -point.Y) * (PerspectiveDistance / (PerspectiveDistance - point.Z));
            }
            for (int i = 0; i < path.Length; i++)
            {
                Vector2 tangent = projected[Math.Min(i+1,path.Length-1)] - projected[Math.Max(0,i-1)];
                float taper = .55f + .45f * Math.Min(1f, Math.Min(i, path.Length-1-i) / 3f);
                Vector2 edge = new Vector2(-tangent.Y, tangent.X) * (width * taper / Math.Max(.0001f, tangent.Length()));
                short n = (short)vertexCount;
                vertices[vertexCount++] = new(new Vector3(projected[i] - edge, 0), new(.5f,0));
                vertices[vertexCount++] = new(new Vector3(projected[i] + edge, 0), new(.5f,1));
                if (i == 0) continue;
                indices[indexCount++] = (short)(n-2); indices[indexCount++] = (short)(n-1); indices[indexCount++] = n;
                indices[indexCount++] = n; indices[indexCount++] = (short)(n-1); indices[indexCount++] = (short)(n+1);
            }
        }
        float radius = PenRadius * MathF.Sqrt(size / 16f) * widthScale;
        for (int side = -1; side <= 1; side += 2)
        {
            Stroke(Outline, side, radius, true);
            Stroke(Division, side, radius * .75f, true);
            Stroke(Antenna, side, radius * .60f, false);
        }
        Stroke(Axis, 1, radius, false);
        effect.Projection = transform;
        effect.Alpha = opacity;
        effect.DiffuseColor = ink;
        var device = effect.GraphicsDevice;
        device.BlendState = BlendState.AlphaBlend;
        device.SamplerStates[0] = SamplerState.LinearClamp;
        device.DepthStencilState = DepthStencilState.None;
        device.RasterizerState = RasterizerState.CullNone;
        effect.CurrentTechnique.Passes[0].Apply();
        device.DrawUserIndexedPrimitives(PrimitiveType.TriangleList, vertices, 0, vertexCount, indices, 0, indexCount/3);
    }

    public void Dispose() => effect.Dispose();
}
