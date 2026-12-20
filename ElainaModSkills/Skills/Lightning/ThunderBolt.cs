using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using static System.MathF;
using static 伊蕾娜.ElainaModSkills.Skills.Lightning.ThunderRules;

namespace 伊蕾娜.ElainaModSkills.Skills.Lightning;

// 与预览 randomStream 一致。渲染不读 Main.rand，专服只生成主干。
internal struct ThunderRandom(uint seed)
{
    internal float Next(float low = 0, float high = 1)
    {
        seed = unchecked(seed * 1664525u + 1013904223u);
        return low + (high - low) * ((seed >> 8) * (1f / 16777216f));
    }
}

internal sealed partial class ThunderBolt
{
    private struct Node
    {
        public Vector2 P, Wobble;
        public float Distance, T, Width;
    }
    private readonly record struct Path(int First, int Last, float Phase, float Field,
        float Start, float Travel, float Life);

    private static readonly Stack<ThunderBolt> Pool = new();
    private Node[] nodes = new Node[2048];
    private readonly List<Path> forks = new(56), currents = new(16);
    private readonly Path[] threads = new Path[2];
    private Path main;
    private const int SegmentsPerGroup = 8;
    private (Vector2 Min, Vector2 Max)[] groups = [];
    private float channelLeft, channelRight;
    private int used;
    private float hue, echo;
    private ThunderRandom rng, afterMain;
    internal Vector2 End => nodes[main.Last].P;
    internal Vector2 Source => nodes[0].P;
    internal float Size { get; private set; }

    private float collisionFrom;

    internal static ThunderBolt Rent(uint seed, Vector2 end, float top, bool visuals, float aimY = 0, float? collisionFrom = null)
    {
        var bolt = Pool.Count > 0 ? Pool.Pop() : new ThunderBolt();
        bolt.collisionFrom = collisionFrom ?? top;
        bolt.Build(seed, end, top, visuals, aimY);
        return bolt;
    }

    internal void Return() => Pool.Push(this);

    private void Add(Vector2 p)
    {
        if (used == nodes.Length) Array.Resize(ref nodes, used * 2);
        nodes[used++] = new Node { P = p };
    }

    private void Divide(Vector2 a, Vector2 b, int depth, float spread)
    {
        if (depth == 0) { Add(b); return; }
        var d = b - a;
        var mid = a + d * rng.Next(.32f, .68f) + new Vector2(-d.Y, d.X) * rng.Next(-spread, spread);
        Divide(a, mid, depth - 1, spread * .94f);
        Divide(mid, b, depth - 1, spread * .94f);
    }

    // 每段细丝和分叉也检查独立的液体交点，避免画过岸边、悬空液池或薄液层。
    private bool Trim(int first)
    {
        bool changed = false;
        for (int i = first + 1; i < used; i++)
        {
            ref var b = ref nodes[i].P;
            if (b.Y > contactY)
            {
                b.Y = contactY;
                changed = true;
            }
            if (!ThunderTerrain.ClipLiquid(nodes[i - 1].P, ref b, collisionFrom)) continue;
            used = i + 1;
            return true;
        }
        return changed;
    }

    private float contactY;
    private float Measure(int first)
    {
        float length = 0;
        for (int i = first + 1; i < used; i++)
            nodes[i].Distance = length += Vector2.Distance(nodes[i - 1].P, nodes[i].P);
        return length;
    }

    // 沿弧长分摊位移，保留原来的细小折角，两端不动。先弯曲再截水、生成分支和碰撞盒。
    private void BendVia(Vector2 aim)
    {
        float length = Measure(0);
        int pivot = 1;
        for (int i = 2; i < used - 1; i++)
            if (Abs(nodes[i].P.Y - aim.Y) < Abs(nodes[pivot].P.Y - aim.Y)) pivot = i;
        Vector2 offset = aim - nodes[pivot].P;
        float split = nodes[pivot].Distance;
        for (int i = 1; i < used - 1; i++)
        {
            float distance = nodes[i].Distance;
            float influence = distance == split ? 1f : distance < split
                ? Smooth(0, split, distance) : 1 - Smooth(split, length, distance);
            nodes[i].P += offset * influence;
        }
    }

    private Path Trace(int first, float width, float tail, float start = 0, float travel = 1, float life = 0)
    {
        float length = Measure(first), phase = rng.Next(0, Tau);
        for (int i = first; i < used; i++)
        {
            ref var p = ref nodes[i];
            float s = p.Distance;
            p.T = length > 0 ? s / length : 0;
            p.Width = width * (.91f + .18f * Sin(s * .051f + phase) + .13f * Sin(s * .13f) + rng.Next(-.13f, .12f))
                * MathHelper.Lerp(1, tail, p.T);
            p.Wobble = Sin(PI * p.T) * new Vector2(Sin(s * .086f + phase), Cos(s * .15f + phase));
        }
        return new Path(first, used - 1, phase, rng.Next(1, 250), start, travel, life);
    }

    private void Build(uint seed, Vector2 end, float top, bool visuals, float aimY)
    {
        rng = new ThunderRandom(seed);
        Size = rng.Next(MinSize, MaxSize);
        var start = new Vector2(end.X + rng.Next(-Slant, Slant), top);
        used = 0;
        Add(start);
        Divide(start, end, 3, .17f);
        Span<Node> spine = stackalloc Node[9];
        nodes.AsSpan(0, spine.Length).CopyTo(spine);
        used = 1;
        for (int i = 1; i < spine.Length; i++)
        {
            Vector2 a = spine[i - 1].P, b = spine[i].P, d = b - a;
            float sign = rng.Next() < .5f ? 1 : -1;
            Vector2 tip = a + new Vector2(d.X * .51f - d.Y * sign * rng.Next(.04f, .23f), d.Y * .56f);
            Vector2 bend = tip + new Vector2(d.Y * sign * rng.Next(.09f, .35f), d.Y * rng.Next(-.13f, .17f));
            Divide(a, tip, 3, .145f);
            Divide(tip, bend, 2, .15f);
            Divide(bend, b, 3, .16f);
        }
        if (aimY > 0 && aimY > top && aimY < end.Y) BendVia(new(end.X, aimY));
        contactY = end.Y;
        Trim(0);
        afterMain = rng;
        FinishChannel(visuals);
    }

    internal void RefreshContact(bool visuals)
    {
        int saved = used;
        used = main.Last + 1;
        if (Trim(0)) FinishChannel(visuals);
        else used = saved;
    }

    private void FinishChannel(bool visuals)
    {
        rng = afterMain;
        main = Trace(0, 1.4f * Size + 1.26f * Size * Size, 1);
        contactY = End.Y;
        BuildBounds();
        if (!visuals) return;
        hue = rng.Next(.03f, .48f);
        float rootSize = Sqrt(Size);
        for (int j = 0; j < threads.Length; j++)
        {
            int first = used;
            float phase = rng.Next(0, Tau);
            for (int i = 0; i <= main.Last; i++)
            {
                var p = nodes[i];
                float offset = (Sin(p.Distance * .034f + phase) * 12 + Sin(p.Distance * .115f) * 3
                    + rng.Next(-3, 3) + (j == 0 ? -9 : 9)) * Size;
                Add(p.P + new Vector2(offset, rng.Next(-6, 6)) * Sin(PI * p.T));
            }
            Trim(first);
            threads[j] = Trace(first, rng.Next(.48f, .85f) * rootSize, .38f);
        }
        forks.Clear();
        float lean = (End.X - Source.X) / Max(1, End.Y - Source.Y);
        int count = (int)(rng.Next(6, 10) + Size * 3);
        for (int i = 0; i < count; i++)
        {
            var root = nodes[(int)((.075f + .84f * (i + rng.Next()) / count) * main.Last)];
            float side = rng.Next() < .5f ? -1 : 1;
            float run = rng.Next(64, 232) * rootSize * (i % 4 == 0 ? 1.43f : .83f);
            float h = Min(run * rng.Next(.32f, 1.36f), (End.Y - root.P.Y) * .88f);
            int first = used;
            Add(root.P);
            Divide(root.P, root.P + new Vector2(h * lean + run * side, h), 5, .265f);
            Trim(first);
            float width = rng.Next(.57f, 1.25f) * rootSize * (i % 4 == 0 ? 1.6f : 1);
            var fork = Trace(first, width, .026f, root.T, run / 920);
            forks.Add(fork);
            for (int j = 0; j < run / 124 && fork.Last > first + 7; j++)
            {
                int n = (int)rng.Next(7, Min(30, fork.Last - first));
                Vector2 from = nodes[first + n].P;
                float length = rng.Next(.21f, .54f) * run;
                var tip = new Vector2(from.X + length * rng.Next(-.32f, .9f) * side, Min(End.Y - 22, from.Y + length * rng.Next(.35f, 1.1f)));
                int sub = used;
                Add(from);
                Divide(from, tip, 4, .285f);
                Trim(sub);
                forks.Add(Trace(sub, width * .52f, 0, root.T + n / 33f * fork.Travel, length / 900));
            }
        }
        BuildImpact();
        echo = rng.Next(.08f, .145f);
    }

    private void BuildBounds()
    {
        int count = (main.Last + SegmentsPerGroup - 1) / SegmentsPerGroup;
        if (groups.Length < count) Array.Resize(ref groups, count);
        channelLeft = channelRight = Source.X;
        for (int group = 0; group < count; group++)
        {
            int first = group * SegmentsPerGroup, last = Math.Min(first + SegmentsPerGroup, main.Last);
            Vector2 lo = nodes[first].P, hi = lo;
            for (int i = first + 1; i <= last; i++)
            {
                lo = Vector2.Min(lo, nodes[i].P);
                hi = Vector2.Max(hi, nodes[i].P);
            }
            groups[group] = (lo, hi);
            channelLeft = Min(channelLeft, lo.X);
            channelRight = Max(channelRight, hi.X);
        }
    }

    internal bool Hits(Rectangle target)
    {
        Vector2 end = End;
        // 主干和接地圆都不能打到这道雷被截断的位置以下。
        if (target.Width <= 0 || target.Height <= 0 || target.Top >= end.Y || target.Bottom <= Source.Y || nodes[main.Last].Distance <= 0) return false;
        // Rectangle.Right 为开区间。贴着岸边的目标不能借右侧第一列干燥瓦片绕过液面。
        float right = BitDecrement(target.Right);
        Vector2 nearest = new(Math.Clamp(end.X, target.Left, right), Min(target.Bottom, end.Y));
        float reach = ContactRadius * Size;
        if (Vector2.DistanceSquared(nearest, end) <= reach * reach && Exposed(nearest.X, target.Top, end.Y)) return true;
        float radius = ChannelRadius * Size;
        // 粗筛使用与精判相同的外扩目标框，不能漏掉组边界、短尾段或更宽的接地范围。
        float x0 = target.Left - radius, x1 = target.Right + radius;
        if (x1 < channelLeft || x0 > channelRight) return false;
        float y0 = target.Top - radius, y1 = target.Bottom + radius;
        for (int first = 0; first < main.Last; first += SegmentsPerGroup)
        {
            var (lo, hi) = groups[first / SegmentsPerGroup];
            if (x1 < lo.X || x0 > hi.X || y1 < lo.Y || y0 > hi.Y) continue;
            int last = Math.Min(first + SegmentsPerGroup, main.Last);
            for (int i = first + 1; i <= last; i++)
            {
                var a = nodes[i - 1].P;
                var b = nodes[i].P;
                if (ThunderTerrain.Overlaps(a, b, target, radius) &&
                    Exposed(Math.Clamp(b.X, target.Left, right), target.Top, Min(end.Y, Max(a.Y, b.Y)))) return true;
            }
        }
        return false;
    }

    private bool Exposed(float x, int top, float y) => top < ThunderTerrain.Surface(x, Source.Y, Max(y, top + 1), collisionFrom);
}
