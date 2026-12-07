using KL.ActionsSystem;

namespace 伊蕾娜.ElainaActions;

// 只占用发射帧，用原动作系统同步打断引导、物品时间与施法方向。
public sealed class Action_NextPageCast : AnimAction
{
    public Action_NextPageCast() : base(1) { }
    public override void OnStart(ActionModPlayer actions)
    {
        base.OnStart(actions);
        actions.Player.direction = global::System.MathF.Cos(StartRotation) < 0f ? -1 : 1;
    }
}
