using System;
using System.Collections.Generic;
using System.Linq;
using Terraria.DataStructures;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using 伊蕾娜.ElainaModAlchemy.Revealing;

namespace 伊蕾娜.ElainaModSkills.Spellbooks;

public sealed class SpellPageNpcLoot : GlobalNPC
{
    public override void OnSpawn(NPC npc, IEntitySource source)
    {
        // The normal coloured slimes share BlueSlime's AI, drawing, networked ai[1] and loot rule.
        if (Main.netMode == NetmodeID.MultiplayerClient || source is not EntitySource_SpawnNPC || npc.type != NPCID.BlueSlime
            || npc.Center.Y >= Main.worldSurface * 16 || !Main.IsItAHappyWindyDay) return;
        if (Main.rand.NextBool(10))
        {
            npc.ai[1] = ModContent.ItemType<GaleTornPage>();
            npc.netUpdate = true;
        }
    }

    public override void ModifyNPCLoot(NPC npc, NPCLoot loot)
    {
        switch (npc.type)
        {
            case NPCID.DukeFishron:
                loot.Add(new LeadingConditionRule(new Conditions.NotExpert())).OnSuccess(FishronPage());
                break;
            case NPCID.RedDevil:
                loot.Add(new LeadingConditionRule(new Conditions.IsHardmode()))
                    .OnSuccess(ItemDropRule.NotScalingWithLuck(ModContent.ItemType<ScorchedPage2>(), 50));
                break;
            case NPCID.Mothron:
                loot.Add(ItemDropRule.NotScalingWithLuck(ModContent.ItemType<ScorchedPage3>(), 10));
                break;
            case NPCID.IceGolem:
                loot.Add(ItemDropRule.Common(ModContent.ItemType<RimeboundPage>()));
                break;
            case NPCID.IceQueen:
                // Roll independently among the same number of options only after vanilla reaches the staff pool.
                var pool = Descendants(loot.Get()).OfType<OneFromOptionsDropRule>()
                    .Single(rule => rule.dropIds.Contains(ItemID.BlizzardStaff));
                pool.OnSuccess(ItemDropRule.NotScalingWithLuck(ModContent.ItemType<RimeboundPage2>(), pool.dropIds.Length));
                break;
        }
    }

    private static IEnumerable<IItemDropRule> Descendants(IEnumerable<IItemDropRule> roots)
    {
        foreach (var rule in roots)
        {
            yield return rule;
            foreach (var child in Descendants(rule.ChainedRules.Select(chain => chain.RuleToChain))) yield return child;
        }
    }

    internal static IItemDropRule FishronPage() => ItemDropRule.NotScalingWithLuck(ModContent.ItemType<GaleTornPage2>(), 5);
}

public sealed class SpellPageItemLoot : GlobalItem
{
    public override void ModifyItemLoot(Item item, ItemLoot loot)
    {
        if (item.type == ItemID.FishronBossBag) loot.Add(SpellPageNpcLoot.FishronPage());
    }

    public override void OnSpawn(Item item, IEntitySource source)
    {
        if (Main.netMode != NetmodeID.MultiplayerClient && item.type == ItemID.WaterBolt && source is EntitySource_TileBreak tile
            && RevealingDustSystem.IsWaterBolt(Main.tile[tile.TileCoords.X, tile.TileCoords.Y]))
            Item.NewItem(source, item.getRect(), ModContent.ItemType<TidewornPage2>());
    }
}
