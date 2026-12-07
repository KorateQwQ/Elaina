namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

[Autoload(Side = ModSide.Client)]
internal sealed class FireTornadoOpeningSystem : ModSystem
{
    internal Asset<Texture2D> Wind { get; private set; }
    internal Asset<Texture2D> DarkRibbon { get; private set; }
    internal Asset<Texture2D> Fragments { get; private set; }
    internal Asset<Texture2D> WaterNoise { get; private set; }
    internal Asset<Texture2D> Displacement { get; private set; }
    internal Asset<Texture2D> Slash { get; private set; }
    internal Asset<Texture2D> FireRamp { get; private set; }
    internal Asset<Texture2D> GatherGlow { get; private set; }
    internal Asset<Texture2D> ShellGlow { get; private set; }
    internal Asset<Texture2D> ShellRing { get; private set; }
    private Asset<Texture2D> airflow;
    private Asset<Effect> mantle;
    internal FireTornadoOpeningDrawing Drawing { get; private set; }
    internal FireButterflyDrawing Wings { get; private set; }

    public override void Load()
    {
        Wind = ModContent.Request<Texture2D>("KL/Effects/Tex/Wind/wind1");
        DarkRibbon = ModContent.Request<Texture2D>("KL/Effects/Tex/Wind/Eff_Noise_705");
        Fragments = ModContent.Request<Texture2D>("KL/Effects/Tex/cellnoise");
        WaterNoise = ModContent.Request<Texture2D>("KL/Effects/Tex/水波");
        Displacement = ModContent.Request<Texture2D>("KL/Effects/Tex/Noise/Eff_Noise_20");
        Slash = ModContent.Request<Texture2D>("KL/Effects/Tex/222545rguggggwbpjh1j9h");
        FireRamp = ModContent.Request<Texture2D>(FireLaserBodyRenderer.RampTexture);
        GatherGlow = Mod.Assets.Request<Texture2D>(FireTornadoOpening.GlowPath);
        ShellGlow = Mod.Assets.Request<Texture2D>(FireTornadoShell.GlowPath);
        ShellRing = Mod.Assets.Request<Texture2D>(FireTornadoShell.RingPath);
        airflow = ModContent.Request<Texture2D>($"KL/{FireTornadoOpeningDrawing.AirflowTexture}");
        mantle = Mod.Assets.Request<Effect>(FireTornadoOpeningDrawing.MantlePath);
    }

    public override void PostSetupContent()
    {
        var spark = ModContent.GetInstance<FireTornadoSparkDust>();
        var butterfly = ModContent.GetInstance<FireTornadoButterflyDust>();
        Main.RunOnMainThread(() =>
        {
            airflow.Wait();
            mantle.Wait();
            spark.Texture2D.Wait();
            butterfly.Texture2D.Wait();
            spark.MainTexture = spark.Texture2D.Value;
            butterfly.MainTexture = butterfly.Texture2D.Value;
            var device = Main.instance.GraphicsDevice;
            Drawing = new FireTornadoOpeningDrawing(device, airflow.Value, mantle.Value);
            Wings = new FireButterflyDrawing(device, butterfly.MainTexture);
        }).GetAwaiter().GetResult();
    }

    public override void Unload()
    {
        if (Drawing is { } drawing) Main.QueueMainThreadAction(drawing.Dispose);
        if (Wings is { } wings) Main.QueueMainThreadAction(wings.Dispose);
        Drawing = null;
        Wings = null;
    }
}
