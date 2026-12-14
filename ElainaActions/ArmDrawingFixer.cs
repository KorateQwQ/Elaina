using KL.Drawing.PlayerPoses;
using 伊蕾娜.System;

namespace 伊蕾娜.ElainaActions;

/// <summary>技能取手部位置时，使用与当前外观绘制相同的支点。</summary>
public static class ArmDrawingFixer
{
    private static Vector2 Offset(Player player, bool front)
    {
        if (!player.GetModPlayer<ElainaModplayer>().Elaina) return Vector2.Zero;
        var pose = player.GetModPlayer<ElainaOutfitPlayer>().VisiblePose;
        return (pose?.Profile ?? PlayerPoseProfile.Default).TotalArmOffset(player, front);
    }

    public static Vector2 GetFrontArmTotalOffset(Player player) => Offset(player, true);
    public static Vector2 GetBackArmTotalOffset(Player player) => Offset(player, false);
    public static (Vector2 FrontArmOffset, Vector2 BackArmOffset) GetArmTotalOffsets(Player player) =>
        (Offset(player, true), Offset(player, false));
}
