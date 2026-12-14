using Terraria.ModLoader;
using KL.Drawing.PlayerPoses;

namespace 伊蕾娜.System;

public sealed class ElainaOutfitPlayer : ModPlayer
{
    internal LayeredPlayerPose VisiblePose;
    private LayeredPlayerPose lastPose;
    private bool lastHat;

    public override void ResetEffects() => VisiblePose = null;

    // ResetEffects 与 PlayerFrame 之间也可能结算致死伤害，保留上次完整更新的可见外观。
    public override void PostUpdate()
    {
        lastPose = VisiblePose;
        lastHat = Player.GetModPlayer<ElainaModplayer>().hat;
    }

    internal LayeredPlayerPose DeathOutfit => VisiblePose ?? lastPose;
    internal bool DeathHat => Player.GetModPlayer<ElainaModplayer>().hat || lastHat;

    public override void OnRespawn()
    {
        VisiblePose = lastPose = null;
        lastHat = false;
    }
}
