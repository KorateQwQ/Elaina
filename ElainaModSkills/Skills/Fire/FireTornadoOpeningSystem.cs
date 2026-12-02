namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

internal sealed class FireTornadoOpeningSystem : ModSystem
{
    FireTornadoOpeningDrawing drawing;
    internal FireTornadoOpeningDrawing Drawing => drawing ??= new(Main.instance.GraphicsDevice,
        ModContent.Request<Texture2D>($"KL/{FireTornadoOpeningDrawing.AirflowTexture}", AssetRequestMode.ImmediateLoad).Value,
        ModContent.Request<Effect>($"伊蕾娜/{FireTornadoOpeningDrawing.MantlePath}", AssetRequestMode.ImmediateLoad).Value,
        Tex("KL/Effects/Tex/水波"), Tex("KL/Effects/Tex/Noise/Eff_Noise_20"), Tex("KL/Effects/Tex/Wind/wind1"),
        Tex("伊蕾娜/ElainaModSkills/Skills/Fire/FireTornadoFireRamp"));

    static Texture2D Tex(string path) => ModContent.Request<Texture2D>(path, AssetRequestMode.ImmediateLoad).Value;

    public override void Unload()
    {
        if (drawing is { } created) Main.QueueMainThreadAction(created.Dispose);
        drawing = null;
    }
}
