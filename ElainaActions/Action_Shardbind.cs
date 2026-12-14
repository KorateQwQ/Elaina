using System;
using KL.ActionsSystem;
using 伊蕾娜.ElainaModSkills.Skills.Ice;

namespace 伊蕾娜.ElainaActions;

public class Action_Shardbind : RaisedWandSlashAction
{
    // 只在起手时按正常首发排程安排下挥，网络延迟不延长施法。
    private static int DownstrokeTick => ShardbindSequence.LaunchTick;
    internal ShardbindProj FacingTarget { private get; set; }

    public Action_Shardbind() : base(DownstrokeTick, Action_SimpleSlash.RecoveryStartFrame - 1) { }

    public override void Update(ActionModPlayer actionPlayer, int actionFrame, float actionProgress)
    {
        base.Update(actionPlayer, actionFrame, actionProgress);
        int direction = 0;
        if (FacingTarget is { Projectile.active: true } target)
        {
            float targetX = target.LockedTarget?.Center.X ?? target.Projectile.Center.X;
            direction = Math.Sign(targetX - owner.MountedCenter.X);
        }
        ApplyPose(actionPlayer, actionFrame, direction);
    }
}
