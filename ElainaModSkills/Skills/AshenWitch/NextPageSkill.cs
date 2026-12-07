using System;
using KL.DamageSystem;
using KL.SkillSystem;
using KL.SkillSystem.SilkyUI;
using Terraria.ID;
using 伊蕾娜.ElainaAttribute;

namespace 伊蕾娜.ElainaModSkills.Skills.AshenWitch;

[SkillUIInfo(State = 1, Pixels = 0)]
public sealed class NextPageSkill : ElainaSkill
{
    internal static int JourneyTicks => 30 * 60;
    internal static int PageTicks => 30 * 60;
    internal static float CompletionPercent => 50f;
    internal static float RecoveryPercentPerSecond => 2f;
    internal static int CrystalReward => 1;
    internal const string Art = "伊蕾娜/ElainaModSkills/Skills/AshenWitch/";

    public override bool IsPassiveSkill => true;
    public override bool IsToggleable => true;
    public override int MaxLevel => 1;
    public override Type[] PrerequisiteSkills => [typeof(AshenWitchSkill)];
    public override Vector2? ConstellationPosition => new Vector2(115, 100);
    public override Asset<Texture2D> SkillIcon
    {
        get => _skillIcon ??= ModContent.Request<Texture2D>(Art + "AshenWitchSkill2");
        set => _skillIcon = value;
    }
    public override Asset<Texture2D> ExtraIcon
    {
        get => _extraIcon ??= ModContent.Request<Texture2D>(Art + "AshenWitchSkill_Mask");
        set => _extraIcon = value;
    }
    public override string ConstellationUncoloredIconPath => Art + "4";
    protected override object[] SkillDescriptionArgs =>
        [CrystalReward, JourneyTicks / 60f, CompletionPercent, PageTicks / 60f, RecoveryPercentPerSecond];

    public override void Initialize()
    {
        MaxCD = MagicPointCost = -1;
        base.Initialize();
    }

    internal static bool IsEnabledFor(Player player) => player.active && !player.dead
        && player.GetModPlayer<ElainaAttributeModPlayer>().UniqueMagicEnabled
        && player.GetModPlayer<ElainaSkillModPlayer>().TryGetUnlockedModSkill(out NextPageSkill skill)
        && skill.BasicStatus == Skill.SKillBasicStatus.UnLock && skill.IsEnabled;

    internal static bool HasPage(Player player) => player.HasBuff<NextPage>() && IsEnabledFor(player);
}

public abstract class StoryBuff : ModBuff
{
    public override void SetStaticDefaults() => Main.buffNoSave[Type] = true;
    public override bool RightClick(int buffIndex) => false;

    public override void Update(Player player, ref int buffIndex)
    {
        if (player.whoAmI == Main.myPlayer && !NextPageSkill.IsEnabledFor(player))
            player.DelBuff(buffIndex--);
    }
}

public sealed class WaterJourney : StoryBuff
{
    public override string Texture => "伊蕾娜/Buffs/潋滟buff";
}

public sealed class FireJourney : StoryBuff
{
    public override string Texture => "伊蕾娜/Buffs/焰火buff";
}

public sealed class IceJourney : StoryBuff
{
    public override string Texture => "伊蕾娜/Buffs/寒霜buff";
}

public sealed class NextPage : StoryBuff
{
    public override string Texture => NextPageSkill.Art + nameof(NextPage);
}

public sealed class NextPageSystem : ModSystem
{
    public override void Load() => ElementBuildUpSystem.AfflictionChanged += OnAfflictionChanged;
    public override void Unload() => ElementBuildUpSystem.AfflictionChanged -= OnAfflictionChanged;

    private static void OnAfflictionChanged(int playerIndex, ElementType element, bool applied)
    {
        if ((uint)playerIndex >= Main.maxPlayers || !NextPageSkill.IsEnabledFor(Main.player[playerIndex])) return;
        if (Main.netMode == NetmodeID.SinglePlayer)
        {
            Record(Main.player[playerIndex], element, applied);
            return;
        }
        if (Main.netMode != NetmodeID.Server) return;
        var packet = ModContent.GetInstance<NextPageSystem>().Mod.GetPacket();
        packet.Write((byte)global::伊蕾娜.伊蕾娜.MessageType.StoryAffliction);
        packet.Write(playerIndex);
        packet.Write((byte)element);
        packet.Write(applied);
        packet.Send(playerIndex);
    }

    internal static void Receive(int playerIndex, ElementType element, bool applied)
    {
        if (Main.netMode == NetmodeID.MultiplayerClient && playerIndex == Main.myPlayer
            && NextPageSkill.IsEnabledFor(Main.LocalPlayer))
            Record(Main.LocalPlayer, element, applied);
    }

    private static void Record(Player player, ElementType element, bool applied)
    {
        if (applied) player.GetModPlayer<ChargePointPlayer>().Points.Restore(NextPageSkill.CrystalReward);
        int page = ModContent.BuffType<NextPage>();
        if (player.HasBuff(page))
        {
            player.AddBuff(page, NextPageSkill.PageTicks);
            return;
        }
        if (!applied) return;
        int water = ModContent.BuffType<WaterJourney>();
        int fire = ModContent.BuffType<FireJourney>();
        int ice = ModContent.BuffType<IceJourney>();
        int journey = element switch { ElementType.Water => water, ElementType.Fire => fire, ElementType.Ice => ice, _ => 0 };
        if (journey == 0 || player.HasBuff(journey)) return;
        player.AddBuff(journey, NextPageSkill.JourneyTicks);
        if (!player.HasBuff(water) || !player.HasBuff(fire) || !player.HasBuff(ice)) return;
        player.ClearBuff(water);
        player.ClearBuff(fire);
        player.ClearBuff(ice);
        player.AddBuff(page, NextPageSkill.PageTicks);
        player.GetModPlayer<ElainaAttributeModPlayer>().RegenPercentMagicPoint(NextPageSkill.CompletionPercent);
    }
}
