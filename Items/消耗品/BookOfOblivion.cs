using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace 伊蕾娜.Items.消耗品;

/// <summary>
/// 在技能手札消耗一本以忘却技能，返还首次研习与进修投入的研习点。
/// </summary>
public class BookOfOblivion : ModItem
{
    public override void SetStaticDefaults()
    {
        Item.ResearchUnlockCount = 3;
    }

    public override void SetDefaults()
    {
        Item.width = 32;
        Item.height = 32;
        Item.maxStack = Item.CommonMaxStack;
        Item.rare = ItemRarityID.Yellow;
        Item.value = Item.sellPrice(0, 5);
    }
}
