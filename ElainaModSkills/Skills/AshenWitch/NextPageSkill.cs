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
    internal static int MagicPerSpell => 10;
    internal static int MaximumBonus => 100;
    internal static float RestoreMissingPercent => 25f;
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
    protected override object[] SkillDescriptionArgs => [MagicPerSpell, MaximumBonus, RestoreMissingPercent];

    public override void Initialize()
    {
        MaxCD = MagicPointCost = -1;
        base.Initialize();
    }

    internal static int CountSpells(ElainaSkillModPlayer skills)
    {
        int count = 0;
        foreach (var owned in skills.UnlockedSkill.Values)
        {
            if (owned.BasicStatus != Skill.SKillBasicStatus.UnLock || owned.ModSkill is not ElainaSkill { IsPassiveSkill: false } spell) continue;
            // 回城等功能魔法没有输出配置；只排除普攻，不依赖技能栏或进修等级。
            if (SkillBalanceSystem.TryGetSkill(spell.BalanceId, out var entry) && entry.Kind == SkillBalanceKind.BasicAttack) continue;
            count++;
        }
        return count;
    }

    internal static int Bonus(int count) => Math.Clamp(count * MagicPerSpell, 0, MaximumBonus);

    public override void UpdateEquips(Player player)
    {
        if (!IsEnabledFor(player)) return;
        int count = player.whoAmI == Main.myPlayer ? CountSpells(player.GetModPlayer<ElainaSkillModPlayer>())
            : player.GetModPlayer<SkillSyncPlayer>().RemoteSpellCount;
        player.GetModPlayer<ElainaAttributeModPlayer>().BonusMaxMagicPoint += Bonus(count);
    }

    internal static bool IsEnabledFor(Player player) => player.active && !player.dead
        && player.GetModPlayer<ElainaAttributeModPlayer>().UniqueMagicEnabled
        && player.GetModPlayer<ElainaSkillModPlayer>().TryGetUnlockedModSkill(out NextPageSkill skill)
        && skill.BasicStatus == Skill.SKillBasicStatus.UnLock && skill.IsEnabled;
}

public sealed class NextPageSystem : ModSystem
{
    public override void Load() => ElementStrikeSystem.AfflictionConverted += OnConversion;
    public override void Unload() => ElementStrikeSystem.AfflictionConverted -= OnConversion;

    private static void OnConversion(int owner, ulong group, ElementType previous, ElementType current)
    {
        if ((uint)owner >= Main.maxPlayers) return;
        var player = Main.player[owner];
        if (!NextPageSkill.IsEnabledFor(player) || !player.GetModPlayer<SkillSyncPlayer>().ClaimConversion(group)) return;
        if (Main.netMode == NetmodeID.SinglePlayer) Restore(player);
        else if (Main.netMode == NetmodeID.Server)
        {
            var packet = ModContent.GetInstance<NextPageSystem>().Mod.GetPacket();
            packet.Write((byte)global::伊蕾娜.伊蕾娜.MessageType.StoryAffliction);
            packet.Write(owner);
            packet.Send(owner);
        }
    }

    internal static void Restore(Player player)
    {
        if (NextPageSkill.IsEnabledFor(player))
            player.GetModPlayer<ElainaAttributeModPlayer>().RegenPercentMagicPoint(NextPageSkill.RestoreMissingPercent, basedOnMissingMagic: true);
    }
}
