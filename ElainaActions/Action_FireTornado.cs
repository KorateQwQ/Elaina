using KL.ActionsSystem;
using 伊蕾娜.ElainaModSkills.Skills.Fire;

namespace 伊蕾娜.ElainaActions;

public sealed class Action_FireTornado : RaisedWandSlashAction
{
    protected override Color? TrailTint => ElainaTrailVisualStyle.FireWandColor;

    public Action_FireTornado() : base(FireTornadoOpening.GatherTicks, Action_SimpleSlash.SwingStartFrame) { }
    internal bool UsesQuickCastInput { get; init; }

    private int GatherTicks => TotalFrame - SpawnFrame + 1 - SlashLength + Action_SimpleSlash.SwingStartFrame;

    public override void Update(ActionModPlayer actions, int frame, float progress)
    {
        base.Update(actions, frame, progress);
        int tick = frame - SpawnFrame + 1;
        ApplyPose(actions, tick, GatherTicks - 1, tick <= GatherTicks ? owner.direction : 0);
    }
}
