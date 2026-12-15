using KL.ActionsSystem;
using 伊蕾娜.ElainaModSkills.Skills.Lightning;

namespace 伊蕾娜.ElainaActions;

public sealed class Action_Lightning : ElainaAction
{
    protected override bool DrawWandTrail => false;
    protected override bool DrawActionStar => false;
    private ThunderPose pose;
    private int facing;
    internal Vector2 Tip => WandCenter;
    internal float Charge { get; private set; }

    // 注册表用无参构造还原远端动作，总帧数由 KL 在 OnStart 前同步。
    public Action_Lightning() : base(1) { }

    internal Action_Lightning(int ticks, int damage, int duration) : base(ticks)
    {
        AddNode(new ShootActionNode(new ThunderPose(ticks).Burst, ModContent.ProjectileType<HeavenlyThunder>(),
            _ => Tip, damage, 0, _ => Vector2.Zero, projectile => projectile.ai[0] = duration));
    }

    public override void OnStart(ActionModPlayer actions)
    {
        base.OnStart(actions);
        pose = new ThunderPose(TotalFrame);
        facing = StartRotation == 0f ? 1 : -1;
        owner.direction = facing;
    }

    public override void Update(ActionModPlayer actions, int frame, float progress)
    {
        owner.direction = facing;
        owner.SetCompositeArmFront(true, Player.CompositeArmStretchAmount.Full, pose.ArmRotation(frame, facing));
        Charge = frame < pose.Burst ? pose.Charge(frame) : 0f;
        // 发射节点先于 ElainaAction.Update 末尾的常规同步执行。
        if (frame == pose.Burst) SyncItemRotationToArmRotation();
        base.Update(actions, frame, progress);
    }
}
