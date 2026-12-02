namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

internal sealed class FireTornadoOpeningSystem : ModSystem
{
    FireTornadoOpeningDrawing drawing;
    internal FireTornadoOpeningDrawing Drawing => drawing ??= new(Main.instance.GraphicsDevice,
        ModContent.Request<Texture2D>($"KL/{FireTornadoOpeningDrawing.AirflowTexture}", AssetRequestMode.ImmediateLoad).Value,
        ModContent.Request<Texture2D>($"伊蕾娜/{FireTornadoOpeningDrawing.FireAtlasPath}", AssetRequestMode.ImmediateLoad).Value);

    public override void Unload()
    {
        if (drawing is { } created) Main.QueueMainThreadAction(created.Dispose);
        drawing = null;
    }
}
