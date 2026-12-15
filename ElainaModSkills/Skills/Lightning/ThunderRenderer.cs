using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using KL.Drawing;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.GameContent;

namespace 伊蕾娜.ElainaModSkills.Skills.Lightning;

internal sealed class ThunderRenderer : IDisposable
{
    [StructLayout(LayoutKind.Sequential)]
    private struct Vertex : IVertexType
    {
        public Vector2 Corner;
        public ThunderBatch.Quad Quad;
        private static readonly VertexDeclaration Format = new(
            new VertexElement(0, VertexElementFormat.Vector2, VertexElementUsage.Position, 0),
            new VertexElement(8, VertexElementFormat.Vector4, VertexElementUsage.TextureCoordinate, 0),
            new VertexElement(24, VertexElementFormat.Vector4, VertexElementUsage.TextureCoordinate, 1),
            new VertexElement(40, VertexElementFormat.Vector4, VertexElementUsage.TextureCoordinate, 2));
        public readonly VertexDeclaration VertexDeclaration => Format;
    }

    private const int BatchCapacity = 4096;
    private readonly Vertex[] vertices = new Vertex[4 * BatchCapacity];
    private readonly short[] indices = new short[6 * BatchCapacity];
    private readonly GraphicsDevice device;
    private readonly Effect shader;
    private readonly Texture2D noise, arcs;
    private readonly BlendState maximum = new()
    {
        ColorBlendFunction = BlendFunction.Max, ColorSourceBlend = Blend.One, ColorDestinationBlend = Blend.One,
        AlphaSourceBlend = Blend.Zero, AlphaDestinationBlend = Blend.One
    };
    private readonly BlendState screen = new()
    {
        ColorSourceBlend = Blend.One, ColorDestinationBlend = Blend.InverseSourceColor,
        AlphaSourceBlend = Blend.Zero, AlphaDestinationBlend = Blend.One
    };
    private static Vector3 ChannelLight => new(.80f, .94f, 1.16f);
    private static Vector3 GlowLight => new(.58f, .85f, 1f);
    private static Vector3 SpriteLight => new(.67f, .77f, 1f);
    private static float FlashStrength => .36f;
    private static float FlashLimit => .44f;

    internal ThunderRenderer(GraphicsDevice device, Effect shader, Texture2D noise, Texture2D arcs)
    {
        this.device = device;
        this.shader = shader;
        this.noise = noise;
        this.arcs = arcs;
        for (int i = 0; i < vertices.Length; i++) vertices[i].Corner = new((i & 1) * 2 - 1, (i & 2) - 1);
        ReadOnlySpan<int> quad = [0, 1, 2, 2, 1, 3];
        for (int i = 0; i < BatchCapacity; i++)
        for (int j = 0; j < 6; j++) indices[i * 6 + j] = (short)(i * 4 + quad[j]);
    }

    public void Dispose()
    {
        maximum.Dispose();
        screen.Dispose();
    }

    internal void Request(ThunderBatch batch, Matrix worldToScreen)
    {
        // 环境闪光只做一次滤色，独立于 Bloom 开关，也不扩大捕获区域。
        Color flash = new(ThunderPalette.Air * (FlashStrength * Math.Min(FlashLimit, batch.Flash)));
        if (flash.B != 0)
            LayerDrawRequestSystem.RequestAfterDust("Elaina:Thunder:Flash", () => DrawFlash(flash));

        if (batch.Empty) return;
        Rectangle bounds = batch.ScreenBounds(worldToScreen);
        if (!bounds.Intersects(new Rectangle(0, 0, Main.screenWidth, Main.screenHeight))) return;
        // 先在透明底上取雷段的最大值，后续同层特效仍可按各自的混合方式叠加。
        LayerDrawRequestSystem.RequestBoundedBloom("Elaina:Thunder", LayerDrawRequestSystem.DrawTargetLayer.Dust,
            LayerDrawRequestSystem.DrawTiming.After, bounds, () => Draw(batch, worldToScreen), order: int.MinValue);
    }

    private void DrawFlash(Color color)
    {
        var sprites = Main.spriteBatch;
        sprites.End();
        sprites.Begin(SpriteSortMode.Immediate, screen, SamplerState.PointClamp, DepthStencilState.None, RasterizerState.CullNone);
        sprites.Draw(TextureAssets.MagicPixel.Value, device.Viewport.Bounds, new Rectangle(0, 0, 1, 1), color);
        sprites.End();
    }

    private void Draw(ThunderBatch batch, Matrix worldToScreen)
    {
        // KL 在每个回调前保证 SpriteBatch 有效，结束后由队列恢复下一次绘制。
        Main.spriteBatch.End();
        var viewport = device.Viewport;
        Matrix transform = worldToScreen * Matrix.CreateOrthographicOffCenter(0, viewport.Width, viewport.Height, 0, 0, 1);
        var blend = device.BlendState;
        var depth = device.DepthStencilState;
        var raster = device.RasterizerState;
        var tex0 = device.Textures[0];
        var tex1 = device.Textures[1];
        var sampler0 = device.SamplerStates[0];
        var sampler1 = device.SamplerStates[1];
        try
        {
            device.DepthStencilState = DepthStencilState.None;
            device.RasterizerState = RasterizerState.CullNone;
            device.Textures[0] = noise;
            device.SamplerStates[0] = SamplerState.LinearWrap;
            device.Textures[1] = arcs;
            device.SamplerStates[1] = SamplerState.LinearClamp;
            shader.Parameters["worldToClip"].SetValue(transform);
            shader.Parameters["px"].SetValue(batch.Pixel);
            shader.Parameters["strokePadding"].SetValue(ThunderBatch.StrokePadding);
            bool bloom = DrawSystem.GetShouldBloom();
            Submit(batch.Lines, "Lines", bloom ? maximum : screen, ChannelLight);
            Submit(batch.Glows, "Glows", bloom ? BlendState.AlphaBlend : screen, GlowLight);
            Submit(batch.Sprites, "Sprites", bloom ? BlendState.AlphaBlend : screen, SpriteLight);
        }
        finally
        {
            device.BlendState = blend;
            device.DepthStencilState = depth;
            device.RasterizerState = raster;
            device.Textures[0] = tex0;
            device.Textures[1] = tex1;
            device.SamplerStates[0] = sampler0;
            device.SamplerStates[1] = sampler1;
        }
    }

    private void Submit(List<ThunderBatch.Quad> data, string pass, BlendState blend, Vector3 light)
    {
        if (data.Count == 0) return;
        device.BlendState = blend;
        shader.Parameters["lightGain"].SetValue(light);
        shader.CurrentTechnique = shader.Techniques[pass];
        shader.CurrentTechnique.Passes[0].Apply();
        for (int start = 0; start < data.Count; start += BatchCapacity)
        {
            int count = Math.Min(BatchCapacity, data.Count - start);
            for (int i = 0; i < count; i++)
            {
                var item = data[start + i];
                for (int j = 0; j < 4; j++) vertices[i * 4 + j].Quad = item;
            }
            device.DrawUserIndexedPrimitives(PrimitiveType.TriangleList, vertices, 0, count * 4, indices, 0, count * 2);
        }
    }
}
