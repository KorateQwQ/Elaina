using System;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

internal sealed record ButterflySettings(int Count, int Interval, int AmbientInterval, float SpeedMin, float SpeedMax,
    float SizeMin, float SizeMax, float Radius, float HeightSpread, float TurnSpeed, float FlapSpeed, int Lifetime)
{
    internal static int ReleaseStart => 13;
    internal const int MaxCount = 256;
    public float WidthSpread { get; init; }
    internal bool IsValid => Count is >= 0 and <= MaxCount && Interval is >= 1 and <= 46 && AmbientInterval is >= 0 and <= 240
        && SpeedMin >= 0 && SpeedMax >= SpeedMin && SpeedMax <= 8 && SizeMin >= 2 && SizeMax >= SizeMin && SizeMax <= 64
        && Radius is >= .05f and <= 1.6f && HeightSpread is >= 0 and <= 1440 && WidthSpread is >= 0 and <= 1440 && TurnSpeed is >= 0 and <= .18f
        && FlapSpeed is >= 0 and <= .8f && Lifetime is >= 20 and <= 240;
    internal ButterflySettings Validated() => IsValid ? this : throw new FormatException($"Invalid fire butterfly settings: {this}");
}
