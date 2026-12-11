"""从纱路向右站姿的 ORA 和逐格动作稿导出透明素材与审稿图。"""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

from poses import INK, SIZE, STAND, draw_pose

HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1]
STANDING = CHARACTER / '立绘'
OUT = CHARACTER / '受击动作'
NAME = '桐间纱路_向右受击'
STRIP = '桐间纱路_受击帧条'
PHASES = ('站姿', '缩肩', '失衡', '收势')
HOLD_MS = (760, 70, 150, 120)
TOOLS = run_path(str(CHARACTER.parents[1] / '跑步研究/桐间纱路/run.py'))
NEAREST = Image.Resampling.NEAREST


def label(board, xy, words, size=16, bold=False, color='#394542', anchor='lt'):
    name = 'msyhbd.ttc' if bold else 'msyh.ttc'
    ImageDraw.Draw(board).text(xy, words, font=ImageFont.truetype(name, size), fill=color, anchor=anchor)


def stamp(board, image, xy, scale):
    im = image.resize((image.width * scale, image.height * scale), NEAREST)
    board.paste(im, xy, im)


def compare_card(standing, action):
    # 背景中的水平线在 y=56 的画布边缘，占用角色画布外的一行。
    board = Image.new('RGB', (452, 328), '#f4f1eb')
    draw = ImageDraw.Draw(board)
    for x, words, frame in ((9, '站姿', standing), (232, '受击', action)):
        draw.rectangle((x, 8, x + 210, 289), fill='#afbdba')
        draw.line((x, 288, x + 210, 288), fill='#869b96')
        stamp(board, frame, (x + 5, 8), 5)
        label(board, (x + 105, 300), words, size=16, anchor='mt')
    return board


def save_motion(frames):
    cards = [compare_card(frames[0], frame) for frame in frames]
    cards[2].save(OUT / '站姿与受击.png')
    # 为动图共用一个精确色表，避免文字或某一帧的肤色因单帧量化而闪烁。
    colors = sorted({color for card in cards for _, color in card.getcolors(card.width * card.height)})
    assert len(colors) <= 256
    table = bytes(v for color in colors for v in color).ljust(768, b'\0')
    lookup = {color: index for index, color in enumerate(colors)}
    indexed = []
    for card in cards:
        pixels = card.load()
        data = bytes(lookup[pixels[x, y]] for y in range(card.height) for x in range(card.width))
        page = Image.frombytes('P', card.size, data)
        page.putpalette(table)
        indexed.append(page)
    path = OUT / '站姿与受击.gif'
    indexed[0].save(path, save_all=True, append_images=indexed[1:], duration=HOLD_MS, loop=0,
                    optimize=False, disposal=1)
    with Image.open(path) as gif:
        assert gif.n_frames == len(frames)
        for row, card in enumerate(cards):
            gif.seek(row)
            assert gif.info['duration'] == HOLD_MS[row]
            assert gif.convert('RGB').tobytes() == card.tobytes(), row


def review(frames, peak):
    board = Image.new('RGB', (1136, 742), '#f4f1eb')
    draw = ImageDraw.Draw(board)
    label(board, (24, 18), '桐间纱路　受击动作', 27, True)
    label(board, (1110, 31), '向右　／　40 × 56 px', 16, anchor='rt')
    draw.line((24, 65, 1111, 65), fill='#c6c4b9')
    for x, name, source in ((24, '服装原设', HERE.parent / 'syaro_body.png'),
                            (174, '用户动作参考', HERE / '动作参考.png')):
        draw.rectangle((x, 84, x + 138, 326), fill='#e7e0d6')
        image = STAND['native'](source)
        ref = image.crop(image.getchannel('A').getbbox())
        ref.thumbnail((130, 233), Image.Resampling.LANCZOS)
        board.paste(ref, (x + (139 - ref.width) // 2, 89 + (233 - ref.height) // 2), ref)
        label(board, (x + 69, 339), name, anchor='mt')
    for j, (name, frame) in enumerate(zip(PHASES, frames, strict=True)):
        x = 329 + j * 198
        draw.rectangle((x, 84, x + 186, 326), fill='#afbdba')
        draw.line((x, 312, x + 186, 312), fill='#869b96')
        stamp(board, frame, (x + 13, 88), 4)
        label(board, (x + 93, 339), name, anchor='mt')
    draw.line((24, 375, 1111, 375), fill='#c6c4b9')
    label(board, (24, 393), '失衡帧分层', 21, True)
    label(board, (1110, 397), '原尺寸', 14, anchor='rt')
    for i, image in enumerate(frames):
        stamp(board, image, (870 + i * 45, 379), 1)
    for j, (name, im) in enumerate(peak.items()):
        x, y = 24 + 138 * (j % 8), 446 + 139 * (j // 8)
        draw.rectangle((x, y, x + 122, y + 113), fill='#c6ceca')
        stamp(board, im, (x + 21, y), 2)
        label(board, (x + 61, y + 118), name.split(' · ')[0], 14, anchor='mt')
    board.save(OUT / '动作与分层对照.png')


def check_art(standing, poses, frames, strip):
    assert strip.size == (40, 224)
    assert frames[0].tobytes() == STAND['native'](STANDING / '桐间纱路.png').tobytes()
    peak = STAND['native'](OUT / f'{NAME}.png')
    assert peak.size == SIZE and peak.tobytes() == frames[2].tobytes()
    assert len({frame.tobytes() for frame in frames}) == len(frames)
    palette = set(INK.values()) | {(0, 0, 0, 0)}
    for row, (pose, frame) in enumerate(zip(poses, frames, strict=True)):
        assert frame.tobytes() == strip.crop((0, 56 * row, 40, 56 * (row + 1))).tobytes()
        assert {color for _, color in frame.getcolors()} <= palette
        assert frame.getbbox()[3] == 56
        assert frame.getpixel((14, 55)) == INK['k']  # 近脚跟固定在定稿的支撑点
        for name in standing:
            if name.startswith(('10 ', '14 ', '15 ')):
                assert pose[name].getchannel('A').histogram()[255] == standing[name].getchannel('A').histogram()[255], name
    # 三帧嘴部的位置随头移动，回读下脸确认眼线以外只有原来的肤色。
    lower_cheeks = ((22, 21, 25, 22), (25, 25, 28, 27), (22, 23, 25, 24))
    for frame, area in zip(frames[1:], lower_cheeks, strict=True):
        assert {color for _, color in frame.crop(area).getcolors()} <= {INK['p'], INK['u']}, area
    far_leg = next(name for name in standing if name.startswith('04 '))
    assert poses[2][far_leg].getbbox()[3] < standing[far_leg].getbbox()[3]
    assert INK['z'] not in {color for _, color in peak.getcolors()}
    assert INK['z'] in {color for _, color in frames[3].getcolors()}


def main(from_layers=False):
    standing = TOOLS['read_ora'](STANDING / '桐间纱路.ora', STANDING / '图层', STANDING / '桐间纱路.png')
    folder = OUT / '图层'
    names = ['13 面部 · 眼神' if name.startswith('13 ') else name for name in standing]
    if not from_layers:
        folder.mkdir(parents=True, exist_ok=True)
        painted = [standing, *(draw_pose(standing, phase) for phase in PHASES[1:])]
        for part, name in zip(standing, names, strict=True):
            TOOLS['atlas']([pose[part] for pose in painted]).save(folder / f'{name}.png')

    sheets = {name: STAND['native'](folder / f'{name}.png') for name in names}
    for name, sheet in sheets.items():
        if sheet.size != (SIZE[0], SIZE[1] * len(PHASES)):
            raise ValueError(f'{name} 的帧条尺寸错误 {sheet.size}')
    poses = []
    for row in range(len(PHASES)):
        box = (0, row * SIZE[1], SIZE[0], (row + 1) * SIZE[1])
        poses.append({name: sheet.crop(box) for name, sheet in sheets.items()})
    frames = [STAND['composite'](pose.values()) for pose in poses]
    metadata = PngInfo()
    metadata.add_text('Facing', 'right')
    metadata.add_text('FootAnchor', '14,55 (pixel coordinates, top-left origin)')
    frames[2].save(OUT / f'{NAME}.png', pnginfo=metadata)
    strip = TOOLS['atlas'](frames)
    strip.save(OUT / f'{STRIP}.png', pnginfo=metadata)
    ora = OUT / f'{STRIP}.ora'
    TOOLS['write_ora'](ora, list(sheets), list(sheets.values()), strip)
    TOOLS['read_ora'](ora, folder, OUT / f'{STRIP}.png')
    check_art(standing, poses, frames, strip)
    save_motion(frames)
    review(frames, poses[2])
    print('站姿同原点、16 个 ORA 图层与独立 PNG、受击单帧、帧序与动图时长已核对。')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--from-layers', action='store_true', help='直接叠合现有图层 PNG，保留手绘修订')
    main(parser.parse_args().from_layers)
