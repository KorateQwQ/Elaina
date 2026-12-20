using System;
using KL.Drawing;
using Microsoft.Xna.Framework.Audio;
using ReLogic.Content;

namespace 伊蕾娜.ElainaModSkills.Skills.Ice;

[Autoload(Side = ModSide.Client)]
internal sealed class WinterSpireSystem : ModSystem
{
    private const string Root = "Effects/Tex/WinterSpire/";
    private Asset<Texture2D> ice, sky, veins, flakes;
    private Asset<Effect> shader;
    private SpireRenderer renderer;
    private byte[] track, pcm;
    private DynamicSoundEffectInstance playback;
    private WinterSpire audible;
    private int lastAudioTick;
    private static int AudioJumpTicks => 6;
    private static float Volume => .8f;
    internal SpireRenderer Renderer => renderer ??= new(Main.instance.GraphicsDevice, shader.Value,
        ice.Value, sky.Value, veins.Value, flakes.Value, track);

    public override void Load()
    {
        shader = Mod.Assets.Request<Effect>("Effects/Content/WinterSpire");
        ice = Mod.Assets.Request<Texture2D>(Root + "Icefield");
        sky = Mod.Assets.Request<Texture2D>(Root + "Sky");
        veins = Mod.Assets.Request<Texture2D>(Root + "Veins");
        flakes = Mod.Assets.Request<Texture2D>(Root + "Flakes");
        track = Mod.GetFileBytes(Root + "Spire.bin");
        pcm = Mod.GetFileBytes(Root + "Track.pcm");
        Main.OnPostDraw += UpdateAudio;
    }

    private void Stop()
    {
        playback?.Dispose();
        playback = null;
        audible = null;
    }

    private void UpdateAudio(GameTime time)
    {
        var current = WorldScene.Current as WinterSpire;
        if (Main.gameMenu || current == null || !current.Projectile.active || !current.VisibleTo(Main.LocalPlayer))
        {
            Stop();
            renderer?.ReleaseTarget();
            return;
        }
        bool resync = current != audible || current.Age < lastAudioTick || current.Age - lastAudioTick > AudioJumpTicks;
        lastAudioTick = current.Age;
        if (resync)
        {
            Stop();
            audible = current;
            if (!Terraria.Audio.SoundEngine.IsAudioSupported) return;
            int offset = current.Age * (48000 / 60) * 4;
            playback = new DynamicSoundEffectInstance(48000, AudioChannels.Stereo);
            playback.SubmitBuffer(pcm, offset, pcm.Length - offset);
            playback.Volume = Main.soundVolume * Volume;
            playback.Play();
        }
        if (playback == null) return;
        playback.Volume = Main.soundVolume * Volume;
        if (Main.gamePaused && playback.State == SoundState.Playing) playback.Pause();
        if (!Main.gamePaused && playback.State == SoundState.Paused) playback.Resume();
    }

    public override void OnWorldUnload() => Stop();
    public override void Unload()
    {
        Main.OnPostDraw -= UpdateAudio;
        Stop();
        if (renderer != null) Main.QueueMainThreadAction(renderer.Dispose);
        renderer = null;
        track = pcm = null;
    }
}
