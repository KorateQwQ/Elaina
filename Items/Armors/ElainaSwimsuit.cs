using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using 伊蕾娜.System;
using KL.Drawing.PlayerPoses;

namespace 伊蕾娜.Items.Armors;

public abstract class ElainaOutfitAccessory : ModItem
{
    internal abstract LayeredPlayerPose Outfit { get; }

    public override void SetDefaults()
    {
        Item.accessory = true;
        Item.vanity = true;
        Item.hasVanityEffects = true;
        Item.rare = ItemRarityID.Blue;
    }

    public override bool CanEquipAccessory(Player player, int slot, bool modded) =>
        player.GetModPlayer<ElainaModplayer>().Elaina;

    public override void UpdateVisibleAccessory(Player player, bool hideVisual)
    {
        if (!hideVisual)
            player.GetModPlayer<ElainaOutfitPlayer>().VisiblePose = Outfit;
    }

    public override void AddRecipes() => CreateRecipe().AddIngredient(ItemID.Silk, 10).AddTile(TileID.Loom).Register();
}

public sealed class ElainaSwimsuit : ElainaOutfitAccessory
{
    internal override LayeredPlayerPose Outfit => ElainaAppearanceSystem.Swimsuit;

    public override void SetDefaults()
    {
        base.SetDefaults();
        Item.width = 26;
        Item.height = 24;
    }
}
