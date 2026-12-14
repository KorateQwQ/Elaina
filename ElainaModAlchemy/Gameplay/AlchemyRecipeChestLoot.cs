using System;
using System.Linq;
using KL.Utils.Chests;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using 伊蕾娜.ElainaModAlchemy.item.Recipes;

namespace 伊蕾娜.ElainaModAlchemy.Gameplay;

[Flags]
internal enum ExplorationRecipe : byte { None = 0, Featherlight = 1, Painkiller = 2 }

/// <summary>World generation records natural treasure; the first eligible opening rolls its contents.</summary>
public sealed class AlchemyRecipeChestLoot : ModSystem
{
    private sealed record Candidate(ExplorationRecipe Remaining)
    {
        public int FeatherRoll = -1, PainRoll = -1;

        // Reveal and opening share a saved roll; looking never advances character pity.
        public int Roll(ExplorationRecipe recipe)
        {
            ref int roll = ref (recipe == ExplorationRecipe.Painkiller ? ref PainRoll : ref FeatherRoll);
            if (roll < 0) roll = Main.rand.Next(100);
            return roll;
        }
    }
    private static readonly NaturalChestRegistry<Candidate> candidates = new();

    public override void Load()
    {
        ChestOpeningSystem.BeforeLocalRequest += SyncBeforeOpening;
        ChestOpeningSystem.Opening += PrepareOpening;
    }

    public override void Unload()
    {
        ChestOpeningSystem.BeforeLocalRequest -= SyncBeforeOpening;
        ChestOpeningSystem.Opening -= PrepareOpening;
        candidates.Clear();
    }

    private static void SyncBeforeOpening(Player player)
    {
        if (Main.netMode == NetmodeID.MultiplayerClient)
            player.GetModPlayer<AlchemyRecipeDiscoveryPlayer>().SyncBeforeOpening();
    }

    public override void ClearWorld() => candidates.Clear();

    public override void PostWorldGen()
    {
        candidates.Clear();
        foreach (Chest chest in Main.chest)
        {
            if (!IsTreasureChest(chest)) continue;
            ExplorationRecipe recipes = ExplorationRecipe.None;
            if (IsUndergroundGoldChest(chest)) recipes |= ExplorationRecipe.Featherlight;
            if (IsIvyChest(chest)) recipes |= ExplorationRecipe.Painkiller;
            if (recipes != ExplorationRecipe.None) candidates.Register(chest, new(recipes));
        }
    }

    public override void SaveWorldData(TagCompound tag)
    {
        tag["NaturalRecipeChestsV1"] = candidates.Save(c => new TagCompound
        {
            ["Recipes"] = (byte)c.Remaining, ["FeatherRoll"] = c.FeatherRoll, ["PainRoll"] = c.PainRoll
        });
    }

    public override void LoadWorldData(TagCompound tag)
    {
        candidates.Load(tag.GetList<TagCompound>("NaturalRecipeChestsV1").Where(e => (e.GetByte("Recipes") & 3) != 0),
            entry => new Candidate((ExplorationRecipe)(entry.GetByte("Recipes") & 3))
            {
                FeatherRoll = ReadRoll(entry, "FeatherRoll"), PainRoll = ReadRoll(entry, "PainRoll")
            });
    }

    private static int ReadRoll(TagCompound tag, string key)
        => tag.ContainsKey(key) && tag.GetInt(key) is >= 0 and < 100 ? tag.GetInt(key) : -1;

    internal static bool RevealsRecipe(Player player, Chest chest)
    {
        if (Main.netMode == NetmodeID.MultiplayerClient || player is not { active: true, dead: false }
            || chest == null || !WorldGen.InWorld(chest.x, chest.y, 0)) return false;
        Tile tile = Main.tile[chest.x, chest.y];
        if (!tile.HasTile || !TileID.Sets.BasicChest[tile.TileType]) return false;
        if (chest.item.Any(item => item is { IsAir: false, ModItem: AlchemyRecipeScroll })) return true;
        if (Chest.IsLocked(chest.x, chest.y)
            || !chest.item.Any(item => item == null || item.IsAir)) return false;
        if (!candidates.TryGet(chest, out var candidate)) return false;
        var discovery = player.GetModPlayer<AlchemyRecipeDiscoveryPlayer>();
        if (Main.netMode == NetmodeID.Server && !discovery.ServerReady) return false;
        return ((candidate.Remaining & ExplorationRecipe.Featherlight) != 0
                && candidate.Roll(ExplorationRecipe.Featherlight) < discovery.ChancePercent(ExplorationRecipe.Featherlight))
            || ((candidate.Remaining & ExplorationRecipe.Painkiller) != 0
                && candidate.Roll(ExplorationRecipe.Painkiller) < discovery.ChancePercent(ExplorationRecipe.Painkiller));
    }

    internal static int ScrollType(ExplorationRecipe recipe) => recipe switch
    {
        ExplorationRecipe.Featherlight => ModContent.ItemType<FeatherlightPotionRecipe>(),
        ExplorationRecipe.Painkiller => ModContent.ItemType<PainkillerRecipe>(),
        _ => 0
    };

    // Only before a successful opening publishes contents. Never poll an already-open chest.
    internal static void PrepareOpening(Player player, int index)
    {
        if (Main.netMode == NetmodeID.MultiplayerClient || player is not { active: true, dead: false }
            || index < 0 || index >= Main.chest.Length
            || Main.chest[index] is not { } chest) return;
        if (!candidates.TryGet(chest, out var candidate)) return;
        if (!WorldGen.InWorld(chest.x, chest.y, 0) || !Main.tile[chest.x, chest.y].HasTile
            || Chest.IsLocked(chest.x, chest.y)) return;
        var discovery = player.GetModPlayer<AlchemyRecipeDiscoveryPlayer>();
        if (Main.netMode == NetmodeID.Server && !discovery.ServerReady) return;
        discovery.ObservePossessions();
        ExplorationRecipe remaining = candidate.Remaining;
        foreach (var recipe in new[] { ExplorationRecipe.Featherlight, ExplorationRecipe.Painkiller })
        {
            if ((remaining & recipe) == 0) continue;
            int type = ScrollType(recipe);
            if (chest.item.Any(item => item is { IsAir: false } && item.type == type))
            {
                discovery.RecordRoll(recipe, true);
                remaining &= ~recipe;
                continue;
            }
            int slot = Array.FindIndex(chest.item, item => item == null || item.IsAir);
            // Full chests keep their opportunity until a later opening with space.
            if (slot < 0) continue;
            bool success = candidate.Roll(recipe) < discovery.ChancePercent(recipe);
            if (success) chest.item[slot] = new Item(type);
            discovery.RecordRoll(recipe, success);
            remaining &= ~recipe;
        }
        if (remaining == ExplorationRecipe.None) candidates.Remove(chest);
        else candidates.Register(chest, candidate with { Remaining = remaining });
        discovery.SendServerState();
    }

    private static bool IsTreasureChest(Chest chest)
    {
        if (chest == null || chest.x < 0 || chest.y < 0 || chest.x >= Main.maxTilesX || chest.y >= Main.maxTilesY
            || !chest.item.Any(item => item is { IsAir: false })) return false;
        Tile tile = Main.tile[chest.x, chest.y];
        return tile.HasTile && TileID.Sets.BasicChest[tile.TileType];
    }

    internal static bool IsUndergroundGoldChest(Chest chest) => IsTreasureChest(chest)
        && chest.y >= Main.worldSurface && chest.y < Main.UnderworldLayer
        && Main.tile[chest.x, chest.y].TileType == TileID.Containers
        && Main.tile[chest.x, chest.y].TileFrameX == 36;

    // Only naturally generated Ivy Chests are registered for painkiller discovery.
    internal static bool IsIvyChest(Chest chest) => IsTreasureChest(chest)
        && Main.tile[chest.x, chest.y].TileType == TileID.Containers
        && Main.tile[chest.x, chest.y].TileFrameX == 10 * 36;
}
