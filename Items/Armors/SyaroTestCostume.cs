using KL.Drawing.PlayerPoses;
using 伊蕾娜.System;

namespace 伊蕾娜.Items.Armors;

public sealed class SyaroTestCostume : ElainaOutfitAccessory
{
    internal override LayeredPlayerPose Outfit => ElainaAppearanceSystem.Syaro;

    public override void SetDefaults()
    {
        base.SetDefaults();
        Item.width = 23;
        Item.height = 22;
    }
}
