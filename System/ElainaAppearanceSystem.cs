using KL.Drawing.PlayerPoses;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.DataStructures;
using Terraria.Graphics;
using Terraria.Graphics.Renderers;
using Terraria.ID;
using Terraria.ModLoader;
using 伊蕾娜.ElainaModAlchemy.Gameplay;

namespace 伊蕾娜.System;

/// <summary>Choose the visual equipment before vanilla derives hair, glow and composite-arm state.</summary>
public sealed class ElainaAppearanceSystem : ModSystem
{
    private static int _head = -1, _body = -1, _legs = -1;
    internal static LayeredPlayerPose Swimsuit { get; private set; }
    internal static LayeredPlayerPose Syaro { get; private set; }

    internal sealed class SwimsuitProfile : PlayerPoseProfile
    {
        public override int? SeatArmRow(bool front) => front ? 0 : null;
        public override bool HasFrontOverlay => true;
    }

    internal sealed class SyaroProfile : PlayerPoseProfile
    {
        // 坐裙在画布第 42 行接触座面，扫帚和家具的坐面基准在第 44 行。
        public override float SeatOffsetY => 2;
    }

    internal static void RegisterOutfits(Mod mod)
    {
        Swimsuit = LayeredPlayerPose.Register(mod, "Swimsuit", "Items/Armors/Swimsuit", new SwimsuitProfile());
        Syaro = LayeredPlayerPose.Register(mod, "Syaro", "Items/Armors/Syaro", new SyaroProfile());
    }

    public override void Load()
    {
        if (Main.dedServ) return;
        // ImproveGame hooks DrawPlayerFull before this mod loads. Its compiled
        // original can inline the tiny DrawPlayer forwarding method, bypassing a
        // later hook there. Hook the shared implementation instead, before it
        // prepares any equipment-dependent draw state (including portraits).
        On_LegacyPlayerRenderer.DrawPlayerInternal += DrawPlayerInternal;
        On_PlayerDrawLayers.DrawSittingLegs += DrawSittingLegs;
    }

    public override void PostSetupContent()
    {
        if (Main.dedServ) return;
        _head = EquipLoader.GetEquipSlot(Mod, "Elaina2", EquipType.Head);
        _body = EquipLoader.GetEquipSlot(Mod, "Elaina2", EquipType.Body);
        _legs = EquipLoader.GetEquipSlot(Mod, "Elaina2", EquipType.Legs);
        SetEquipmentFlags(_head, _body, _legs);
        PlayerPoseSystem.RegisterArmProfile(_body, PlayerPoseProfile.Default);
        Main.RunOnMainThread(() => ElainaDeathPose.Register(Mod)).GetAwaiter().GetResult();
    }

    private static void SetEquipmentFlags(int head, int body, int legs)
    {
        ArmorIDs.Head.Sets.DrawHead[head] = false;
        ArmorIDs.Body.Sets.HidesTopSkin[body] = true;
        ArmorIDs.Body.Sets.HidesArms[body] = true;
        ArmorIDs.Legs.Sets.HidesBottomSkin[legs] = true;
    }

    public override void Unload()
    {
        On_LegacyPlayerRenderer.DrawPlayerInternal -= DrawPlayerInternal;
        On_PlayerDrawLayers.DrawSittingLegs -= DrawSittingLegs;
        _head = _body = _legs = -1;
        Swimsuit = Syaro = null;
    }

    private static void DrawSittingLegs(On_PlayerDrawLayers.orig_DrawSittingLegs orig, ref PlayerDrawSet draw,
        Texture2D texture, Color color, int shader, bool glowmask, EquipType? equipType)
    {
        // 两套坐姿都自带腿。坐点直接取本次 PlayerDrawSet。
        if (!draw.drawPlayer.GetModPlayer<ElainaModplayer>().Elaina)
            orig(ref draw, texture, color, shader, glowmask, equipType);
    }

    internal static PoseEquipmentScope Begin(Player player, bool headOnly)
    {
        var owner = player.GetModPlayer<ElainaModplayer>();
        if (_head < 0 || !owner.Elaina) return default;
        if (player.GetModPlayer<ElainaOutfitPlayer>().VisiblePose is { } pose && (headOnly ||
            (!player.dead && !player.sleeping.isSleeping && !owner.BecomeAnimal && !owner.isACritter &&
             !player.GetModPlayer<AlchemyBrewingPlayer>().Active)))
            return pose.EquipForDrawing(player, headOnly);
        return new(player, _head, _body, _legs);
    }

    private static void DrawPlayerInternal(On_LegacyPlayerRenderer.orig_DrawPlayerInternal orig, LegacyPlayerRenderer renderer,
        Camera camera, Player player, Vector2 position, float rotation, Vector2 rotationOrigin,
        float shadow, float alpha, float scale, bool headOnly)
    {
        using var appearance = Begin(player, headOnly);
        if (!headOnly || !player.GetModPlayer<ElainaModplayer>().Elaina || !player.sleeping.isSleeping)
        {
            orig(renderer, camera, player, position, rotation, rotationOrigin, shadow, alpha, scale, headOnly);
            return;
        }

        // Sleeping hides the world equipment using an empty frame. Portraits still
        // need the normal head frame, which vanilla reads from bodyFrame.
        Rectangle bodyFrame = player.bodyFrame;
        try
        {
            player.bodyFrame = new Rectangle(0, 0, bodyFrame.Width, bodyFrame.Height);
            orig(renderer, camera, player, position, rotation, rotationOrigin, shadow, alpha, scale, headOnly);
        }
        finally
        {
            player.bodyFrame = bodyFrame;
        }
    }

}
