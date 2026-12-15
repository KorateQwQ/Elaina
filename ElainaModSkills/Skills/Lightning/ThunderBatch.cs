using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using static System.MathF;
using static 伊蕾娜.ElainaModSkills.Skills.Lightning.ThunderPalette;

namespace 伊蕾娜.ElainaModSkills.Skills.Lightning;

internal static class ThunderPalette
{
    internal static Vector3 Blue => new(.052f, .32f, 1f);
    internal static Vector3 Violet => new(.32f, .14f, 1f);
    internal static Vector3 Cyan => new(.24f, .74f, 1f);
    internal static Vector3 White => new(.81f, .97f, 1f);
    internal static Vector3 Air => new(.60f, .83f, 1f);
    internal static float Out(float t, float exponent) => 1 - Pow(1 - Math.Clamp(t, 0, 1), exponent);
    internal static float Bell(float t, float center, float width)
    {
        float x = (t - center) / width;
        return Exp(-x * x);
    }
    internal static Vector2 Direction(float angle) => new(Cos(angle), Sin(angle));
}

// 与天雷预览的三个 float4 一一对应，位置和半径均为世界像素。所有可见施法共用一批辉光。
internal sealed class ThunderBatch
{
    internal readonly record struct Quad(Vector4 Rect, Vector4 Info, Vector4 Light);
    internal readonly List<Quad> Lines = new(4096), Glows = new(512), Sprites = new(1024);
    internal float Pixel { get; private set; }
    internal static Vector2 StrokePadding => new(5f, 1.25f);
    internal float Flash;
    private Vector2 min, max;
    internal bool Empty => Lines.Count + Glows.Count + Sprites.Count == 0;
    internal void Begin(float pixel)
    {
        Pixel = pixel;
        min = new(float.PositiveInfinity);
        max = new(float.NegativeInfinity);
        Lines.Clear();
        Glows.Clear();
        Sprites.Clear();
        Flash = 0;
    }

    internal void Line(Vector2 a, Vector2 b, float wa, float wb, float s, float field,
        float hue, float white, float erosion, float power)
    {
        if (power <= .002f || a == b) return;
        // Stroke 顶点在两轴都外扩，旋转后的投影也要包含圆头和抗锯齿边缘。
        Vector2 pad = new(Sqrt(2) * (Max(wa, wb) * StrokePadding.X + Pixel * StrokePadding.Y));
        min = Vector2.Min(min, Vector2.Min(a, b) - pad);
        max = Vector2.Max(max, Vector2.Max(a, b) + pad);
        Lines.Add(new(new(a.X, a.Y, b.X, b.Y), new(wa, wb, s, field), new(hue, white, erosion, power)));
    }

    internal void Sprite(Vector2 p, float w, float h, float angle, int kind, Vector3 color, float power,
        float arg = 0, float variation = 0)
    {
        if (power <= .002f || w <= 0 || h <= 0) return;
        Vector2 half = angle == 0 ? new(w, h) : new Vector2(Sqrt(w * w + h * h));
        min = Vector2.Min(min, p - half);
        max = Vector2.Max(max, p + half);
        (kind == 0 ? Glows : Sprites).Add(new(new(p.X, p.Y, w, h), new(angle, kind, arg, variation), new(color, power)));
    }

    // KL 的范围是捕获目标像素，光晕扩散边距由 KL 按实际模糊层数追加。
    internal Rectangle ScreenBounds(Matrix view)
    {
        Vector2 center = Vector2.Transform((min + max) * .5f, view);
        Vector2 half = (max - min) * .5f;
        float x = half.X * Abs(view.M11) + half.Y * Abs(view.M21);
        float y = half.X * Abs(view.M12) + half.Y * Abs(view.M22);
        int left = (int)Floor(center.X - x), top = (int)Floor(center.Y - y);
        return new Rectangle(left, top, (int)Ceiling(center.X + x) - left, (int)Ceiling(center.Y + y) - top);
    }

    internal void Glow(Vector2 p, float w, float h, Vector3 color, float power) => Sprite(p, w, h, 0, 0, color, power);
    internal void Star(Vector2 p, float r, float angle, float power, float sharp) => Sprite(p, r, r, angle, 2, Cyan, power, sharp);

    internal void Droplet(Vector2 p, float r, float angle, float length, float light, bool glint)
    {
        if (light < .012f) return;
        float radius = Max(r, .76f * Pixel), pad = radius * 3.75f + Pixel, tail = Max(length, 3.8f * radius);
        float power = light * Min(1, r / radius);
        Sprite(p - Direction(angle) * (.5f * tail), .5f * tail + pad, pad, angle, 1, Cyan, 1.36f * power, radius, tail);
        Glow(p, radius * 5.6f, radius * 5.6f, Blue, power * .29f);
        if (glint) Star(p, radius * 6.4f, angle + .32f, power * .78f, .019f);
    }
}
