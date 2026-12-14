using System;
using KL.Drawing.PlayerPoses;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ModLoader;
using 伊蕾娜.ElainaModSkills.Skills.Fire;

namespace 伊蕾娜.System;

internal sealed class ElainaDeathPose : PlayerDeathPose
{
    private readonly Texture2D hat;
    private readonly DeathDissolve dissolve;
    private Vector2 hatCenter, hatSpeed;
    private float hatAngle;

    private static Rectangle HatSource => new(4, 1, 30, 20);
    private static Vector2 HatOffset => new(-1, -25);
    private static float HatLift => 1.45f;
    private static float HatDrift => 1.8f;
    private static float HatDrag => .94f;
    private static float HatGravity => .095f;
    private static float HatFallSpeed => 3.5f;
    private static float HatTilt => MathHelper.ToRadians(35f);
    // 帽檐最靠下的两个外轮廓点，相对贴图中心。倾斜后以较低的一点贴地。
    private static float BrimDepth(float tilt) => Math.Max(HatSource.Height / 2f,
        13f * MathF.Sin(tilt) + 9f * MathF.Cos(tilt));
    private static int HatTurnTicks => 36;

    private Vector2 HatPosition => hatCenter - Vector2.UnitY * (BrimDepth(Math.Abs(hatAngle)) - HatSource.Height / 2f);

    internal static void Register(Mod mod)
    {
        Asset<Texture2D> Load(string path) => mod.Assets.Request<Texture2D>(path, AssetRequestMode.ImmediateLoad);
        Register(Load("Items/Armors/新版身体/Death"), Load("Items/Armors/Swimsuit/Death"),
            Load("Items/accessories/ElainHatFrame").Value, new DeathDissolve.Art(path => Load(path).Value),
            () => ModContent.GetInstance<FireTornadoOpeningSystem>().Wings);
    }

    internal static void Register(Asset<Texture2D> normal, Asset<Texture2D> swimsuit, Texture2D hat,
        DeathDissolve.Art art, Func<FireButterflyDrawing> wings)
    {
        // 只在主线程加载阶段读一次正式帧条，所有玩家共用轮廓数据。
        var standard = DeathDissolve.ReadStrip(normal.Value);
        var summer = DeathDissolve.ReadStrip(swimsuit.Value);
        var brim = DeathDissolve.ReadPixels(hat, HatSource);
        DeathPosePlayer.Register(player =>
        {
            if (!player.GetModPlayer<ElainaModplayer>().Elaina) return null;
            var outfit = player.GetModPlayer<ElainaOutfitPlayer>();
            bool swim = outfit.DeathOutfit != null && outfit.DeathOutfit == ElainaAppearanceSystem.Swimsuit;
            bool wearsHat = outfit.DeathHat;
            var effect = new DeathDissolve(art, wings(), swim ? summer : standard, wearsHat ? brim : null, player.direction);
            return new ElainaDeathPose(player, swim ? swimsuit : normal, wearsHat ? hat : null, effect);
        });
    }

    private ElainaDeathPose(Player player, Asset<Texture2D> strip, Texture2D hat, DeathDissolve dissolve)
        : base(player, strip)
    {
        this.hat = hat;
        this.dissolve = dissolve;
        hatCenter = Waist + HatOffset * new Vector2(Direction, 1);
        hatSpeed = new Vector2(HatDrift * Direction, -HatLift);
    }

    protected override void UpdateAccessories()
    {
        if (hat != null && !dissolve.BodyGone) UpdateHat();
        dissolve.Update(Age, Frame, Waist, HatPosition, hatAngle);
    }

    private void UpdateHat()
    {
        hatSpeed.X *= HatDrag;
        hatSpeed.Y = Math.Min(hatSpeed.Y + HatGravity, HatFallSpeed);
        hatAngle = -Direction * HatTilt * Math.Min(1f, Age / (float)HatTurnTicks);
        var hitbox = new Point(HatSource.Width, HatSource.Height);
        if (Move(ref hatCenter, ref hatSpeed, -hitbox.ToVector2() / 2f, hitbox))
            hatSpeed = Vector2.Zero;
    }

    protected override void DrawAccessories(SpriteBatch batch, Vector2 screen)
    {
        if (hat == null || dissolve.Started) return;
        var effects = Direction > 0 ? SpriteEffects.None : SpriteEffects.FlipHorizontally;
        batch.Draw(hat, Terraria.Utils.Round(HatPosition - screen), HatSource,
            Lighting.GetColor(hatCenter.ToTileCoordinates()), hatAngle, HatSource.Size() / 2,
            1, effects, 0);
    }

    protected override void DrawBody(SpriteBatch batch, Vector2 screen)
    {
        if (!dissolve.Started) base.DrawBody(batch, screen);
        else dissolve.Draw(batch, screen, Frame, Waist, HatPosition, hatAngle, Grounded);
    }

    public override void DrawOverlay(GraphicsDevice device, Vector2 screen, Matrix transform) =>
        dissolve.DrawWings(device, screen, transform, Waist);
}
