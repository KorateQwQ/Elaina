"""桐间纱路的空中坠落、屈膝触地与侧卧定格，每帧共用 56×40 的原点。"""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1]
AIR = CHARACTER / '坠落动作'
STAND = CHARACTER / '立绘'
OUT = CHARACTER / '坠地死亡'
SINGLE = '桐间纱路_坠地死亡'
FINAL = '桐间纱路_坠地死亡_末帧'
POLISHED_HEAD = '桐间纱路_末帧_头发与表情_精修'
STRIP = '桐间纱路_坠落与着地'
SIZE = (56, 40)
OCCLUDED_ON_GROUND = (1, 3)  # 远耳在头后，落下的远臂在躯干后。
ART = run_path(str(HERE.parent / 'build.py'))
TOOLS = run_path(str(CHARACTER.parents[1] / '跑步研究/桐间纱路/run.py'))
settled_pose = run_path(str(HERE / 'settle.py'))['settled_pose']


def paint(top, rows):
    return ART['paint'](top, rows, Image.new('RGBA', SIZE))


def resting_part(image, torso=False):
    # 后脑侧转，胸身向近肩滚落一格，衬衫、马甲和领结共用同一个变换。
    result = Image.new('RGBA', SIZE)
    for y in range(image.height):
        for x in range(image.width):
            color = image.getpixel((x, y))
            if not color[3]:
                continue
            if torso:
                dest = y - 2, 52 - x + int(y >= 31)
            else:
                dest = y - 3, 49 - x + round((21 - y) / 8)
            assert 0 <= dest[0] < SIZE[0] and 0 <= dest[1] < SIZE[1], dest
            result.putpixel(dest, color)
    return result


def closed_face(face):
    # 收起睁眼的虹膜和受惊时挤紧的折角，近眼较长，远眼的端点收在刘海下方。
    cheek = face.copy()
    ART['paint'](19, [(18, 'uuppuupu'), (18, 'pppppppp'), (18, 'pppppppu')], cheek)
    ART['paint'](20, [(18, 'l.....el'), (19, 'ee')], cheek)
    return resting_part(cheek)


def ground_pose(standing, air):
    parts = {i: Image.new('RGBA', SIZE) for i in OCCLUDED_ON_GROUND}
    parts.update({i: resting_part(standing[i], torso=True) for i in (6, 10, 11)})
    parts[13] = closed_face(standing[13])
    parts[14] = resting_part(standing[14])
    parts[15] = resting_part(standing[15])

    parts[2] = paint(21, [(14, 'dd'), (11, 'ddddddd'), (9, 'dddddddddd'),
                          (8, 'dddddddddddddd'), (7, 'cddddddddddddddd'),
                          (7, 'cdddddddddddddddc'), (6, 'cddddddddddddddddc'),
                          (6, 'cdddddddddddddddddc'), (6, 'cdddddddddddddddddd'),
                          (6, 'cddddddddddddddddddc'), (5, 'cdddddddddddddddddddd'),
                          (5, 'cdddddddddddddddddddc'), (5, 'cddddddddddddddddddddc'),
                          (5, 'cddddddddddddddddddddc'), (4, 'cdddddddddddcddddddddc'),
                          (3, 'cddddddddddccdddddddc'), (3, 'ccdddddgddddccddddddccb'),
                          (4, 'ccdddggddddddcccccdddc'), (5, 'cccddddccc..ccccc')])
    # 近耳从可见的发箍向左下垂，宽端摊平。整片共用白色受光面。
    parts[16] = paint(35, [(10, 'on'), (8, 'www'), (6, 'wwww'),
                           (2, 'owwwww'), (1, 'owwww')])

    parts[12] = paint(31, [(22, 'ow'), (21, 'owww'), (21, 'nowww'), (22, 'nowo'),
                           (23, 'suup'), (23, 'upppu'), (24, 'suppupppwo'),
                           (25, 'supppppoqx'), (27, 'uuuuuxqk')])
    # 近掌取空中稿的五格掌面，摊在腕饰外侧。
    near_hand = air[12].crop((24, 35, 27, 37)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    parts[12].alpha_composite(near_hand, (35, 38))

    # 后腿横卧。袜口、脚踝和侧放的鞋都顺着小腿，脚跟比前鞋稍远。
    parts[4] = paint(31, [(52, 'yx'), (33, 'sssuuppppuuuwwwo..xxyq'),
                          (33, 'ssssuuuppppuowwwqowyyx'), (33, 'sssssuuuuppuoooowqwxxq'),
                          (33, 'sssssssuuuuunoonowxxq'), (34, 'ssssssss.......kkkq')])
    # 前膝仍在 (41,27)，鞋跟落在 (41,39)。膝头留亮面，内膝收影，小腿在踝上收窄。
    parts[5] = paint(27, [(41, 'up'), (40, 'uppu'), (39, 'uppppu'), (38, 'suppppu'),
                          (37, 'ssuppuow'), (36, 'ssupps.oww'), (35, 'ssupp..owww'),
                          (34, 'sssup...oww'), (34, 'sss.....qxq'), (35, 'ss.....qow'),
                          (42, 'qowx'), (41, 'qxyyyx'), (41, 'kkqqx')])

    # 裙腰仍包住髋部。黑布在近侧堆起，侧缝压在腿旁，白色衬边分段从几道宽褶下露出。
    parts[7] = paint(26, [(32, 'noo'), (31, 'nowww'), (30, 'nowwwwo'), (30, 'oowwwwwo'),
                          (29, 'noowwwwwww'), (29, 'oowwwwwwwww'), (29, 'owwwwwwwwwwo'),
                          (29, 'owwwwwwwwwwon'), (29, 'nowwwwwwwwwwon'), (28, 'nowwwwwwwwwwon'),
                          (28, 'noowwwwwwwwwwoo'), (28, 'noowwwwoowwwwon'),
                          (29, 'nooowon.oowwon'), (31, 'noo.....noo')])
    parts[8] = paint(26, [(32, 'qxq'), (31, 'qxyxq'), (30, 'qxxyyq'), (30, 'qxxxyyxq'),
                          (29, 'qxyxxxyyxq'), (29, 'qxxyxxxyyxq'), (29, 'qxyyxxxqxyyx'),
                          (29, 'qxyyyxxqxxxyq'), (29, 'qxyyyxxqqxxyxq'), (28, 'qxxxyyxxqxxxyq'),
                          (28, 'qxyyyxxxqxxyyyq'), (29, 'qxyyxq..qxyyxq'), (30, 'qxxq.....qxxq')])
    parts[9] = paint(27, [(32, 'ow'), (31, 'nowwo'), (30, 'nowwwo'), (30, 'oowwfwo'),
                          (30, 'owwwffwo'), (30, 'owwwffwwo'), (30, 'nowwwwwwon'),
                          (30, 'noowwwwon'), (31, 'noowwwon'), (32, 'owonwo'), (33, 'on..o')])
    return parts


def append_frame(strip, frame):
    assert strip.width == SIZE[0] and frame.size == SIZE
    combined = Image.new('RGBA', (strip.width, strip.height + frame.height))
    combined.paste(strip, (0, 0))
    combined.paste(frame, (0, strip.height))
    return combined


def review(air, impact, final):
    scale = 5
    width, height = (value * scale for value in SIZE)
    drop = 12 * scale
    floor = drop + height
    panels = []
    for frame, y in ((air, 0), (impact, drop), (final, drop)):
        panel = Image.new('RGB', (width, floor + 2), '#adbdba')
        sprite = frame.resize((width, height), Image.Resampling.NEAREST)
        panel.paste(sprite, (0, y), sprite)
        ImageDraw.Draw(panel).line((0, floor, width - 1, floor), fill='#798e87')
        panels.append(panel)

    gap = 14
    board = Image.new('RGB', (width * 3 + gap * 4, floor + 55), '#f3f0e9')
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype('msyh.ttc', 17)
    for index, (panel, title) in enumerate(zip(panels, ('空中坠落', '屈膝触地', '侧卧定格'), strict=True)):
        x = gap + index * (width + gap)
        board.paste(panel, (x, 10))
        draw.text((x + width // 2, floor + 25), title, font=font, fill='#374643', anchor='mt')
    board.save(OUT / '坠落与着地对照.png')
    # 审稿动画只播一次，播放器停在侧卧末帧。
    panels[0].save(OUT / '坠落与着地.gif', save_all=True, append_images=panels[1:],
                   duration=[180, 120, 1200], disposal=1)


def main(from_layers):
    air = TOOLS['read_ora'](AIR / '桐间纱路_坠落.ora', AIR / '图层', AIR / '桐间纱路_坠落.png')
    folder = OUT / '图层'
    width, height = SIZE
    impact_box = (0, height, width, 2 * height)
    final_box = (0, 2 * height, width, 3 * height)
    if from_layers:
        sheets = [ART['native'](folder / f'{name}.png') for name in air]
    else:
        standing = TOOLS['read_ora'](STAND / '桐间纱路.ora', STAND / '图层', STAND / '桐间纱路.png')
        impact = ground_pose({int(n[:2]): im for n, im in standing.items()}, {int(n[:2]): im for n, im in air.items()})
        sheets = [append_frame(layer, impact[int(name[:2])]) for name, layer in air.items()]

    # 已有的两格分层原稿可以原位续画；美术手修过的三格分层稿则直接导出。
    sizes = {sheet.size for sheet in sheets}
    append_final = sizes == {(width, 2 * height)}
    if append_final:
        impact = {int(n[:2]): sheet.crop(impact_box) for n, sheet in zip(air, sheets, strict=True)}
        final = settled_pose(impact, paint)
        sheets = [append_frame(sheet, final[int(n[:2])]) for n, sheet in zip(air, sheets, strict=True)]
    else:
        assert sizes == {(width, 3 * height)}, f'分层帧数或尺寸不一致 {sizes}'

    strip = Image.new('RGBA', (width, 3 * height))
    head = Image.new('RGBA', SIZE)
    for (name, source), sheet in zip(air.items(), sheets, strict=True):
        assert sheet.crop((0, 0, width, height)).tobytes() == source.tobytes(), name
        assert bool(sheet.crop(impact_box).getbbox()) == (int(name[:2]) not in OCCLUDED_ON_GROUND), name
        final_layer = sheet.crop(final_box)
        index = int(name[:2])
        assert bool(final_layer.getbbox()) == (index != 1), name
        if index in (1, 2, 13, 14, 15, 16):
            head.alpha_composite(final_layer)
        strip.alpha_composite(sheet)
    impact = strip.crop(impact_box)
    final = strip.crop(final_box)
    assert impact.getbbox()[3] == final.getbbox()[3] == height, '两格地面姿势须共用底线'

    if append_final:
        folder.mkdir(parents=True, exist_ok=True)
        for name, sheet in zip(air, sheets, strict=True):
            sheet.save(folder / f'{name}.png')
    impact.save(OUT / f'{SINGLE}.png')
    final.save(OUT / f'{FINAL}.png')
    head.save(OUT / f'{POLISHED_HEAD}.png')
    strip.save(OUT / f'{STRIP}.png')
    TOOLS['write_ora'](OUT / f'{STRIP}.ora', list(air), sheets, strip)
    TOOLS['read_ora'](OUT / f'{STRIP}.ora', folder, OUT / f'{STRIP}.png')
    review(strip.crop((0, 0, width, height)), impact, final)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--from-layers', action='store_true', help='从已编辑的图层导出')
    main(parser.parse_args().from_layers)
