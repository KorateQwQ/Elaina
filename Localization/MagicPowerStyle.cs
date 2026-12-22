using Microsoft.Xna.Framework;

namespace 伊蕾娜.Localization;

// 跟随魔力条的浅紫高光；与 SkillInfo.Snippets.MagicPoint 的标记色保持一致。
internal static class MagicPowerStyle
{
    internal static Color Ink => new(186, 156, 255);
    internal static string Hex => $"{Ink.R:X2}{Ink.G:X2}{Ink.B:X2}";
}
