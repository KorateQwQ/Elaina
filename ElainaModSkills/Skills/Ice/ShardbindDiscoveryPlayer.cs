namespace 伊蕾娜.ElainaModSkills.Skills.Ice;

/// <summary>仅在显式开启特效测试时授予冰凌锁。</summary>
public sealed class ShardbindDiscoveryPlayer : ModPlayer
{
    public override void OnEnterWorld()
    {
        if (!ShardbindSkill.VisualTestMode) return;
        var skills = Player.GetModPlayer<ElainaSkillModPlayer>();
        if (!skills.HasUnlockedSkill<ShardbindSkill>())
            skills.UnlockSkill(KL.SkillSystem.Skill.NewSkill(typeof(ShardbindSkill), Mod));
    }

}
