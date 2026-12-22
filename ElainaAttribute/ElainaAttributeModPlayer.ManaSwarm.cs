using System;
using KL.RoguelikeSystem.RunePlaques;
using 伊蕾娜.Localization;

namespace 伊蕾娜.ElainaAttribute;

public partial class ElainaAttributeModPlayer : IManaSwarmResource
{
    private static int SwarmCostPercent => 10;
    private static float SwarmCostCap => ManaSwarmRules.ManaCap * SwarmCostPercent / 100f;

    bool IManaSwarmResource.SwarmResourceActive => UniqueMagicEnabled;
    float IManaSwarmResource.SwarmCurrent => MagicPoint;
    float IManaSwarmResource.SwarmCost => Math.Min(SwarmCostCap, MaxMagicPoint * SwarmCostPercent / 100f);
    string IManaSwarmResource.SwarmCostText => UIText.LocalizeUI("ManaSwarmCost", SwarmCostPercent, SwarmCostCap);
    bool IManaSwarmResource.TryPaySwarmCost(float cost) => ConsumeMagicPoint(cost, allowLifeConversion: false);
}
