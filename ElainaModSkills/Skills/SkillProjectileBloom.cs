using KL.Drawing;

namespace 伊蕾娜.ElainaModSkills.Skills;

// 共享同一个捕获点，尾迹先于全部弹体。不改变有地形遮挡需求的背景绘制。
internal static class SkillProjectileBloom
{
    internal const LayerDrawRequestSystem.DrawTargetLayer Layer = LayerDrawRequestSystem.DrawTargetLayer.OverPlayers;
    internal const LayerDrawRequestSystem.DrawTiming Timing = LayerDrawRequestSystem.DrawTiming.Before;
    internal const int Tail = LayerDrawRequestSystem.TrailOrder;
    internal const int Body = LayerDrawRequestSystem.ProjectileOrder;
}
