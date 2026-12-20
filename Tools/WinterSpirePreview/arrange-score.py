"""《雪落之前》：冰塔钢琴与弦乐版。只用独立乐器单音、吉他指板摩擦声和原音效。"""
import argparse
from functools import cache
from pathlib import Path
import subprocess
from urllib.parse import quote
from urllib.request import urlopen
import wave

import numpy as np


RATE = 48000
FRAMES = 681 * 800
TIME = np.arange(FRAMES) / RATE
HIT = 369 / 60
BEAT = 60 / 130
PICKUP = HIT - BEAT * 5 / 6

# VSCO 2 CE，各分组的八度编号不同，按录音实际音高映射 MIDI。
LIBRARY = 'https://raw.githubusercontent.com/sgossner/VSCO-2-CE/440300901dfe9275fd84e0b7763af1f8443ae62e/'
INSTRUMENTS = {
    'solo': ('Strings/Solo Violin/Arco Vib/LLVln_ArcoVib_{}_p',
             {64: 'E4', 69: 'A4', 72: 'C5', 76: 'E5'}),
    'violins': ('Strings/Violin Section/susVib/VlnEns_susVib_{}_v1',
                {69: 'A3', 72: 'C4', 76: 'E4', 79: 'G4', 83: 'B4'}),
    'violas': ('Strings/Viola Section/susvib/ViolaEns_susvib_{}_v1_1',
               {55: 'G2', 59: 'B2', 62: 'D3', 65: 'F3', 69: 'A3'}),
    'cellos': ('Strings/Cello Section/susvib/susvib_{}_v1_1',
               {40: 'E1', 43: 'G1', 47: 'B1', 50: 'D2'}),
    'harp': ('Strings/Harp/KSHarp_{}_mf', {76: 'E5', 79: 'G5'}),
    'bells': ('Percussion/Glock/glock_medium_{}', {84: 'C5', 91: 'G5'}),
}


def at(step):
    # 一格八分音符。黑场收弓，弱起和触地后六拍共用 130 BPM，白场再放慢。
    return np.interp(step, [0, 4, 8, 12, 16, 20, 21.25, 22, 24, 36, 37, 39, 44],
                     [.085, 1.13, 2.14, 3.10, 4.02, 5.01, 5.34, HIT - BEAT, HIT,
                      HIT + 6 * BEAT, 9.20, 9.87, 11.35])


def fade(*points):
    return np.interp(TIME, *zip(*points))[:, None]


def rms(x):
    return np.sqrt(np.mean(x ** 2))


def eq(x, *curve):
    n = len(x) + 4096
    gain = np.interp(np.fft.rfftfreq(n, 1 / RATE), *zip(*curve))
    return np.fft.irfft(np.fft.rfft(x, n, axis=0) * gain[:, None], n, axis=0)[:len(x)]


def add(bus, start, signal):
    i = round(start * RATE)
    count = min(len(signal), FRAMES - i)
    bus[i:i + count] += signal[:count]


def recording(ffmpeg, path, url, fetch):
    if fetch and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(url, timeout=90) as response:
            data = response.read()
        path.write_bytes(data)
    data = subprocess.check_output([ffmpeg, '-v', 'error', '-xerror', '-i', str(path), '-t', '4',
                                    '-ar', str(RATE), '-ac', '2', '-f', 'f32le', '-'])
    return np.frombuffer(data, '<f4').reshape(-1, 2).astype(float)


def piano_key(args, note):
    # Alexander Holm / Salamander Grand Piano，CC BY 3.0。保留原始双麦克风的声像。
    root = 3 * round(note / 3)
    name = ('C', 'Ds', 'Fs', 'A')[root % 12 // 3] + str(root // 12 - 1)
    raw = recording(args.ffmpeg, args.keys / f'{name}.mp3',
                    f'https://tonejs.github.io/audio/salamander/{name}.mp3', args.fetch)
    energy = (raw[:RATE // 10].reshape(-1, 48, 2) ** 2).mean(axis=(1, 2))
    onset = max(0, int(np.argmax(energy > energy.max() * .0025)) - 2) * 48
    pos = onset + np.arange(RATE * 2) * 2 ** ((note - root) / 12)
    i = pos.astype(int)
    key = raw[i] + (raw[i + 1] - raw[i]) * (pos - i)[:, None]
    key = .86 * key + .14 * key[:, ::-1]
    # 个别琴键两支话筒相差十余 dB，快速跨键时收窄左右的音量跳动，保留相位差。
    channel = np.sqrt(np.mean(key[:RATE // 7] ** 2, axis=0))
    key *= (channel.mean() / channel) ** .62
    key /= rms(key[:RATE // 7])

    # 提亮敲弦瞬间，而非给整段叠一层长鸣的音色。钢弦越短，高次泛音偏离整数倍越多。
    t = np.arange(len(key)) / RATE
    f = 440 * 2 ** ((note - 69) / 12)
    rng = np.random.default_rng(note)
    shine = np.zeros_like(key)
    stretch = .0007 * (f / 500) ** 1.6
    for h, weight in enumerate((.44, .35, .29, .19, .11, .07, .04, .03), 2):
        freq = h * f * np.sqrt(1 + stretch * (h*h - 1))
        decay = (1 - np.exp(-t * 420)) * np.exp(-t * (3.1 + h*h*.61 + f*.002))
        phase = rng.uniform(-np.pi, np.pi)
        for ch, side in enumerate((-1, 1)):
            angle = 2 * np.pi * (freq + side * .00038 * freq) * t
            shine[:, ch] += weight * decay * np.sin(angle + phase + side * .64)
    # 槌头与弦接触的短促气声。避开低频，不让每次落键都变成敲鼓。
    touch = eq(rng.normal(size=(4800, 2)), (0, 0), (2200, 0), (4700, .5),
               (8800, 1), (13200, .8), (15200, 0))
    shine *= np.interp(note, [43, 62, 74, 82, 88], [.09, .32, .96, 1.21, .66])
    shine[:len(touch)] += touch * (.39 * np.exp(-t[:len(touch)] * 115))[:, None]
    return key, shine


def piano(args):
    out = np.zeros((FRAMES, 2))
    rng = np.random.default_rng(681)
    sound = cache(lambda note: piano_key(args, note))

    def play(step, note, strength, hold, offset=0, lift=.36):
        key, shine = sound(note)
        if step < 21.25 <= step + hold:
            hold, lift = 21.25 - step, .115
        duration = at(step + hold) - at(step)
        length = round((duration + lift) * RATE)
        t = np.arange(length) / RATE
        release = np.clip((t - duration) / lift, 0, 1)
        env = np.minimum(t / .002, 1) * np.cos(release * np.pi / 2) ** 2
        # 急板里保留真琴的槌头，少加高次泛音，避免密集落键变成连续的铃声。
        bright = .28 + 1.10 * strength
        if 22 <= step < 35:
            env *= .9 + .39 * np.exp(-t / .033)
            bright *= .64
        signal = key[:length] + shine[:length] * bright
        add(out, at(step) + offset, signal * (env * strength)[:, None])

    # 开场的 D#–E–B 先藏在问句里，第二句把旋律交给独奏，钢琴退到和声里。
    # 每项为（位置，MIDI 音高，力度，踏板保留的八分音符数）。
    melody = [
        (.13, 71, .48, 2.7), (.48, 76, .77, 1.35), (1.56, 78, .57, .53),
        (2.05, 76, .81, 1.63), (3.56, 71, .62, 1.4),
        (5, 75, .54, .86), (5.95, 76, .67, 1.36), (6.94, 83, .84, 2.15),
        (9.04, 80, .76, 1.45), (10.53, 78, .56, .7), (11.1, 76, .74, 2.1),
        (12.95, 71, .46, 1.75), (14, 73, .61, 1.15), (15.08, 76, .67, 1.8),
        (16.48, 78, .78, 2), (18.45, 73, .51, 1.4), (19.9, 71, .62, 2.4),
        (20.52, 76, .54, .36), (20.97, 75, .76, .72),
    ]
    for step, note, velocity, hold in melody:
        play(step, note, velocity, hold)
        if step in (6.94, 16.48):
            play(step, note - 12, velocity * .5, hold + .4, .011)

    # 黑场的余响中只有右手弱起，D#–E 先轻轻露面；低音、扫弦和弓弦都等到 369 帧。
    for pulse, note, velocity in [(-5, 71, .54), (-5, 78, .82), (-3, 75, .65),
                                  (-2, 76, .74), (-1, 78, .81)]:
        play(24 + pulse/3, note, velocity, .54, .008 if note == 71 else 0, .12)

    # 每拍六音。重音每三颗一落，去掉弱音就能唱出后面的跨拍尾句；两手错开换指。
    runs = [
        [(83, 1.14), (80, .60), (76, .55), (73, .83), (71, .53), (73, .61)],
        [(76, .94), (81, .65), (80, .61), (83, 1.05), (81, .64), (78, .57)],
        [(75, .98), (66, .57), (71, .61), (76, .90), (75, .63), (78, .70)],
        [(83, 1.09), (80, .67), (78, .63), (75, .91), (71, .55), (75, .62)],
        [(76, 1.03), (80, .64), (83, .76), (80, .87), (85, .80), (83, .61)],
        [(75, .79), (71, .39), (73, .46), (76, .91), (80, .40), (81, .31)],
    ]
    for beat, group in enumerate(runs):
        for part, (note, velocity) in enumerate(group):
            step = 24 + beat * 2 + part / 3
            accent = part % 3 == 0
            delay = 0 if part == 0 else rng.uniform(-.004, .005)
            play(step, note, velocity, .74 if accent else .26, delay, .195 if accent else .094)
            if step in (24, 27, 30, 32, 34):
                play(step, note - 12, velocity * .49, 1.15, .009, .16)
    # 白场抽去六连音中间的两颗，保留同一条旋律；最后一次应答翻高八度。
    for step, note, velocity, hold in [(36, 83, .83, 1.65), (37, 87, .74, 1.05),
                                       (37.97, 88, .92, 1.5), (39, 83, .76, 4.7)]:
        play(step, note, velocity, hold)

    # 吉他已经拨过的低音不再同时落键。急板用开放五度和八度轮换，避免整拍的柱式和弦。
    harmony = [
        (0,  [52, 61]), (4,  [54, 59]), (8,  [49, 56, 64]), (12, [44, 52, 59]),
        (16, [42, 49, 57, 64]), (20, [47, 54]), (35, [45, 52, 59, 64]),
    ]
    for step, chord in harmony:
        for i, note in enumerate(chord):
            delay = i * .13 if step == 35 else (0, .96, 1.94, 2.92)[i]
            intensity = .5 if step < 8 else .39 if step == 35 else 1
            velocity = (.8, .45, .36, .32)[i] * intensity
            play(step + delay, note, velocity, 3.8 - delay, rng.uniform(-.01, .006))
    for step, bass, fifth, third in [(24, 45, 52, 61), (28, 47, 54, 63), (32, 49, 56, 64)]:
        play(step, bass - 12, .83, 3, .002, .25)
        play(step, bass, .72, 2.5, .015, .21)
        play(step + 2/3, fifth, .52, 1.74, -.01, .18)
        play(step + 4/3, bass + 12, .59, 1.24, .004, .18)
        play(step + 2, third, .56, 1.03, -.006, .2)
        if step < 32:
            play(step + 3, fifth, .46, .72, .006, .18)

    # 自己弹的 Aadd9 踏板尾音倒放；从最后一颗 B 下面长出来，再轻轻放开。
    bloom = np.zeros((RATE, 2))
    for note, gain in [(57, .27), (64, .33), (69, .18), (76, .53), (83, .49), (85, .19)]:
        key, _ = sound(note)
        bloom += gain * key[1600:RATE+1600][::-1]
    phase = np.arange(RATE) / RATE
    swell = np.sin(phase * np.pi / 2)**2 * np.clip((1 - phase) / .14, 0, 1)**2
    add(out, 10.21, bloom * swell[:, None] * (.76 / rms(bloom[-12000:])))
    out = eq(out, (0, 0), (55, .42), (110, 1.16), (235, .92), (390, .80),
             (730, 1.10), (1500, 1.24), (3100, 1.44), (7200, 1.08), (15000, .58))
    # 急板中让开高弦的歌唱区，保留左手琴箱共鸣，把快音的起音从碎冰中分出来。
    close = eq(out, (0, .98), (140, 1.11), (300, .89), (490, .68), (985, .64),
               (1700, 1.12), (3200, 1.23), (6400, 1.94), (10500, 2.25), (15700, .65))
    return out + (close - out) * fade((5.54, 0), (PICKUP, .88), (HIT, 1), (8.34, 1), (9.20, 0))


def chamber(args):
    @cache
    def sample(part, root):
        pattern, pitches = INSTRUMENTS[part]
        path = pattern.format(pitches[root]) + '.wav'
        return recording(args.ffmpeg, args.ensemble / Path(path).name, LIBRARY + quote(path), args.fetch)

    def pitched(part, note, seconds, offset, approach=0):
        root = min(INSTRUMENTS[part][1], key=lambda n: abs(n - note))
        raw = sample(part, root)
        # 钟琴与竖琴的录音略偏离平均律，避免和钢琴叠加时过度拍频。
        cents = {'bells': -12, 'harp': 8}.get(part, 0)
        t = np.arange(round(seconds * RATE)) / RATE
        pitch = note - root + cents / 100 + approach * np.maximum(0, 1 - t / .145) ** 2
        pos = offset * RATE + np.cumsum(2 ** (pitch / 12)) - 1
        i = pos.astype(int)
        return raw[i] + (raw[i + 1] - raw[i]) * (pos - i)[:, None]

    def bow(part, line, pan):
        # None 是收弓，不把休止前的音滑到下一句。重新入弓从命中帧起，不预先交叠。
        out = np.zeros((FRAMES, 2))
        for i, (step, note, weight) in enumerate(line[:-1]):
            if note is None:
                continue
            start, end = at(step), at(line[i+1][0])
            entry = step == 24
            overlap = .078 if part == 'solo' else .143
            attack = .019 if entry else min(overlap, start, (end - start) * .45)
            if entry:
                start += attack
            release = min(overlap, (end - start) * .45)
            if line[i+1][1] is None:
                release = .10 if end < HIT else .42
            duration = end - start + attack + release
            offset = (1.02 if part == 'solo' else 1.12) + (i % 3) * .125
            legato = i and line[i-1][1] is not None and part == 'solo'
            approach = np.clip((line[i-1][1] - note) * .07, -.32, .32) if legato else 0
            v = pitched(part, note, duration, offset, approach)
            t = np.arange(len(v)) / RATE - attack
            into = np.clip((t + attack) / (2*attack), 0, 1)
            away = np.clip((end - start + release - t) / (2*release), 0, 1)
            env = np.sin(.5 * np.pi * np.minimum(into, away))
            env *= .86 + .14 * np.sin(np.pi * np.clip(t / (end - start), 0, 1))
            add(out, start - attack, v * env[:, None] * weight / rms(v))
        return out * np.sqrt([1 - pan, 1 + pan])

    # 第一提琴拉长句，第二提琴在右侧逆向应答。中低弦的共同音跨过换和弦的位置。
    cellos = bow('cellos', [
        (1, 45, .55), (4, 47, .74), (8, 49, .81), (12, 44, .82), (16, 42, .87), (20, 47, .86),
        (21.15, None, 0), (24, 45, 1), (28, 47, 1), (32, 49, .96), (35, 45, .63), (40, None, 0)], .25)
    violas = bow('violas', [
        (3, 59, .4), (7.5, 56, .62), (11.5, 59, .66), (15.4, 61, .71), (19.5, 64, .76),
        (20.91, 63, .82), (21.24, None, 0), (24, 57, .94), (26, 61, .79), (27.9, 59, .91),
        (30.7, 63, .82), (32, 64, .8), (34.7, 61, .65), (37, 57, .49), (40, None, 0)], .12)
    violins = bow('violins', [
        (5.4, 71, .37), (9, 76, .52), (13.5, 71, .63), (16, 73, .74), (19.7, 76, .62),
        (20.75, 78, .81), (21.31, None, 0), (24, 83, 1), (25.95, 80, .88), (26.7, 78, .83),
        (27.32, 76, .77), (28, 78, .94), (29.6, 80, .79), (30.2, 83, .96), (31.85, 85, .93),
        (33.56, 83, .84), (34.35, 80, .76), (35.36, 76, .57), (38, None, 0)], -.48)
    seconds = bow('violins', [
        (24, 73, .8), (25.48, 76, .74), (27.2, 73, .68), (28.08, 71, .74),
        (29.65, 75, .84), (31.34, 78, .78), (32.24, 76, .73), (34.12, 71, .59), (37, None, 0)], .53)
    solo = bow('solo', [
        (6.93, 71, .37), (9, 68, .5), (10.48, 66, .47), (11, 64, .56),
        (12.94, 63, .56), (13.95, 64, .63), (15, 71, .75), (16.5, 69, .8),
        (18, 68, .71), (18.95, 66, .87), (20.44, 64, .73), (20.96, 63, .8), (21.25, None, 0),
        (24, 71, .8), (25.9, 68, .72), (26.67, 66, .62), (27.32, 64, .71), (28, 66, .77),
        (29.6, 68, .69), (30.16, 71, .84), (31.87, 73, .84), (33.56, 71, .73),
        (34.4, 68, .7), (35.48, 64, .58), (38.5, None, 0)], -.13)

    # 长线条下面再分一组短弓。与右手六连音形成三对二，弓速和落弓位置随重音改变。
    pulses = np.zeros_like(cellos)
    for step, root, fifth in [(24, 45, 52), (28, 47, 54), (32, 49, 56)]:
        for i, power in enumerate((1, .53, .74, .85, .54, .7)):
            pos = step + i * 2/3
            if pos >= 35:
                break
            length = .125 + power * .081
            part = 'cellos' if i % 2 == 0 else 'violas'
            pitch = (root, fifth + 12, fifth, root + 12, fifth, fifth + 12)[i]
            v = pitched(part, pitch, length, .31 + .128 * i, -.11)
            u = np.arange(len(v)) / len(v)
            env = np.sin(np.pi * np.minimum(u / .17, 1) / 2) * np.cos(np.pi * u / 2)**1.6
            pan = .36 if part == 'cellos' else -.34
            add(pulses, at(pos), v * (power * env / rms(v))[:, None] * np.sqrt([1-pan, 1+pan]))

    lower = eq(.89 * cellos + .73 * violas + 1.15 * pulses, (0, 0), (70, .7), (155, 1.28),
               (500, .83), (2700, .8), (6500, .68), (10500, 0))
    upper = eq(.82 * violins + .74 * seconds + solo, (0, 0), (205, .6), (390, .83), (730, .69),
               (1500, .92), (2800, .99), (4800, 1.37), (8500, 1.78), (14500, 0))
    lower_gain = fade((0, .005), (1.7, .013), (3.9, .023), (5.3, .037), (HIT, .074),
                      (7.78, .080), (8.4, .056), (9.3, .013), (10.35, 0))
    upper_gain = fade((1, .003), (2.9, .021), (4.3, .043), (5.3, .059), (HIT, .094),
                      (7.58, .103), (8.19, .089), (8.7, .055), (9.14, .026), (9.86, 0))
    strings = lower * lower_gain + upper * upper_gain

    ornaments = np.zeros_like(strings)
    # 最后一次爆冰后钢琴往下，竖琴反向从 B 滚上 C#，把高声部交还给第一提琴。
    for part, events in [('harp', [(11, 76), (14, 73), (15, 76), (16.5, 78), (19.9, 71), (20.56, 78),
                                   (24, 83), (27, 83), (30.2, 71), (30.62, 75), (31, 78), (31.35, 80),
                                   (31.67, 83), (32, 85), (33, 80), (35, 76), (36, 83)]),
                         ('bells', [(6.94, 83), (24, 83), (30, 83), (37, 87), (38, 88), (39, 83)])]:
        bell = part == 'bells'
        for step, note in events:
            v = pitched(part, note, 1.46, .0 if bell else .021)
            t = np.arange(len(v)) / RATE
            env = np.minimum(1, t / .0015) * np.clip((1.46-t)/.54, 0, 1)
            v = v * env[:, None] / rms(v[:RATE//8])
            strength = (.007 if bell else .011) * (.6 if step < 16 or step >= 35 else 1)
            if not bell and 30 < step <= 32:
                strength *= 1.3 + (step - 30) * .47
            add(ornaments, at(step) + (.013 if bell else 0), strength * v * ([.83, 1] if bell else [1, .78]))
    ornaments *= fade((5.31, 1), (5.52, 0), (HIT - .02, 0), (HIT, 1))
    return strings, ornaments


def guitar(args):
    # FluidR3 GM 钢弦木吉他和换把摩擦分开演奏。
    @cache
    def take(instrument, name):
        path = args.guitar / f'{instrument}_{name}.mp3'
        url = f'https://gleitz.github.io/midi-js-soundfonts/FluidR3_GM/{instrument}-mp3/{name}.mp3'
        return recording(args.ffmpeg, path, url, args.fetch)[:, 0]

    rng = np.random.default_rng(118)
    roots = {45: 'A2', 48: 'C3', 52: 'E3', 57: 'A3', 60: 'C4', 64: 'E4', 67: 'G4', 71: 'B4'}
    body = np.zeros((FRAMES, 2))
    fingers = np.zeros_like(body)

    def stroke(step, notes, width, level, hold, pan):
        # 拨片依次过弦，每根弦独立衰减，空弦多留一点余音。
        spacing = rng.uniform(.72, 1.25, len(notes) - 1)
        delays = np.r_[0, np.cumsum(spacing)] / spacing.sum() * width
        for note, delay in zip(notes, delays):
            root = min(roots, key=lambda k: abs(k - note))
            raw = take('acoustic_guitar_steel', roots[root])
            sustain = hold + (.14 if note in (59, 64) else 0) - delay
            t = np.arange(round((sustain + .12) * RATE)) / RATE
            detune = rng.uniform(-.027, .027) + .037 * np.exp(-t / .044)
            pos = np.cumsum(2 ** ((note - root + detune) / 12))
            v = np.interp(pos, np.arange(len(raw)), raw)
            v *= np.cos(np.clip((t-sustain) / .12, 0, 1) * np.pi/2) ** 2
            v *= level * rng.uniform(.84, 1.09) / rms(v[:RATE//8])
            add(body, at(step) + delay - .008, v[:, None] * np.sqrt([1-pan, 1+pan]))

    def scrape(start, duration, gain, pan, sample):
        # 绕弦上的滑指先加速再放开，叠上拨片斜刮几根弦时不等距的细响。
        raw = take('guitar_fret_noise', sample)
        u = np.arange(round(duration * RATE)) / (duration * RATE)
        pos = u + .02 * np.sin(2 * np.pi * u + pan) * np.sin(np.pi * u)
        slide = np.interp(pos * RATE * .295, np.arange(len(raw)), raw)
        texture = eq(rng.normal(size=(len(u), 2)), (0, 0), (3000, 0), (6400, .38),
                     (9500, .95), (12800, 1), (15200, 0))
        ridges = sum(np.exp(-((u - center) / width)**2) for center, width in
                     [(.11, .068), (.33, .067), (.52, .049), (.65, .062), (.8, .067)])
        sweep = slide[:, None] / rms(slide) + texture * (.31 + ridges[:, None])
        edge = np.clip(np.minimum(u, 1-u) * 18, 0, 1)
        add(fingers, start, sweep * (edge * gain)[:, None] * np.sqrt([1-pan, 1+pan]))

    # 两把琴不是复制延迟：一把从低到高扫开放弦，另一把从高把位轻轻回扫。
    stroke(0, [45, 52, 59, 61, 64], .137, .011, .94, -.61)
    scrape(.115, .30, .0069, -.78, 'G3')
    stroke(1.36, [69, 64, 61], .066, .006, .52, .59)
    scrape(.805, .255, .0056, .67, 'C4')
    stroke(4, [47, 54, 59, 63, 66], .092, .013, .90, -.55)
    scrape(1.585, .225, .0095, .8, 'G4')
    stroke(6.62, [71, 66, 63], .071, .009, .49, .61)
    stroke(8, [49, 52, 56, 59, 64], .117, .016, .90, -.56)
    scrape(2.83, .235, .006, -.7, 'G3')
    stroke(12, [44, 52, 56, 59, 64], .109, .014, .88, .48)
    stroke(15.92, [42, 49, 57, 61, 64], .113, .017, .86, -.52)
    stroke(19.95, [47, 54, 57, 64, 66], .094, .016, .29, .47)
    scrape(5.16, .214, .009, -.62, 'C4')
    stroke(24.04, [45, 52, 59, 61, 64], .068, .028, .91, -.64)
    stroke(24.11, [57, 64, 68, 71], .055, .019, .77, .58)
    stroke(27.94, [47, 54, 59, 63, 66], .084, .023, .91, .5)
    stroke(31.96, [49, 56, 59, 64], .09, .015, .76, -.54)
    stroke(35.03, [45, 52, 59, 61, 64], .171, .008, 1.35, .45)
    body = eq(body, (0, 0), (78, .5), (125, 1), (320, .56), (810, .66), (2200, 1.28),
              (5500, 1.63), (11000, 1.21), (16500, 0))
    # 齐奏用扫过钢弦的亮边提起第一拍，不加鼓或镲片。
    edge = eq(body, (0, 0), (3200, 0), (6500, .91), (10000, 1.64), (15200, 0))
    return body + fingers + edge * fade((HIT-.02, 0), (HIT, 1), (7.55, 1), (8.6, 0))


def room(notes):
    # 所有声部共用一间厅堂。散射尾音跨过镜头切点，冰塔本身的效果音不进混响。
    rng = np.random.default_rng(369)
    wet = np.zeros_like(notes)
    t = np.arange(RATE * 2) / RATE
    for ch in range(2):
        ir = rng.normal(size=len(t)) * np.clip((t - .017) * 52, 0, 1) * np.exp(-4.3 * t)
        ir = np.convolve(ir, np.hanning(10), 'same')
        n = FRAMES + len(ir)
        sound = .8 * notes[:, ch] + .2 * notes[:, 1 - ch]
        wet[:, ch] = np.fft.irfft(np.fft.rfft(sound, n) * np.fft.rfft(ir, n), n)[:FRAMES]
    # 换景先抽走厚重的共鸣，留下高频残响；弱起前恢复厅堂，避免整轨静音再硬开。
    a, b = round(5.26 * RATE), round(PICKUP * RATE)
    air = eq(wet[a:b], (0, .20), (670, .45), (1500, 1.4), (3400, 3.2), (8500, 2.2), (14000, 0))
    wet[a:b] += (air - wet[a:b]) * np.interp(TIME[a:b], [5.26, 5.46, 5.72, PICKUP], [0, 1, 1, 0])[:, None]
    return notes + wet * (rms(notes) / rms(wet)) * fade((8.1, .21), (9.65, .32), (10.45, .48), (11.35, .24))


def limit(x):
    # 双声道联动；用 5ms 预读保护局部峰值，不为一次触地削弱整首引子和余韵。
    z = np.pad(x, ((0, -len(x) % 48), (0, 0)))
    peaks = np.abs(z.reshape(-1, 48, 2)).max(axis=(1, 2))
    reduction = np.maximum(0, 1 - .87 / np.maximum(peaks, .87))
    for i in range(1, len(reduction)):
        reduction[i] = max(reduction[i], .98 * reduction[i-1])
    upcoming = np.lib.stride_tricks.sliding_window_view(np.pad(reduction, (0, 5)), 6)
    gain = 1 - np.convolve(upcoming.max(axis=1), np.ones(5) / 5, 'full')[:len(peaks)]
    return x * np.interp(TIME * 1000, np.arange(len(peaks)) + 1, gain)[:, None]


def arrange(args):
    keys = piano(args)
    strings, ornaments = chamber(args)
    levels = fade((0, .017), (1.5, .031), (2.7, .043), (4, .056), (5.27, .071),
                  (PICKUP, .063), (HIT - .016, .078), (HIT, .097), (7.55, .109), (8.2, .102),
                  (8.94, .065), (9.58, .055), (10.24, .049), (11.1, .065))
    edges = fade((0, 0), (.032, 1), (11.08, 1), (11.335, 0))
    strings = room(strings) * edges
    steel = room(guitar(args)) * edges
    keys = room(keys * levels / rms(keys[3*RATE:5*RATE])) * edges
    music = keys + room(ornaments) * edges + strings + steel
    with wave.open(str(args.dry)) as src:
        if src.getparams()[:4] != (2, 2, RATE, FRAMES):
            raise ValueError('需要 11.35 秒、48 kHz 双声道 PCM16 的原音效')
        dry = np.frombuffer(src.readframes(FRAMES), '<i2').reshape(-1, 2) / 32768
    # 仅在持续风声和碾压期间给旋律让出中频，四次碎冰的音头保持原样。
    middle = eq(dry, (0, 0), (170, 0), (360, .83), (900, 1), (3000, .87), (6300, 0))
    space = fade((2.45, 0), (3.4, .32), (5.27, .32), (5.41, 0), (HIT, 0), (6.24, .47), (8.1, .47), (8.8, 0))
    for frame in (402, 429, 447):
        space *= np.clip((np.abs(TIME[:, None] - frame/60 - .012) - .025) / .037, 0, 1)
    # 黑场的真空来自各声部收弓、抬踏板，厅堂反射不切断。低频风压等第一击才回来。
    effects = fade((0, .51), (1.7, .76), (2.45, .79), (3.3, .54), (5.27, .56),
                   (5.36, .22), (HIT - .015, .29), (HIT, 1), (6.24, .65), (8.28, .61), (9, .82))
    mix = music + (dry - middle * space) * effects
    args.output.mkdir(parents=True, exist_ok=True)
    for name, data in [('BGM', music), ('Mix', mix), ('Piano', keys), ('Strings', strings), ('Guitar', steel)]:
        data = limit(data)
        if not np.isfinite(data).all() or np.max(np.abs(data)) >= .90:
            raise ValueError(f'{name} 峰值异常')
        with wave.open(str(args.output / f'{name}.wav'), 'wb') as out:
            out.setparams((2, 2, RATE, FRAMES, 'NONE', 'not compressed'))
            out.writeframes(np.rint(data * 32767).astype('<i2').tobytes())
        print(f'{name}: {20*np.log10(rms(data)):.2f} dB RMS')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('dry', type=Path)
    cli.add_argument('output', type=Path)
    cli.add_argument('--keys', type=Path, required=True, help='Salamander 独立琴键目录')
    cli.add_argument('--ensemble', type=Path, required=True, help='VSCO 2 CE 单音目录')
    cli.add_argument('--guitar', type=Path, required=True, help='FluidR3 GM 钢弦和指板音目录')
    cli.add_argument('--fetch', action='store_true', help='仅为缺失的乐器单音联网下载')
    cli.add_argument('--ffmpeg', default='ffmpeg')
    arrange(cli.parse_args())
