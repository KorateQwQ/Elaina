namespace 伊蕾娜.ElainaModSkills;

/// <summary>技能命中的基础积蓄（点）与额外伤害。Multiplier 表示总伤害倍率。</summary>
public static class SkillHitBalance
{
    // 天雷。每道雷独立取整次施法伤害的这一比例，粗细只改变覆盖范围。
    public static double LightningStrikeDamageMultiplier => .05;

    // 冰锥术
    public static float IceConeBuildup => 1.6f;
    public static float IceConeWetDamageMultiplier => 1.1f;

    // 冰凌锁（仅最终冰爆积累冻结）
    public static float ShardbindFinalBuildup => 35f;
    public static float ShardbindWetDamageMultiplier => 1.2f;

    // 水流术
    public static float WaterStreamBuildup => 5.5555556f;
    public static float WaterStreamBurningDamageMultiplier => 1.1f;
    public static float WaterStreamSplashDamageMultiplier => .5f;

    // 水球魔法
    public static float WaterBallBuildup => 60f;
    public static float WaterBallBurningDamageMultiplier => 1.2f;

    // 火焰射线
    public static float FireLaserBuildup => 5.5555556f;
    public static float FireLaserFrostDamageMultiplier => 1.1f;
    // 单体目标 DPS 相对角色基准的系数。群体沿用技能配置，调高群体系数时不反向削弱单体。
    public static double FireLaserSingleTargetDpsRatio => .75;

    public static float FireLaserSingleTargetMultiplier(SkillBalanceEntry entry, int characterLevel)
    {
        double ratio = SkillBalanceConfig.GetDpsRatio(entry, characterLevel);
        return ratio > 0 && ratio < FireLaserSingleTargetDpsRatio ? (float)(FireLaserSingleTargetDpsRatio / ratio) : 1f;
    }

    // 火焰龙卷，每次伤害脉冲
    public static float FireTornadoBuildup => 20f;
    public static float FireTornadoFrostDamageMultiplier => 1.2f;

    // 炎爆。单目标加成是相对基础伤害的比例，.43 表示额外 43%。
    public static float FireBurstBuildup => 50f;
    public static float FireBurstFrostDamageMultiplier => 1.2f;
    public static double FireBurstSingleTargetBonus => .43;

    // 风刃、风龙卷
    public static float WindSlashBuildup => 6f;
    public static float WindTornadoBuildup => 6f;

    // 魔法飞弹被动溅射
    public static float MagicMissileSplashDamageMultiplier => 2f;
}
