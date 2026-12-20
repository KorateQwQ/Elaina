namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

/// <summary>热重载后外形随绘制更新，出场和飞行参数从下一次火龙卷起生效。</summary>
internal static class FireButterflyTuning
{
    // 出场：数量（0～256）、间隔（游戏帧）、出生椭圆的全宽和全高（像素）。
    internal static int Count => 18;
    internal static int Interval => 6;
    internal static int AmbientInterval => 240; // 0 关闭常态蝶。
    internal static float WidthSpread => 432f;
    internal static float HeightSpread => 694f;

    // 飞行：初始速度区间（相对龙卷的像素/帧）、散场轨道半径倍率、绕行角速度（弧度/帧）、基础寿命（帧）。
    internal static float SpeedMin => 1.85f;
    internal static float SpeedMax => 2.95f;
    internal static float Radius => 0.8f;
    internal static float TurnSpeed => 0.092f;
    internal static int Lifetime => 64;

    // 火龙卷开场、常态与散场共用燕尾。切回 Round 只影响火龙卷，不改变死亡蝶。
    internal static ButterflyShape Shape => ButterflyShape.Swallowtail;

    // 火蝶基础翼长（翼根至翼尖，像素）。化蝶围绕角色消融，独立于火龙卷的尺寸调节。
    internal static float SizeMin => 8f;
    internal static float SizeMax => 11f;
    internal static (float SizeMin, float SizeMax) PinkSize => (6.2f, 8.4f);
    // 振翅角速度（弧度/帧）。
    internal static float FlapSpeed => 0.26f;

    internal static ButterflySettings Capture() => new ButterflySettings(Count, Interval, AmbientInterval,
        SpeedMin, SpeedMax, SizeMin, SizeMax, Radius, HeightSpread, TurnSpeed, FlapSpeed, Lifetime)
        { WidthSpread = WidthSpread }.Validated();
}
