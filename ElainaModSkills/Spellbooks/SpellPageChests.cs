using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Terraria.ID;
using Terraria.ModLoader.IO;
using 伊蕾娜.ElainaModAlchemy.Gameplay;
using 伊蕾娜.ElainaModSkills.Skills.Water;

namespace 伊蕾娜.ElainaModSkills.Spellbooks;

public sealed class SpellPageChests : ModSystem
{
    private sealed record Site(Chest Chest, bool IsWater, HashSet<string> Readers);
    private readonly Dictionary<Point, Site> sites = [];

    public override void ClearWorld() => sites.Clear();

    public override void PostWorldGen()
    {
        foreach (var chest in Main.chest)
        {
            if (chest == null) continue;
            var tile = Main.tile[chest.x, chest.y];
            if (!tile.HasTile || tile.TileType != TileID.Containers) continue;
            int style = tile.TileFrameX / 36;
            bool water = style == 17;
            if (water || (style is 3 or 4 && WorldGen.genRand.Next(100) < 30))
                sites.Add(new(chest.x, chest.y), new(chest, water, []));
        }
    }

    public override void SaveWorldData(TagCompound tag)
    {
        tag["SpellPageChests"] = sites.Where(pair => IsOriginalChest(pair.Key, pair.Value.Chest)).Select(pair => new TagCompound
            {
                ["X"] = pair.Key.X, ["Y"] = pair.Key.Y, ["Water"] = pair.Value.IsWater,
                ["Readers"] = pair.Value.Readers.ToList()
            }).ToList();
    }

    private static bool IsOriginalChest(Point at, Chest expected)
    {
        int index = Chest.FindChest(at.X, at.Y);
        return index >= 0 && ReferenceEquals(Main.chest[index], expected);
    }

    public override void LoadWorldData(TagCompound tag)
    {
        sites.Clear();
        foreach (var entry in tag.GetList<TagCompound>("SpellPageChests"))
        {
            Point at = new(entry.GetInt("X"), entry.GetInt("Y"));
            int index = Chest.FindChest(at.X, at.Y);
            if (index >= 0) sites.Add(at, new(Main.chest[index], entry.GetBool("Water"), [.. entry.GetList<string>("Readers")]));
        }
    }

    public static bool HasPage(Player player, Chest chest)
    {
        if (Main.netMode == NetmodeID.MultiplayerClient || player is not { active: true, dead: false } || chest == null) return false;
        var state = player.GetModPlayer<SpellPageReader>();
        if (!state.Ready || !ModContent.GetInstance<SpellPageChests>().sites.TryGetValue(new(chest.x, chest.y), out var site)
            || !ReferenceEquals(site.Chest, chest)) return false;
        return site.IsWater ? !state.WaterDiscovered : !site.Readers.Contains(state.CharacterId);
    }

    public static void Open(Player player, Chest chest)
    {
        if (!HasPage(player, chest) || Chest.IsLocked(chest.x, chest.y)) return;
        var state = player.GetModPlayer<SpellPageReader>();
        var site = ModContent.GetInstance<SpellPageChests>().sites[new(chest.x, chest.y)];
        if (site.IsWater) state.WaterDiscovered = true;
        else site.Readers.Add(state.CharacterId);
        state.Award(site.IsWater);
    }
}

public sealed class SpellPageReader : ModPlayer
{
    [Flags]
    private enum PageMask : ushort
    {
        None = 0,
        WindI = 1 << 0,
        WindII = 1 << 1,
        WaterI = 1 << 2,
        WaterII = 1 << 3,
        FireI = 1 << 4,
        FireII = 1 << 5,
        FireIII = 1 << 6,
        IceI = 1 << 7,
        IceII = 1 << 8,
        All = WindI | WindII | WaterI | WaterII | FireI | FireII | FireIII | IceI | IceII,
    }

    internal string CharacterId { get; private set; }
    private PageMask discovered;
    private PageMask knownBooks;
    private bool initialized, sentWater;
    internal bool WaterDiscovered
    {
        get => (discovered & PageMask.WaterI) != 0;
        set
        {
            if (value) discovered |= PageMask.WaterI;
            else discovered &= ~PageMask.WaterI;
        }
    }
    internal bool Ready => Main.netMode == NetmodeID.SinglePlayer || initialized;

    public override void Initialize()
    {
        CharacterId = Guid.NewGuid().ToString("N");
        discovered = PageMask.None;
        knownBooks = PageMask.None;
        initialized = sentWater = false;
    }

    internal bool HasDiscovered<T>() where T : BoundSpellbook
    {
        var book = ModContent.GetInstance<T>();
        return HasDiscovered(book.School, book.Tier);
    }

    internal bool HasDiscovered(BookSchool school, int tier) => (discovered & MaskFor(school, tier)) != 0;

    internal bool KnowsBook(BookSchool school, int tier) => (knownBooks & MaskFor(school, tier)) != 0;

    internal void DiscoverBook(BookSchool school, int tier)
    {
        var tiers = InclusiveMask(school, tier);
        knownBooks |= tiers;
        discovered |= tiers;
    }

    public void Observe(Item item)
    {
        if (item == null || item.IsAir) return;
        if (item.ModItem is SpellPage page) discovered |= MaskFor(page.School, page.Tier);
        else if (item.ModItem is BoundSpellbook book) DiscoverBook(book.School, book.Tier);
    }

    private static PageMask MaskFor(BookSchool school, int tier) => (school, tier) switch
    {
        (BookSchool.Wind, 1) => PageMask.WindI,
        (BookSchool.Wind, 2) => PageMask.WindII,
        (BookSchool.Water, 1) => PageMask.WaterI,
        (BookSchool.Water, 2) => PageMask.WaterII,
        (BookSchool.Fire, 1) => PageMask.FireI,
        (BookSchool.Fire, 2) => PageMask.FireII,
        (BookSchool.Fire, 3) => PageMask.FireIII,
        (BookSchool.Ice, 1) => PageMask.IceI,
        (BookSchool.Ice, 2) => PageMask.IceII,
        _ => throw new ArgumentOutOfRangeException(nameof(tier), $"未知魔法书阶位：{school} {tier}")
    };

    private static PageMask InclusiveMask(BookSchool school, int tier)
    {
        PageMask mask = PageMask.None;
        for (int current = 1; current <= tier; current++) mask |= MaskFor(school, current);
        return mask;
    }

    public override void SaveData(TagCompound tag)
    {
        tag["Reader"] = CharacterId;
        tag["Water"] = WaterDiscovered;
        tag["Pages"] = (int)discovered;
        tag["Books"] = (int)knownBooks;
    }

    public override void LoadData(TagCompound tag)
    {
        if (tag.ContainsKey("Reader")) CharacterId = tag.GetString("Reader");
        discovered = (PageMask)(tag.GetInt("Pages") & (int)PageMask.All);
        knownBooks = (PageMask)(tag.GetInt("Books") & (int)PageMask.All);
        if (tag.GetBool("Water")) discovered |= PageMask.WaterI;
    }

    public override void OnEnterWorld()
    {
        initialized = false;
        UpdateDiscovery();
    }

    public override void PostUpdate() => UpdateDiscovery();

    internal void UpdateDiscovery()
    {
        if (Main.netMode == NetmodeID.Server || Player.whoAmI != Main.myPlayer) return;
        ObservePossessions();
        if (!WaterDiscovered)
            WaterDiscovered = Player.GetModPlayer<ElainaSkillModPlayer>().HasUnlockedSkill<WaterLaserSKill>();
        if (Main.netMode != NetmodeID.MultiplayerClient || (initialized && sentWater == WaterDiscovered)) return;
        var packet = Packet();
        packet.Write(Guid.ParseExact(CharacterId, "N").ToByteArray());
        packet.Write(WaterDiscovered);
        packet.Send();
        initialized = true;
        sentWater = WaterDiscovered;
    }

    internal void ObservePossessions()
    {
        if (knownBooks == PageMask.All) return;
        foreach (Item item in Player.inventory) Observe(item);
        foreach (var bank in new[] { Player.bank, Player.bank2, Player.bank3, Player.bank4 })
            foreach (Item item in bank.item) Observe(item);
        if (Main.netMode != NetmodeID.Server && Player.whoAmI == Main.myPlayer) Observe(Main.mouseItem);
    }

    private ModPacket Packet()
    {
        var packet = Mod.GetPacket();
        packet.Write((byte)global::伊蕾娜.伊蕾娜.MessageType.SpellPageDiscovery);
        packet.Write(Player.whoAmI);
        return packet;
    }

    internal void Award(bool water)
    {
        if (Main.netMode == NetmodeID.Server)
        {
            var packet = Packet();
            packet.Write(water);
            packet.Send(Player.whoAmI);
        }
        else
        {
            discovered |= MaskFor(water ? BookSchool.Water : BookSchool.Fire, 1);
            int item = water ? ModContent.ItemType<TidewornPage>() : ModContent.ItemType<ScorchedPage>();
            AlchemyInventory.Give(Player, new Item(item), Player.GetSource_Misc("SpellPageChest"));
        }
    }

    internal static void Receive(BinaryReader reader, int sender, int owner)
    {
        if ((uint)owner >= Main.maxPlayers) return;
        var state = Main.player[owner].GetModPlayer<SpellPageReader>();
        if (Main.netMode == NetmodeID.Server && sender == owner)
        {
            var id = new Guid(reader.ReadBytes(16)).ToString("N");
            if (!state.initialized) state.CharacterId = id;
            state.WaterDiscovered |= reader.ReadBoolean();
            state.initialized = true;
        }
        if (Main.netMode == NetmodeID.MultiplayerClient && owner == Main.myPlayer) state.Award(reader.ReadBoolean());
    }
}
