"""从坠落定稿的 ORA 制作三帧循环。编辑循环图层后用 --from-layers 合成。"""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from PIL import Image


art = run_path(str(Path(__file__).with_name('build.py')))
SOURCE = art['OUT']
OUT = SOURCE / '持续下落'
NAME = '伊蕾娜_持续下落'
WIDTH, HEIGHT = art['SIZE']
NFRAMES = 3
FRAME_MS = 160
empty, rows = art['empty'], art['rows']


def back_hair(base, phase):
    # 三绺发梢分别绕过弧顶，最细的外绺最后收回来。
    if phase == 1:
        hair = rows(1, [
            (37,'hWH'),(36,'H...W'),(40,'WH'),(40,'WWH'),(40,'WWHh'),
            (39,'WWWHh'),(39,'WWWHH'),(38,'WWWWHH'),(37,'WWWWHHh'),
            (36,'WWWWWHHh'),(34,'WWWWWWHHh'),(33,'WWWWWHHhh'),(31,'WWWWWHHhhh'),
            (31,'HHHHHHHhhh'),(31,'HHHHHHhhhh'),(32,'HHHHhhhhh'),
        ])
        rows(2, [
            (47,'hH'),(46,'W..h'),(46,'WH'),(45,'WWH'),(45,'WWHh'),
            (44,'WWWHh'),(44,'WWWWHh'),(43,'HWWWWHh'),(42,'HWWWWHh'),
            (41,'HHWWWWHh'),(40,'HHWWWWHh'),(38,'HHWWWWWWhh'),(37,'hHHWWWWWHhh'),
            (36,'hhHHWWWWWHhh'),(35,'hhhHHWWWHHhhh'),(34,'hhhHHHHHhhhm'),(33,'hhmmmmhhhhhmm'),
        ], hair)
        rows(8, [
            (51,'hH'),(53,'h'),(53,'H'),(53,'H'),(52,'WH'),(51,'WH'),
            (49,'HWHh'),(47,'HWHhh'),(45,'HHWHhh'),(43,'hHWHHhh'),(41,'hhHHHhh'),
        ], hair)
    else:
        hair = rows(3, [
            (39,'hWH'),(38,'H...WH'),(42,'WWH'),(42,'WWWH'),(42,'WWWHh'),
            (41,'WWWWHh'),(40,'WWWWHHh'),(39,'WWWWHHh'),(37,'WWWWWHHh'),
            (34,'WWWWWWHHh'),(32,'WWWWWWHHhh'),(31,'HHHHHHHHhh'),
            (31,'HHHHHHHhhh'),(32,'HHHHhhhhh'),
        ])
        rows(4, [
            (49,'hH'),(48,'H..h'),(47,'WH'),(47,'WWH'),(46,'WWWH'),(45,'WWWWh'),
            (44,'HWWWWh'),(43,'HWWWWHh'),(42,'HHWWWWHh'),(40,'HHWWWWWHh'),
            (38,'hHHWWWWWHhh'),(36,'hhHHWWWWWHhh'),(35,'hhhHHWWWHHhh'),(34,'hhhhHHHHHhhhm'),
        ], hair)
        rows(10, [
            (51,'hH'),(53,'h'),(53,'H'),(53,'H'),(52,'H'),(51,'WH'),
            (49,'HWHh'),(46,'HHWHhh'),(43,'hHWHHhh'),
        ], hair)

    # 沿头冠和耳侧逐行接回定稿，脸旁的发根始终在同一个落点。
    result = base.copy()
    cutoffs = [0] * 10 + [38, 39, 40, 41, 42, 43, 44, 45, 46]
    for y, left in enumerate(cutoffs):
        rect = (left, y, WIDTH, y + 1)
        result.paste(hair.crop(rect), (left, y))
    return result


def bend_columns(base, bands):
    """按列提起或放低布片，坐标沿用第一帧。"""
    result = base.copy()
    for left, right, dy in bands:
        rect = (left, 0, right, HEIGHT)
        section = base.crop(rect)
        bounds = section.getbbox()
        assert bounds is None or 0 <= bounds[1] + dy < bounds[3] + dy <= HEIGHT
        result.paste((0, 0, 0, 0), rect)
        result.paste(section, (left, dy))
    return result


def robe(base, phase):
    # 第二帧先鼓起腰后的大褶，第三帧风到外缘，翻出更宽的浅色里布。
    if phase == 1:
        result = bend_columns(base, [(11,17,-1), (35,43,-1), (47,49,1)])
        hem = [(23,'KDVVK'),(23,'DVVK'),(23,'LDVK'),(22,'cLLK'),(21,'CCLLK'),(22,'CCLK')]
    else:
        result = bend_columns(base, [(11,15,1), (40,44,1), (46,48,-1), (48,49,-2)])
        hem = [(20,'KDVVDK'),(19,'KDVVK'),(18,'cCLLK'),(18,'CCLLK'),(19,'cLLL')]
    result.paste((0, 0, 0, 0), (49, 0, WIDTH, HEIGHT))
    for x, (top, colors) in enumerate(hem, 49):
        for y, color in enumerate(colors, top):
            result.putpixel((x, y), art['INK'][color])
    return result


def skirt(base, phase):
    return bend_columns(base, [(13,19,-1)] if phase == 1 else [(13,17,1)])


def forelock(base, phase):
    result = base.copy()
    result.paste((0, 0, 0, 0), (28, 6, 33, 11))
    if phase == 1:
        return rows(7, [(29,'hW'),(28,'W'),(28,'HW'),(29,'hW')], result)
    return rows(8, [(31,'hW'),(30,'W'),(30,'H')], result)


def tied_lock(base, phase):
    result = base.copy()
    result.paste((0, 0, 0, 0), (0, 0, WIDTH, 18))
    if phase == 1:
        return rows(8, [(22,'hW'),(21,'W'),(21,'Wh'),(21,'Wh'),(22,'hW'),
                        (22,'g'),(23,'aG'),(23,'hW'),(24,'hW'),(25,'hh')], result)
    return rows(10, [(20,'hW'),(19,'W'),(19,'hW'),(20,'Wh'),(21,'hW'),
                     (22,'g'),(23,'aG'),(24,'hWh')], result)


def make_strip(plates):
    strip = Image.new('RGBA', (WIDTH, HEIGHT * NFRAMES))
    for index, plate in enumerate(plates):
        strip.paste(plate, (0, index * HEIGHT))
    return strip


def build_layers():
    first = art['ORA']['read_ora'](SOURCE / '伊蕾娜_坠落.ora', SOURCE / '图层',
                                   SOURCE / '伊蕾娜_坠落_分层合成.png')
    motions = {1: back_hair, 2: robe, 8: skirt, 9: skirt, 15: forelock, 16: tied_lock}
    strips = {}
    for name, plate in first.items():
        assert plate.size == (WIDTH, HEIGHT), name
        motion = motions.get(int(name[:2]))
        frames = [plate, motion(plate, 1), motion(plate, 2)] if motion else [plate] * NFRAMES
        strips[name] = make_strip(frames)
    return strips


def export(from_layers):
    directory = OUT / '图层'
    if from_layers:
        layers = {p.stem: art['ORA']['read_rgba'](p) for p in sorted(directory.glob('*.png'))}
    else:
        layers = build_layers()
    assert len(layers) == 16
    merged = Image.new('RGBA', (WIDTH, HEIGHT * NFRAMES))
    for layer in layers.values():
        assert layer.size == merged.size and not any(layer.getchannel('A').histogram()[1:255])
        merged.alpha_composite(layer)
    frames = [merged.crop((0, i * HEIGHT, WIDTH, (i + 1) * HEIGHT)) for i in range(NFRAMES)]
    assert len({frame.tobytes() for frame in frames}) == NFRAMES

    directory.mkdir(parents=True, exist_ok=True)
    if not from_layers:
        for name, layer in layers.items():
            layer.save(directory / f'{name}.png')
    png, ora = OUT / f'{NAME}.png', OUT / f'{NAME}.ora'
    merged.save(png)
    art['ORA']['write_ora'](ora, list(layers), list(layers.values()), merged)
    art['ORA']['read_ora'](ora, directory, png)

    singles = OUT / '逐帧'
    singles.mkdir(exist_ok=True)
    previews = []
    for i, frame in enumerate(frames, 1):
        frame.save(singles / f'{i:02}.png')
        card = Image.new('RGB', (WIDTH + 8, HEIGHT + 8), '#99a9b6')
        card.paste(frame, (4, 4), frame)
        previews.append(card.resize((card.width * 6, card.height * 6), Image.Resampling.NEAREST))
    gif = OUT / f'{NAME}.gif'
    previews[0].save(gif, save_all=True, append_images=previews[1:], duration=FRAME_MS, loop=0, disposal=1)
    with Image.open(gif) as loop:
        assert loop.n_frames == NFRAMES and loop.info['loop'] == 0
        for i, preview in enumerate(previews):
            loop.seek(i)
            assert loop.info['duration'] == FRAME_MS and loop.convert('RGB').tobytes() == preview.tobytes()


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--from-layers', action='store_true', help='从循环的图层 PNG 重新合成')
    export(parser.parse_args().from_layers)
