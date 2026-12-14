using System;
using KL.ActionsSystem;
using Terraria.DataStructures;

namespace 伊蕾娜.ElainaActions;

public abstract class RaisedWandSlashAction : ElainaAction
{
    internal static int SpawnFrame => 1;
    private readonly Action_SimpleSlash slash;
    protected int SlashLength => slash.TotalFrame;
    private readonly int raisedFrame = Action_SimpleSlash.SwingStartFrame - 1;
    private int poseFrame;
    private int? trailFrame;
    private readonly int firstDownstrokeTrailFrame;
    private int facing;
    protected RaisedWandSlashAction(int releaseTick, int releasePose)
        : this(new Action_SimpleSlash(), releaseTick, releasePose) { }

    private RaisedWandSlashAction(Action_SimpleSlash slash, int releaseTick, int releasePose)
        : base(SpawnFrame - 1 + releaseTick + slash.TotalFrame - releasePose)
    {
        this.slash = slash;
        firstDownstrokeTrailFrame = slash.FirstDownstrokeTrailFrame;
    }

    protected override bool DrawWandTrail => poseFrame >= raisedFrame && poseFrame < firstDownstrokeTrailFrame;
    protected override Vector2 StarCenter => slash.RaisedStarCenter(owner);
    protected override bool DrawActionStar => false;
    protected virtual Color? TrailTint => null;

    protected override ElainaTrailSnapshot CreateWandTrailVisual(Vector2[] points, float actionProgress)
    {
        // 举杖期间保持移动拖尾可见，下挥弧光接手前淡出。
        float release = (poseFrame - raisedFrame) / (float)(firstDownstrokeTrailFrame - raisedFrame);
        float fade = MathHelper.Lerp(ElainaTrailVisualStyle.DefaultTrailFadeOutStart, 1f, release);
        return new ElainaTrailSnapshot(points, Vector2.Zero, 0f, fade,
            TrailTint ?? ElainaTrailVisualStyle.DefaultWandTrailColor, ElainaTrailVisualStyle.DefaultTrailMaxWidth,
            ElainaTrailVisualStyle.DefaultTrailEndWidth, behindPlayer: WandTrailBehindPlayer);
    }

    public override void OnStart(ActionModPlayer actionPlayer)
    {
        base.OnStart(actionPlayer);
        float angle = MathF.Abs(StartRotation);
        facing = angle == MathHelper.PiOver2 ? owner.direction : angle > MathHelper.PiOver2 ? -1 : 1;
        owner.direction = facing;
        slash.OnStart(actionPlayer);
    }

    protected void ApplyPose(ActionModPlayer actionPlayer, int actionFrame, int direction)
    {
        if (direction != 0 && direction != facing)
        {
            facing = direction;
            ResetWandTrail();
        }
        owner.direction = facing;
        // 起手从发射节点正推，下挥和收势从本次动作的结束帧倒推，中间保持举杖。
        int tick = actionFrame - SpawnFrame + 1;
        int slashFrame = actionFrame - (TotalFrame - SlashLength);
        poseFrame = slashFrame > raisedFrame ? slashFrame : Math.Clamp(tick, 0, raisedFrame);

        // 手臂停在举杖末姿时，前段弧光继续按原曲线收尽；后段只在下挥走到对应帧时开始。
        if (poseFrame >= firstDownstrokeTrailFrame) trailFrame = poseFrame;
        else if (tick < firstDownstrokeTrailFrame) trailFrame = tick;
        else trailFrame = null;
        slash.Update(actionPlayer, poseFrame, slash.GetProgress(poseFrame));
    }

    public override void Draw(ActionModPlayer actionPlayer, ref PlayerDrawSet drawInfo, int actionFrame,
        float actionProgress, ActionDrawLayerType drawLayerType)
    {
        slash.SetStarTint(TrailTint);
        slash.Draw(actionPlayer, ref drawInfo, poseFrame, slash.GetProgress(poseFrame), drawLayerType);
    }

    protected override void SubmitExtraVisuals(ActionModPlayer actionPlayer, int actionFrame, float actionProgress)
    {
        if (trailFrame is int frame) slash.SubmitActionVisuals(actionPlayer, frame, TrailTint);
    }

    public override void OnInterrupt(ActionModPlayer actionPlayer)
    {
        if (trailFrame.HasValue) slash.OnInterrupt(actionPlayer);
        base.OnInterrupt(actionPlayer);
    }
}
