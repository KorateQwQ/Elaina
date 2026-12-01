using System;
using KL.Drawing;
using KL.Dusts;

namespace 伊蕾娜.ElainaModSkills.Skills.Fire;

public sealed class FireTornadoButterflyDust : KLBasicDust
{
    public override string Texture => $"{Mod.Name}/{FireButterflyDrawing.LinePath}";
    static readonly Random VisualRandom = new();
    FireButterflyDrawing drawing;
    internal FireButterflyDrawing Wings => drawing ??= new FireButterflyDrawing(Main.instance.GraphicsDevice,
        ModContent.Request<Texture2D>(Texture, AssetRequestMode.ImmediateLoad).Value);

    sealed class State(FireTornadoButterfly flight) : DustInfo(flight.Life, Vector2.One)
    {
        public readonly FireTornadoButterfly Flight = flight;
        public Action<LayerDrawRequestSystem.DrawRequestContext> Draw;
    }

    internal static void Emit(Projectile tornado, float scale, int releaseIndex, FireTornadoButterfly.Layout layout)
    {
        var flight = layout.Create(VisualRandom, tornado.Center, tornado.velocity, scale, releaseIndex, tornado.timeLeft);
        var dust = Dust.NewDustDirect(flight.Position, 0, 0, ModContent.DustType<FireTornadoButterflyDust>());
        if (!dust.active || dust.dustIndex >= Main.maxDust) return;
        dust.position = flight.Position;
        dust.velocity = Vector2.Zero;
        dust.customData = new State(flight);
    }

    public override void OnSpawn(Dust dust)
    {
        dust.noGravity = true;
        dust.noLight = true;
        ShouldBloom = false;
        base.OnSpawn(dust);
    }

    public override bool Update(Dust dust)
    {
        if (dust.customData is not State state)
        {
            dust.active = false;
            return false;
        }
        var flight = state.Flight;
        flight.Step();
        state.CurrentLifeTime = Math.Max(0, flight.Life - flight.Age);
        state.LifeProgress = 1 - state.CurrentLifeTime / flight.Life;
        dust.position = flight.Position;
        dust.active = flight.Alive;
        return false;
    }

    public override void SubmitBloomDrawRequest(Dust dust)
    {
        if (dust.customData is not State state) return;
        state.Draw ??= context =>
        {
            if (context.IsFirst) EndBeginDraw();
            if (dust.active && ReferenceEquals(dust.customData, state))
            {
                var transform = Main.GameViewMatrix.TransformationMatrix *
                    Matrix.CreateOrthographicOffCenter(0, Main.screenWidth, Main.screenHeight, 0, 0, 1);
                var flight = state.Flight;
                Wings.Draw(transform, dust.position - Main.screenPosition, flight.Orientation, flight.Size, flight.Flap, flight.Opacity);
            }
            if (context.IsLast) EndBeginDraw();
        };
        LayerDrawRequestSystem.RequestBloom("Elaina:FireTornado:Butterflies", LayerDrawRequestSystem.DrawTargetLayer.OverPlayers,
            LayerDrawRequestSystem.DrawTiming.Before, state.Draw, order: state.Flight.Depth < 0 ? -90 : LayerDrawRequestSystem.DustOrder + 1);
    }

    public override void Unload()
    {
        if (drawing is { } created) Main.QueueMainThreadAction(created.Dispose);
        drawing = null;
        base.Unload();
    }
}
