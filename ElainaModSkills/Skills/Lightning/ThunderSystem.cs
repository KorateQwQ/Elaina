using System;
using KL.ActionsSystem;
using 伊蕾娜.ElainaActions;
using static 伊蕾娜.ElainaModSkills.Skills.Lightning.ThunderRules;

namespace 伊蕾娜.ElainaModSkills.Skills.Lightning;

[Autoload(Side = ModSide.Client)]
internal sealed class ThunderSystem : ModSystem
{
    private Asset<Effect> effect;
    private Asset<Texture2D> noise, arcs;
    private ThunderRenderer renderer;
    private readonly ThunderBatch batch = new();
    private static float EffectMargin => 780f;

    public override void Load()
    {
        effect = Mod.Assets.Request<Effect>("Effects/Content/HeavenlyThunder");
        // 现有 256² 预制贴图的 R 通道为均匀白噪声，G 通道的云形数据不参与天雷。
        noise = Mod.Assets.Request<Texture2D>("ElainaModAlchemy/Rain/Assets/CloudNoise");
        arcs = ModContent.Request<Texture2D>("KL/Dusts/Lightning/LightningDust");
        On_Main.DrawPlayers_AfterProjectiles += SubmitThunder;
    }

    public override void Unload()
    {
        On_Main.DrawPlayers_AfterProjectiles -= SubmitThunder;
        if (renderer is { } drawing) Main.QueueMainThreadAction(drawing.Dispose);
        renderer = null;
    }

    // 只改变本地天空和环境日光，多个雷暴取最大值，不改世界时间、天气和 HUD。
    public override void ModifySunLightColor(ref Color tileColor, ref Color backgroundColor)
    {
        if (Main.gameMenu) return;
        float strength = 0;
        foreach (Projectile projectile in Main.ActiveProjectiles)
        {
            if (projectile.ModProjectile is not HeavenlyThunder storm) continue;
            float distance = Vector2.Distance(Main.LocalPlayer.Center, storm.Owner.Center);
            float proximity = 1 - Smooth(HorizontalReach, SkyRadius, distance);
            strength = Math.Max(strength, storm.StormStrength * proximity);
        }
        if (strength <= 0) return;
        backgroundColor = Shade(backgroundColor, SkyTint, strength);
        tileColor = Shade(tileColor, DaylightTint, strength);
    }

    // 角色绘制结束后提交，主场景和拍照流程都在稍后的 Dust.After 执行请求。
    private void SubmitThunder(On_Main.orig_DrawPlayers_AfterProjectiles orig, Main self)
    {
        orig(self);
        if (Main.gameMenu || Main.mapFullscreen) return;
        Matrix view = Main.GameViewMatrix.TransformationMatrix;
        float pixel = 1f / new Vector2(view.M11, view.M12).Length();
        Vector2 center = Main.screenPosition + Main.ScreenSize.ToVector2() * .5f;
        float reach = Main.screenWidth * pixel * .5f + EffectMargin;
        float verticalReach = Main.screenHeight * pixel * .5f + EffectMargin;
        batch.Begin(pixel);
        foreach (Player player in Main.ActivePlayers)
        {
            if (player.dead || MathF.Abs(player.Center.X - center.X) > reach || MathF.Abs(player.Center.Y - center.Y) > verticalReach) continue;
            var actions = player.GetModPlayer<ActionModPlayer>();
            if (actions.CurrentAnimAction is Action_Lightning { Charge: > 0 } cast)
                ThunderOpening.Gather(batch, cast.Tip, cast.Charge, (uint)actions.CurrentActionToken);
        }
        foreach (Projectile projectile in Main.ActiveProjectiles)
        {
            if (MathF.Abs(projectile.Center.X - center.X) > reach) continue;
            switch (projectile.ModProjectile)
            {
                case HeavenlyThunder storm when MathF.Abs(storm.BurstCenter.Y - center.Y) <= verticalReach:
                    ThunderOpening.Burst(batch, storm.BurstCenter, storm.Age / 60f, (uint)projectile.identity);
                    break;
                case ThunderStrike { Bolt: { } bolt } strike when bolt.Source.Y <= center.Y + verticalReach && bolt.End.Y >= center.Y - verticalReach:
                    bolt.Draw(batch, strike.Tick);
                    break;
            }
        }
        if (batch.Empty && batch.Flash <= 0) return;
        if (renderer == null)
        {
            effect.Wait();
            noise.Wait();
            arcs.Wait();
            renderer = new ThunderRenderer(self.GraphicsDevice, effect.Value, noise.Value, arcs.Value);
        }
        renderer.Request(batch, Matrix.CreateTranslation(-Main.screenPosition.X, -Main.screenPosition.Y, 0) * view);
    }
}
