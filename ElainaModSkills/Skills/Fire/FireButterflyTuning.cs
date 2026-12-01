namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

/// <summary>实机调参直接修改箭头右侧的数值。应用热重载后，下一个火龙卷读取新值。</summary>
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

    // 蝶翼：基础翼长区间（翼根至翼尖，像素）与振翅角速度（弧度/帧）。
    internal static float SizeMin => 6.2f;
    internal static float SizeMax => 8.4f;
    internal static float FlapSpeed => 0.26f;

    internal static ButterflySettings Capture() => new ButterflySettings(Count, Interval, AmbientInterval,
        SpeedMin, SpeedMax, SizeMin, SizeMax, Radius, HeightSpread, TurnSpeed, FlapSpeed, Lifetime)
        { WidthSpread = WidthSpread }.Validated();
}
