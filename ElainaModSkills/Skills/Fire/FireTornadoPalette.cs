using Microsoft.Xna.Framework;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

// 全色 Bloom 会把大面积底色扩散到暗带。分别控制底火、黄芯和窄亮边，保留各层原有的覆盖率。
internal readonly struct FireTornadoPalette(bool bloom)
{
    private Vector4 Tint(float r, float g, float b) => bloom ? new Vector4(r, g, b, 1f) : Vector4.One;

    internal Vector4 Flame => Tint(.68f, .54f, .40f);
    internal Vector4 FlameEdge => new Vector4(1.3f, .5f, .1f, 1f) * Flame;
    internal Vector4 Highlight => Tint(.78f, .72f, .58f) * 1.2f;
    internal Vector4 Core => Tint(1.12f, .95f, .75f) * 2.4f;
    internal Vector4 Charcoal => Tint(.25f, .20f, .20f);
    internal Vector4 RingRim => new Color(255, 50, 11, 255).ToVector4() * 2f * Tint(1.6f, .92f, .86f);

    // 火星和烧边面积小，额外的红光主要体现在周围光晕里。
    private Vector4 Ember => Tint(1.95f, 1f, .92f);
    internal Vector4 BandEdge => new Vector4(7f, 2.4f, .4f, 1f) * Ember;
    internal Vector4 StoneEdge => new Vector4(5f, 1.7f, .3f, 1f) * Ember;
    internal static float SparkHdr => 12f;
    internal Vector4 Spark(float hdr) => new Vector4(hdr, hdr, hdr, 1f) * Ember;
}
