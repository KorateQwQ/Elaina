using System;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;

namespace 伊蕾娜.ElainaModSkills.Skills.Lightning;

internal static class ThunderTerrain
{
    private static float LiquidTop(int row, byte amount) => (row + 1) * 16f - amount * (16f / 255f);

    // 砖和液体共用起碰高度。高处目标提前恢复碰撞，低处目标不能让雷穿过施法者脚下的地板。
    internal static float StrikeTop(float casterY) => Math.Max(0, casterY - ThunderRules.AboveCaster);
    internal static float CollisionFrom(float casterY, float aimY) => aimY > 0 ? Math.Min(casterY, aimY) : casterY;

    // 只挡新遇到的液面。起碰点已经在水下时，不能把每一个满水格的上缘当成新的海面。
    private static int FirstLiquidRow(int column, float from, int last)
    {
        if (from <= 0) return 0;
        // 恰在格线时看上一格，区分真正的液面和水体内部的格线。
        int row = (int)(MathF.BitDecrement(from) / 16);
        if (row > last) return row;
        Tile start = Main.tile[column, row];
        if (start.LiquidAmount == 0 || LiquidTop(row, start.LiquidAmount) >= from) return row;
        while (++row <= last)
        {
            Tile next = Main.tile[column, row];
            if (next.LiquidAmount != byte.MaxValue || next.LiquidType != start.LiquidType) break;
        }
        return row;
    }

    internal static float Surface(float x, float top, float bottom) => Surface(x, top, bottom, 0);

    internal static float Surface(float x, float top, float bottom, float collisionFrom)
    {
        int column = (int)MathF.Floor(x / 16f);
        if (column < 0 || column >= Main.maxTilesX) return bottom;
        int last = Math.Min((int)(bottom / 16), Main.maxTilesY - 1);
        int liquidRow = FirstLiquidRow(column, collisionFrom, last);
        for (int row = Math.Max(0, (int)(Math.Max(top, collisionFrom) / 16)); row <= last; row++)
        {
            Tile tile = Main.tile[column, row];
            float y = row >= liquidRow && tile.LiquidAmount > 0 ? LiquidTop(row, tile.LiquidAmount) : float.PositiveInfinity;
            if (tile.HasUnactuatedTile && Main.tileSolid[tile.TileType] && !Main.tileSolidTop[tile.TileType])
            {
                float u = x - column * 16;
                float offset = tile.IsHalfBlock ? 8f : tile.Slope switch
                {
                    SlopeType.SlopeDownLeft => u,
                    SlopeType.SlopeDownRight => 16f - u,
                    _ => 0f
                };
                y = Math.Min(y, row * 16 + offset);
            }
            if (y <= bottom) return Math.Max(top, y);
        }
        return bottom;
    }

    // 短折线段和所经格子的实际液体矩形求交，保留最近的交点。也处理横向切入和不足一像素的液层。
    internal static bool ClipLiquid(Vector2 a, ref Vector2 b, float collisionFrom)
    {
        if (Math.Max(a.Y, b.Y) < collisionFrom) return false;
        Vector2 delta = b - a;
        int left = Math.Max(0, (int)MathF.Floor(Math.Min(a.X, b.X) / 16));
        int right = Math.Min(Main.maxTilesX - 1, (int)MathF.Floor(Math.Max(a.X, b.X) / 16));
        int top = Math.Max(0, (int)MathF.Floor(Math.Max(collisionFrom, Math.Min(a.Y, b.Y)) / 16));
        int bottom = Math.Min(Main.maxTilesY - 1, (int)MathF.Floor(Math.Max(a.Y, b.Y) / 16));
        float first = 1;
        for (int x = left; x <= right; x++)
        for (int y = top; y <= bottom; y++)
        {
            byte amount = Main.tile[x, y].LiquidAmount;
            if (amount == 0 || y < FirstLiquidRow(x, collisionFrom, y)) continue;
            float enter = 0, exit = first;
            if (ClipAxis(a.X, delta.X, x * 16f, (x + 1) * 16f, ref enter, ref exit) &&
                ClipAxis(a.Y, delta.Y, LiquidTop(y, amount), (y + 1) * 16f, ref enter, ref exit))
                first = enter;
        }
        if (first >= 1) return false;
        b = a + delta * first;
        return true;
    }

    private static bool ClipAxis(float start, float delta, float min, float max, ref float enter, ref float exit)
    {
        if (delta == 0) return start >= min && start < max;
        float t0 = (min - start) / delta, t1 = (max - start) / delta;
        enter = Math.Max(enter, Math.Min(t0, t1));
        exit = Math.Min(exit, Math.Max(t0, t1));
        return enter < exit;
    }

    internal static bool Overlaps(Vector2 a, Vector2 b, Rectangle target, float radius)
    {
        float enter = 0, exit = 1;
        return ClipAxis(a.X, b.X - a.X, target.Left - radius, target.Right + radius, ref enter, ref exit)
            && ClipAxis(a.Y, b.Y - a.Y, target.Top - radius, target.Bottom + radius, ref enter, ref exit);
    }
}
