using System;
using KL.ActionsSystem;
using 伊蕾娜.ElainaModSkills.Skills.Ice;

namespace 伊蕾娜.ElainaActions;

public class Action_Shardbind : RaisedWandSlashAction
{
    private static int ImpactPose => Action_SimpleSlash.RecoveryStartFrame - 1;
    private static int BurstFrame => SpawnFrame + ShardbindSequence.BurstTick - 1;
    private ShardbindProj controller;

    public Action_Shardbind() : base(ShardbindSequence.BurstTick, ImpactPose) { }

    public override void Update(ActionModPlayer actionPlayer, int actionFrame, float actionProgress)
    {
        // 发射节点仍按真实动作帧运行一次；只有挥杖动作的播放帧会停留或追帧。
        base.Update(actionPlayer, actionFrame, actionProgress);
        ApplyPose(actionPlayer, controller is { Projectile.active: true } ? controller.ElapsedTicks : actionFrame - SpawnFrame + 1);
    }

    // 等待服务器定点时弹幕会暂停。在本地终爆前保持动作占用，随后留出收势时间。
    public override bool IsAutomaticHoldPoint(ActionModPlayer actionPlayer, int actionFrame) => actionFrame == BurstFrame;

    public override bool ShouldContinueHolding(ActionModPlayer actionPlayer, int actionFrame) =>
        controller is { Projectile.active: true } && controller.ElapsedTicks < ShardbindSequence.BurstTick;

    public override void OnHoldUpdate(ActionModPlayer actionPlayer, int actionFrame, int holdTime)
    {
        ApplyPose(actionPlayer, controller?.ElapsedTicks ?? ShardbindSequence.BurstTick);
    }

    // 玩家先更新，弹幕后更新。同一 tick 再采样一次，确保终爆画面用到下挥终点。
    internal void ApplyControllerPose(ActionModPlayer actionPlayer, ShardbindProj source, int tick)
    {
        controller = source;
        ApplyPose(actionPlayer, tick);
    }

    private void ApplyPose(ActionModPlayer actionPlayer, int tick)
    {
        int direction = 0;
        if (controller is { Projectile.active: true })
        {
            float targetX = controller.LockedTarget?.Center.X ?? controller.Projectile.Center.X;
            direction = Math.Sign(targetX - owner.MountedCenter.X);
        }
        int raised = Action_SimpleSlash.SwingStartFrame - 1;
        ApplyPose(actionPlayer, tick, ShardbindSequence.BurstTick - (ImpactPose - raised), direction);
    }
}
