using KL.ActionsSystem;
using Microsoft.Xna.Framework;

namespace 伊蕾娜.ElainaActions;

public class Action_SimpleSlash : ElainaAction
{
    internal static int SwingStartFrame => 25;
    internal static int RecoveryStartFrame => 35;
    private static float RaiseTrailEndProgress => 0.65f;
    internal int FirstDownstrokeTrailFrame => (int)(RaiseTrailEndProgress * (TotalFrame - 1)) + 1;
    private readonly SlashTrailActionNode slashTrail;

    internal Vector2 RaisedStarCenter(Player player) => slashTrail.GetSegmentEndPosition(player, 0);
    internal void SetStarTint(Color? tint) => slashTrail.StarTint = tint;

    public override bool UseItemTime => true;

    protected override bool DrawWandTrail => false;

    protected override bool DrawActionStar => false;

    public Action_SimpleSlash() : base(45)
    {
        slashTrail = new SlashTrailActionNode(0, TotalFrame, CreateSlashTrailSegments());
        AddNode(slashTrail)
            .AddNode(new ArmActionNode(
                0,
                15,
                ActionArmType.Front,
                Player.CompositeArmStretchAmount.Full,
                Player.CompositeArmStretchAmount.ThreeQuarters,
                0f,
                -1.8f))
            .AddNode(new ArmActionNode(
                15,
                SwingStartFrame,
                ActionArmType.Front,
                Player.CompositeArmStretchAmount.ThreeQuarters,
                Player.CompositeArmStretchAmount.Quarter,
                -1.8f,
                -2.0f))
            .AddNode(new ArmActionNode(
                SwingStartFrame,
                RecoveryStartFrame,
                ActionArmType.Front,
                Player.CompositeArmStretchAmount.Quarter,
                Player.CompositeArmStretchAmount.Full,
                -2.0f,
                1.0f))
            .AddNode(new ArmActionNode(
                RecoveryStartFrame,
                TotalFrame,
                ActionArmType.Front,
                Player.CompositeArmStretchAmount.Full,
                Player.CompositeArmStretchAmount.Full,
                1.0f,
                0.0f));
    }

    private static SlashTrailActionNode.SlashTrailSegment[] CreateSlashTrailSegments()
    {
        return new[]
        {
            new SlashTrailActionNode.SlashTrailSegment
            {
                StartProgress = 0f,
                EndProgress = RaiseTrailEndProgress,
                StartPosition = new Vector2(-14f, 35f),
                EndPosition = new Vector2(44f, -12f),
                ControlPointA = new Vector2(-8f, 48f),
                ControlPointB = new Vector2(34f, 32f),
                TrailLength = 0.82f,
                MaxProgress = 5f,
                EndRecoverDuration = 0.2f,
                ProgressMap =
                {
                    new SlashTrailActionNode.ProgressKey(0f, 0f),
                    new SlashTrailActionNode.ProgressKey(0.3f / RaiseTrailEndProgress, 0.75f),
                    new SlashTrailActionNode.ProgressKey(1f, 1.25f)
                }
            },
            new SlashTrailActionNode.SlashTrailSegment
            {
                StartProgress = RaiseTrailEndProgress,
                EndProgress = 1f,
                StartPosition = new Vector2(44f, -12f),
                EndPosition = new Vector2(-42f, 18f),
                ControlPointA = new Vector2(28f, 32f),
                ControlPointB = new Vector2(-34f, 52f),
                TrailLength = 0.8f,
                MaxProgress = 0.35f * 5.5f,
                EndRecoverDuration = 1f
            }
        };
    }
}
