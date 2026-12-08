using 伊蕾娜.Config;
using 伊蕾娜.ElainaModSkills.ElainaSkillUI.ConstellationSkillPanel;
using KL.SkillSystem;
using KL.AttributeSystem;
using KL.Extensions;
using Terraria.DataStructures;
using Terraria.ModLoader.IO;
using 伊蕾娜.ElainaModSkills.ElainaSkillUI;
using 伊蕾娜.ElainaModSkills.Skills.Fire;
using 伊蕾娜.ElainaModSkills.Skills.Lightning;
using 伊蕾娜.ElainaModSkills.Skills.MagicMissile;
using 伊蕾娜.ElainaModSkills.Skills.Water;
using 伊蕾娜.ElainaModSkills.Skills.Wind;
using Terraria.ID;
using 伊蕾娜.ElainaAttribute;

namespace 伊蕾娜.ElainaModSkills;


public class ElainaSkillModPlayer : KLSkillModPlayer
{
    public override AttributeComponent Attributes => Player.GetModPlayer<ElainaAttributeModPlayer>().Attributes;

    public override int MaxSkillSlot => 8;

    public static int CurrentSkillIndex = -1;
    
    public static ElainaSkillBar ElainaSkillBar;
    public static ElainaSkillPanel ElainaSkillPanel;
    public static ElainaSkillModPlayer SkillModPlayer => Main.LocalPlayer.GetModPlayer<ElainaSkillModPlayer>();
    
    public new static List<Skill> GetActiveSkill => SkillModPlayer.ActiveSkill;
    public new static Dictionary<string,Skill> GetUnlockedSkill => SkillModPlayer.UnlockedSkill;

    public bool HasUnlockedSkill<TSkill>() where TSkill : ElainaSkill
    {
        return TryGetUnlockedSkill<TSkill>(out _);
    }

    public bool TryGetUnlockedSkill<TSkill>(out Skill skill) where TSkill : ElainaSkill
    {
        return UnlockedSkill.TryGetValue(typeof(TSkill).Name, out skill);
    }

    public bool TryGetUnlockedModSkill<TSkill>(out TSkill modSkill) where TSkill : ElainaSkill
    {
        if (TryGetUnlockedSkill<TSkill>(out Skill skill) && skill.ModSkill is TSkill targetSkill)
        {
            modSkill = targetSkill;
            return true;
        }

        modSkill = null;
        return false;
    }

    /// <summary>按各技能的初始化规则，自动习得初始即已学习的技能。</summary>
    public void LearnInitialSkills()
    {
        foreach (Skill template in Skill.RegisterSkill.Values)
        {
            if (template?.ModSkill is not ElainaSkill modSkill || !modSkill.LearnedOnInitialize(Player)) continue;
            // 注册表中的是共享模板，需要为玩家创建独立实例。
            UnlockSkill(Skill.NewSkill(modSkill.GetType(), template.Mod));

            int slot = modSkill.InitialSkillSlot;
            if (slot < 0 || slot >= MaxSkillSlot
                || !UnlockedSkill.TryGetValue(modSkill.GetType().Name, out Skill owned)) continue;
            // 新角色的技能栏此时尚未展开为固定槽位。
            while (ActiveSkill.Count < MaxSkillSlot) ActiveSkill.Add(null);
            if (ActiveSkill[slot] != null || owned.IsEquipSkill) continue;
            // 新角色创建时仍在菜单中，直接写入槽位，不触发技能栏刷新事件。
            ActiveSkill[slot] = owned;
            owned.SkillSlot = slot;
        }
    }

    public override void SaveData(TagCompound tag)
    {
        base.SaveData(tag);
    }

    public override void LoadData(TagCompound tag)
    {
        base.LoadData(tag);
        // 已装备的技能也会写入技能栏列表，两份记录只退还一次。
        foreach (string list in new[] { "UnlockSkill", "SkillForSave" })
        {
            foreach (var saved in tag.GetList<TagCompound>(list))
            {
                if (saved.GetString("modSkillType") != "伊蕾娜.ElainaModSkills.Skills.Ice.FrostVeilSkill") continue;
                var data = saved.GetCompound("modSkillData");
                // 更早的存档没有投入记录。霜幕当时首次研习与每次升级均为 20 点。
                long refund = data.TryGet("paidStudyPoints", out int paid) ? paid : 20L * data.GetInt("Level");
                SkillPoint = (int)global::System.Math.Clamp(SkillPoint + global::System.Math.Max(0L, refund), 0, int.MaxValue);
                return;
            }
        }
    }

    public override void ResetEffects()
    {
        base.ResetEffects();
    }

    public override void PostUpdate()
    {
        if (Main.netMode != NetmodeID.Server && Player.whoAmI == Main.myPlayer
            && KeyBind.OpenSkillPanel?.JustPressed == true)
            ConstellationSkillPanel.TogglePanel();
        base.PostUpdate();
    }

    /// <summary>手持伊蕾娜的法杖或未持武器（工具不算武器，沿用 KL 的判定）时，已装备技能才恢复冷却。</summary>
    public bool CooldownsRecovering => ElainaModplayer.IsWand(Player.HeldItem.type) || !Player.HeldItem.IsWeapon();

    protected override void UpdateSkillCooldowns(float deltaTime)
    {
        if (!CooldownsRecovering) return;
        base.UpdateSkillCooldowns(deltaTime);
    }

    /// <summary>冷却中的技能不能离开技能栏，避免换下技能绕过冷却；在栏内换位不受限制。</summary>
    public static bool IsUnequipLocked(Skill skill) => skill?.ModSkill != null && skill.InCD;
    public ElainaSkill GetCurrentSkill()
    {
        return null;
    }

    //技能信息更新时，如果当前技能index为空，试图重新选择第一个有效的技能。
    public override void OnSkillsUpdated()
    {
        ReSetCurrentSkillIndex();
        ElainaSkillBar?.UpdateSkillBar();
        base.OnSkillsUpdated();
    }

    void ReSetCurrentSkillIndex()
    {
        if (CurrentSkillIndex < 0||CurrentSkillIndex>=GetActiveSkill.Count|| GetActiveSkill[CurrentSkillIndex]== null
            || GetActiveSkill[CurrentSkillIndex].ModSkill is Skills.DollControl.DollControlSkill)
        {
            CurrentSkillIndex = -1;
            for (int i = 0; i < GetActiveSkill.Count; i++)
            {
                if (GetActiveSkill[i] != null && GetActiveSkill[i].ModSkill is not Skills.DollControl.DollControlSkill)
                {
                    CurrentSkillIndex = i;
                    break;
                }
            }
        }
    }
    
    //增加技能栏等技能栏变动事件，kl还没写。
    protected override void OnSkillsUIUpdated()
    {
        base.OnSkillsUIUpdated();
    }

    public bool CanUseSkill()
    {
        if (CurrentSkillIndex < 0 || CurrentSkillIndex >= GetActiveSkill.Count
            || GetActiveSkill[CurrentSkillIndex] == null || Main.myPlayer != Player.whoAmI)
        {
            return false;
        }

        Skill skill = GetActiveSkill[CurrentSkillIndex];
        if (skill.ModSkill is ElainaSealedSkill { IsSealed: true } sealedSkill)
        {
            if (Main.mouseLeft) sealedSkill.NotifySealedAttempt();
            return false;
        }
        // InCD 只表示层数未满；只要还有一层就允许释放。
        if (skill.Stack <= 0 || skill.ModSkill is not ElainaSkill elainaSkill)
        {
            return false;
        }

        ElainaAttributeModPlayer attributePlayer = Player.GetModPlayer<ElainaAttributeModPlayer>();
        if (!attributePlayer.UniqueMagicEnabled || !skill.ModSkill.CanUseSkill())
        {
            return false;
        }

        if (elainaSkill.MagicPointCost > 0 && !attributePlayer.ConsumeMagicPoint(elainaSkill.MagicPointCost, false))
        {
            if (Main.mouseLeftRelease)
            {
                PrintText(Language.GetText($"Mods.伊蕾娜.SkillInfo.LackOfMagic").Value);
            }

            return false;
        }

        return true;
    }

    /// <summary>当前技能是否让魔杖进入原版使用，须在 <see cref="CanUseSkill()"/> 通过后调用。</summary>
    public bool BeginWandUse() => GetActiveSkill[CurrentSkillIndex].ModSkill is ElainaSkill skill && skill.BeginWandUse();

    public override void UseSkill(int index=0, IEntitySource source = null)
    {
        if (index < 0 || index >= GetActiveSkill.Count || GetActiveSkill[index] == null||Main.myPlayer!=Player.whoAmI) return;

        Skill skill = GetActiveSkill[index];
        // InCD 只表示层数未满；只要还有一层就允许释放。
        if (skill.Stack <= 0 || skill.ModSkill is not ElainaSkill elainaSkill)
        {
            return;
        }

        ElainaAttributeModPlayer attributePlayer = Player.GetModPlayer<ElainaAttributeModPlayer>();
        if (!attributePlayer.UniqueMagicEnabled || !skill.ModSkill.CanUseSkill())
        {
            return;
        }

        skill.UseSkill(source, Attributes);
    }

    public void UseSkill(IEntitySource source = null)
    {
        UseSkill(CurrentSkillIndex, source);
    }

    public override void OnEnterWorld()
    {
        CurrentSkillIndex = -1;
        ReSetCurrentSkillIndex();
        base.OnEnterWorld();
    }

    public override void ModifyHitNPCWithProj(Projectile proj, NPC target, ref NPC.HitModifiers modifiers)
    {
        //modifiers.DisableCrit();
        base.ModifyHitNPCWithProj(proj, target, ref modifiers);
    }

    public static int GetCurrentSkillType()
    {
        return ModContent.ProjectileType<FinalLightning>();
    }
    
}
