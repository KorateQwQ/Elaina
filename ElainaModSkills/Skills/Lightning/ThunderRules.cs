using System;
using Microsoft.Xna.Framework;

namespace 伊蕾娜.ElainaModSkills.Skills.Lightning;

internal static class ThunderRules
{
    // 从星芒炸开起计时。相邻两次独立抽间隔，均值 48 帧，即 2 秒约 2.5 道。
    internal const string ConfigId = "prototype.Lightning";
    // 数值表可显式覆盖，留空时使用可热重载的默认时长。cast 仅控制角色占手。
    internal static float DurationSeconds => SkillBalanceSystem.TryGetSkill(ConfigId, out var entry)
        && entry.DurationSeconds is double seconds ? (float)seconds : 15f;
    internal static int DurationTicks => Math.Max(1, (int)MathF.Round(DurationSeconds * 60));
    internal static int MeanInterval => 48;
    internal static int IntervalJitter => 33;
    internal static int FirstStrikeTicks => 48;
    internal static int DescentTicks => 4;
    internal static int StrikeLifetime => DescentTicks + 65;
    internal static float HorizontalReach => 790f;
    internal static float AboveCaster => 1152f;
    internal static float BelowCaster => 960f;
    internal static float MinSize => .62f;
    internal static float MaxSize => 1.65f;
    internal static float Slant => 380f;
    internal static float ContactRadius => 76f;
    internal static float ChannelRadius => 12f;
    internal static float SkyRadius => 1700f;
    internal static float SkyFadeStart => .09f;
    internal static float SkyFadeEnd => .44f;
    internal static float ClearSeconds => .95f;
    internal static Vector3 SkyTint => new(.30f, .37f, .57f);
    internal static Vector3 DaylightTint => new(.62f, .68f, .84f);
    internal static Color Shade(Color color, Vector3 tint, float power) =>
        new(new Vector4(color.ToVector3() * Vector3.Lerp(Vector3.One, tint, power), color.A / 255f));

    internal static int CastTicks(double seconds) => Math.Max(1, (int)Math.Round(seconds * 60));
    internal static int StrikeDamage(int budget) => SkillBalanceConfig.ToHitDamage(budget * SkillHitBalance.LightningStrikeDamageMultiplier);
    internal static int Interval(float roll) => Math.Max(1, MeanInterval + (int)(roll * (2 * IntervalJitter + 1)) - IntervalJitter);
    internal static float Darkness(float age, float remaining) =>
        Smooth(SkyFadeStart, SkyFadeEnd, age) * Smooth(0, ClearSeconds, remaining);

    internal static float Smooth(float start, float end, float t)
    {
        float u = Math.Clamp((t - start) / (end - start), 0f, 1f);
        return u * u * (3f - 2f * u);
    }
}

// 仅取动作时间轴。同步端收到总帧数后使用相同的比例，落雷延迟不改变角色收势。
internal readonly struct ThunderPose(int ticks)
{
    private static float RaiseEnd => .22f;
    private static float BurstAt => .75f;
    private static float RecoverAt => .85f;
    private static float RaisedAngle => -71f;
    private static float RestAngle => 34f;
    private static float FinishAngle => 49f;
    private int Raised { get; } = (int)(ticks * RaiseEnd);
    internal int Burst { get; } = (int)(ticks * BurstAt);
    private int Recovery { get; } = (int)(ticks * RecoverAt);
    private int Last { get; } = ticks - 1;

    internal float Charge(int frame) => Math.Clamp((frame - Raised) / (float)Math.Max(1, Burst - Raised), 0f, 1f);
    internal float ArmRotation(int frame, int side)
    {
        float angle = frame < Raised
            ? MathHelper.Lerp(RestAngle, RaisedAngle, ThunderRules.Smooth(0, Raised, frame))
            : MathHelper.Lerp(RaisedAngle, FinishAngle, ThunderRules.Smooth(Recovery, Math.Max(Recovery + 1, Last), frame));
        return (MathHelper.ToRadians(angle) - 1.8f) * side;
    }
}
