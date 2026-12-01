using System;
using KL.ActionsSystem;
using Terraria.DataStructures;
using 伊蕾娜.ElainaModSkills.Skills.Ice;

namespace 伊蕾娜.ElainaActions;

public class Action_Shardbind : ElainaAction
{
    internal static int SpawnFrame => 1;
    // 生成弹幕的当帧会执行第一次 AI，弹幕时间从 1 开始。
    private static int BurstFrame => SpawnFrame + ShardbindSequence.BurstTick - 1;
    private readonly Action_SimpleSlash slash;
    private readonly int raisedFrame = Action_SimpleSlash.SwingStartFrame - 1;
    private readonly int impactFrame = Action_SimpleSlash.RecoveryStartFrame - 1;
    private int poseFrame;
    private int? trailFrame;
    private readonly int firstDownstrokeTrailFrame;
    private int facing;
    private ShardbindProj controller;

    public Action_Shardbind() : this(new Action_SimpleSlash()) { }

    private Action_Shardbind(Action_SimpleSlash slash)
        : base(BurstFrame + 1 + slash.TotalFrame - Action_SimpleSlash.RecoveryStartFrame)
    {
        this.slash = slash;
        firstDownstrokeTrailFrame = slash.FirstDownstrokeTrailFrame;
    }

    protected override bool DrawWandTrail => poseFrame >= raisedFrame && poseFrame < firstDownstrokeTrailFrame;
    protected override Vector2 StarCenter => slash.RaisedStarCenter(owner);
    protected override bool DrawActionStar => false;

    protected override ElainaTrailSnapshot CreateWandTrailVisual(Vector2[] points, float actionProgress)
    {
        // 用姿势帧交接两种拖尾：等待定点多久都保持可见，下挥弧光接手前淡出。
        float release = (poseFrame - raisedFrame) / (float)(firstDownstrokeTrailFrame - raisedFrame);
        return base.CreateWandTrailVisual(points, MathHelper.Lerp(ElainaTrailVisualStyle.DefaultTrailFadeOutStart, 1f, release));
    }

    public override void OnStart(ActionModPlayer actionPlayer)
    {
        base.OnStart(actionPlayer);
        float angle = MathF.Abs(StartRotation);
        facing = angle == MathHelper.PiOver2 ? owner.direction : angle > MathHelper.PiOver2 ? -1 : 1;
        owner.direction = facing;
        slash.OnStart(actionPlayer);
    }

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
        if (controller is { Projectile.active: true })
        {
            float targetX = controller.LockedTarget?.Center.X ?? controller.Projectile.Center.X;
            float offsetX = targetX - owner.MountedCenter.X;
            if (offsetX != 0f && Math.Sign(offsetX) != facing)
            {
                facing = Math.Sign(offsetX);
                ResetWandTrail();
            }
        }
        owner.direction = facing;
        // 原动作 0–24 帧正常举杖，停在第 24 帧，再接回原动作第 25–44 帧。
        int resumeTick = ShardbindSequence.BurstTick - (impactFrame - raisedFrame);
        if (tick <= resumeTick)
            poseFrame = Math.Clamp(tick, 0, raisedFrame);
        else
            poseFrame = Math.Min(raisedFrame + tick - resumeTick, slash.TotalFrame - 1);

        // 手臂停在举杖末姿时，前段弧光继续按原曲线收尽；后段只在下挥走到对应帧时开始。
        if (poseFrame >= firstDownstrokeTrailFrame) trailFrame = poseFrame;
        else if (tick < firstDownstrokeTrailFrame) trailFrame = tick;
        else trailFrame = null;
        slash.Update(actionPlayer, poseFrame, slash.GetProgress(poseFrame));
    }

    public override void Draw(ActionModPlayer actionPlayer, ref PlayerDrawSet drawInfo, int actionFrame,
        float actionProgress, ActionDrawLayerType drawLayerType) =>
        slash.Draw(actionPlayer, ref drawInfo, poseFrame, slash.GetProgress(poseFrame), drawLayerType);

    protected override void SubmitExtraVisuals(ActionModPlayer actionPlayer, int actionFrame, float actionProgress)
    {
        if (trailFrame is int frame) slash.SubmitActionVisuals(actionPlayer, frame);
    }

    public override void OnInterrupt(ActionModPlayer actionPlayer)
    {
        if (trailFrame.HasValue) slash.OnInterrupt(actionPlayer);
        base.OnInterrupt(actionPlayer);
    }
}
