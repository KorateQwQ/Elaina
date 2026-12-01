using Terraria.ID;
using 伊蕾娜.System;

namespace 伊蕾娜.ElainaModSkills.Spellbooks;

public abstract class SpellPage(BookSchool school, int tier) : ModItem
{
    public BookSchool School => school;
    public int Tier => tier;
    public override string Texture => $"伊蕾娜/Items/魔法书/{Name}";

    public override void SetDefaults()
    {
        Item.width = Item.height = 32;
        Item.maxStack = Item.CommonMaxStack;
        Item.rare = ItemRarityID.Blue;
    }

    public override bool OnPickup(Player player)
    {
        player.GetModPlayer<SpellPageReader>().Observe(Item);
        return true;
    }
}

public sealed class GaleTornPage() : SpellPage(BookSchool.Wind, 1);
public sealed class GaleTornPage2() : SpellPage(BookSchool.Wind, 2);
public sealed class TidewornPage() : SpellPage(BookSchool.Water, 1);
public sealed class TidewornPage2() : SpellPage(BookSchool.Water, 2);
public sealed class ScorchedPage() : SpellPage(BookSchool.Fire, 1);
public sealed class ScorchedPage2() : SpellPage(BookSchool.Fire, 2);
public sealed class ScorchedPage3() : SpellPage(BookSchool.Fire, 3);
public sealed class RimeboundPage() : SpellPage(BookSchool.Ice, 1);
public sealed class RimeboundPage2() : SpellPage(BookSchool.Ice, 2);

public enum BookSchool { Wind, Water, Fire, Ice }

public abstract class BoundSpellbook(BookSchool school, int tier) : ModItem
{
    public BookSchool School => school;
    public int Tier => tier;
    public override string Texture => $"伊蕾娜/Items/魔法书/{School}BoundSpellbook";
    protected abstract int Page { get; }
    protected virtual int Previous => ItemID.Book;

    public override void SetDefaults()
    {
        Item.width = Item.height = 36;
        Item.maxStack = 1;
        Item.rare = Tier switch { 1 => ItemRarityID.Green, 2 => ItemRarityID.LightRed, _ => ItemRarityID.Yellow };
    }

    public override bool OnPickup(Player player)
    {
        player.GetModPlayer<SpellPageReader>().DiscoverBook(School, Tier);
        return true;
    }

    public override void AddRecipes() => CreateRecipe()
        .AddIngredient(Previous)
        .AddIngredient(Page)
        .AddCondition(ElainaSystem.IsElaina)
        .DisableDecraft()
        .Register();
}

public sealed class WindBookI() : BoundSpellbook(BookSchool.Wind, 1)
{
    protected override int Page => ModContent.ItemType<GaleTornPage>();
}
public sealed class WindBookII() : BoundSpellbook(BookSchool.Wind, 2)
{
    protected override int Previous => ModContent.ItemType<WindBookI>();
    protected override int Page => ModContent.ItemType<GaleTornPage2>();
}
public sealed class WaterBookI() : BoundSpellbook(BookSchool.Water, 1)
{
    protected override int Page => ModContent.ItemType<TidewornPage>();
}
public sealed class WaterBookII() : BoundSpellbook(BookSchool.Water, 2)
{
    protected override int Previous => ModContent.ItemType<WaterBookI>();
    protected override int Page => ModContent.ItemType<TidewornPage2>();
}
public sealed class FireBookI() : BoundSpellbook(BookSchool.Fire, 1)
{
    protected override int Page => ModContent.ItemType<ScorchedPage>();
}
public sealed class FireBookII() : BoundSpellbook(BookSchool.Fire, 2)
{
    protected override int Previous => ModContent.ItemType<FireBookI>();
    protected override int Page => ModContent.ItemType<ScorchedPage2>();
}
public sealed class FireBookIII() : BoundSpellbook(BookSchool.Fire, 3)
{
    protected override int Previous => ModContent.ItemType<FireBookII>();
    protected override int Page => ModContent.ItemType<ScorchedPage3>();
}
public sealed class IceBookI() : BoundSpellbook(BookSchool.Ice, 1)
{
    protected override int Page => ModContent.ItemType<RimeboundPage>();
}
public sealed class IceBookII() : BoundSpellbook(BookSchool.Ice, 2)
{
    protected override int Previous => ModContent.ItemType<IceBookI>();
    protected override int Page => ModContent.ItemType<RimeboundPage2>();
}
