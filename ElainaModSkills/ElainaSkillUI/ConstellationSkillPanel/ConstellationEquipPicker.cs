using Microsoft.Xna.Framework;

namespace 伊蕾娜.ElainaModSkills.ElainaSkillUI.ConstellationSkillPanel;

internal sealed class ConstellationEquipPicker
{
    internal const int SlotSize = 42, SlotStride = 48;
    internal static int Padding => 16;
    private static int HeaderHeight => 45;
    private static int ButtonGap => 8;
    private const int Outside = -2, BetweenSlots = -1;
    private string _skill;
    private int? _pressed;
    internal bool IsOpen => _skill != null;

    internal static Rectangle Bounds(int count)
    {
        int width = Padding * 2 + SlotSize + (count - 1) * SlotStride;
        int height = HeaderHeight + SlotSize + Padding;
        return new(ConstellationDetail.Left + ConstellationDetail.Width - width,
            (int)ConstellationDetail.ActionTop - ButtonGap - height, width, height);
    }

    internal static Rectangle SlotArea(int slot, Rectangle bounds) =>
        new(bounds.X + Padding + slot * SlotStride, bounds.Y + HeaderHeight, SlotSize, SlotSize);

    internal static int Hit(Vector2 point, int count)
    {
        var bounds = Bounds(count);
        var pixel = new Point((int)point.X, (int)point.Y);
        if (!bounds.Contains(pixel)) return Outside;
        for (int i = 0; i < count; i++)
            if (SlotArea(i, bounds).Contains(pixel)) return i;
        return BetweenSlots;
    }

    internal void Open(ConstellationState state)
    {
        if (!state.CanEquip || state.CanUnequip) return;
        _skill = state.Selected;
        _pressed = null;
    }

    internal void Close()
    {
        _skill = null;
        _pressed = null;
    }

    internal void Validate(ConstellationState state)
    {
        if (IsOpen && (_skill != state.Selected || !state.CanEquip || state.CanUnequip)) Close();
    }

    internal void Press(Vector2 point, int count) => _pressed = Hit(point, count);

    // Returns true if a cooldown notice should be shown. The picker stays open on rejection.
    internal bool Click(Vector2 point, ConstellationState state)
    {
        state.Refresh();
        Validate(state);
        int hit = Hit(point, state.SlotCount);
        bool sameTarget = _pressed == hit;
        _pressed = null;
        if (!IsOpen || !sameTarget) return false;
        if (hit >= 0 && !state.Equip(hit)) return state.CooldownLocked != null;
        if (hit != BetweenSlots) Close();
        return false;
    }
}
