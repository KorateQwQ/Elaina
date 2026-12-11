"""重建伊蕾娜的泳装站姿。附带 --references 侧面.png 正面.png 全身补图.png 时同步导出分层图。"""

import argparse
from io import BytesIO
from pathlib import Path
from runpy import run_path
from xml.etree import ElementTree
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
POSE = HERE.parents[2]
ARMOR = POSE.parents[1] / 'Items/Armors/新版身体'
OUTPUT = HERE.parent / '立绘'
NAME = '伊蕾娜_泳装'
CANVAS = (40, 56)
NN = Image.Resampling.NEAREST
COLORS = {
    'R':'e9adc6', 'r':'d292af', 'o':'a57088',
    'P':'fee9dd', 'u':'f5d0bf', 'p':'ecbca9', 's':'d8a08b', 't':'b86969',
    'E':'302b38', 'I':'675b95', 'L':'a193dd', 'V':'fffaf4',
    'k':'342e39', 'K':'514554', 'q':'6e5b68',
    'z':'9f879e', 'm':'bda9bc', 'n':'d9c8d6', 'w':'eee3e9', 'W':'fff9f4',
}
INK = {symbol: (*bytes.fromhex(value), 255) for symbol,value in COLORS.items()}


def empty():
    return Image.new('RGBA', CANVAS)

def strokes(y, lines, image=None):
    if image is None:
        image = empty()
    for iy, (x, row) in enumerate(lines, y):
        assert 0 <= x <= x + len(row) <= image.width and 0 <= iy < image.height
        for ix, symbol in enumerate(row, x):
            if symbol != '.':
                image.putpixel((ix, iy), INK[symbol])
    return image

def frame(name, col=0):
    with Image.open(ARMOR / name) as source:
        return source.convert('RGBA').crop((col * 40, 0, (col + 1) * 40, 56))

def alpha_stack(images):
    image = empty()
    for layer in images:
        image.alpha_composite(layer)
    return image

# 身体第 00 帧里用于后发的四种灰色，包含头颈交界的暗面。
BACK_HAIR_COLORS = {(*bytes.fromhex(rgb), 255) for rgb in ('808b97', 'a1a9b2', '606a74', '3e4750')}
EYE_TINTS = {(*bytes.fromhex(rgb), 255): INK[key] for rgb, key in (
    ('2d2934', 'E'), ('575aad', 'I'), ('9296fd', 'L'), ('f7f7f2', 'V'),
)}


def hair():
    body = frame('身体部分.png')
    back_hair = empty()
    for y in range(body.height):
        for x in range(body.width):
            color = body.getpixel((x, y))
            if color in BACK_HAIR_COLORS:
                back_hair.putpixel((x, y), color)
    return back_hair


def hair_bows():
    # 两只小结沿后发向画面左下方错开，外缘收在原发束内。
    bows = strokes(23, [(11, 'R.r'), (11, 'roR')])
    return strokes(28, [(9, 'R.r'), (10, 'or')], bows)


def head():
    # 直接使用无帽头的整帧，连同金环下方的束发。眼睛沿用泳装稿的紫色。
    portrait = frame('Elaina2head.png')
    for y in range(portrait.height):
        for x in range(portrait.width):
            color = portrait.getpixel((x, y))
            if color in EYE_TINTS:
                portrait.putpixel((x, y), EYE_TINTS[color])
    return portrait


def shirt_back():
    # 袖山已经滑到肘弯。衬衫后片斜向外飘，两个下角有长短之分。
    return strokes(30, [
        (15,'zmmmmmmmzz'),(14,'mmnnmmmmzzz'),(13,'mnnnmmmmmmzzz'),
        (12,'mnnnmmmmmmzzzzz'),(12,'nnnmmmmmmmzzzzmz'),
        (11,'nnnmmmmmmmzzzmmmmz'),(11,'nnmmmmmmmzzmmmmmmmz'),
        (10,'nnmmmmmmzzmmmmmmmnmz'),(9,'nnmmmmmmzmmmmmmmmmnnm'),
        (8,'wnnmmmmzzmmmmmmmmmmnnmm'),(7,'wwnnmmmmmmnnnnmmmmnnnnm'),
        (6,'wnnmmmmmmnnnnmmm...nnnnm'),(5,'wnnmmmmnnnnwmmm.....nnnm'),
        (4,'wnnmmnnnnnwmmm.......nm'),(5,'mnmmnnnnnwmmm'),
        (6,'nz...nnwmmm'),(11,'nwnmm'),(12,'nmm'),
    ])

def legs():
    # 髋、膝和落脚位置沿用泳装站姿。胫骨前缘平顺，腓肠肌的体积用连续的肤色暗面表现。
    near = strokes(36, [
        (18, 'sspu'), (17, 'sspuu'), (17, 'sppPu'), (17, 'spPPu'), (17, 'sspu'),
        (17, 'ssss'), (17, 'ssss'), (17, 'ssss'), (16, 'uPPP'), (16, 'uPPP'),
        (16, 'pPPP'), (15, 'puPP'), (15, 'puPP'), (15, 'uPP'), (15, 'uPP'),
        (14, 'puP'),  (14, 'uP'),   (14, 'uP'),   (14, 'uPP'), (14, 'uPup'),
    ])
    # 脚背逐行向脚趾放低，足跟至前掌在同一行以肤色连起来。
    far = strokes(36, [
        (21, 'sspp'), (21, 'ssppu'), (21, 'ssppu'), (21, 'ssppu'), (22, 'sspu'),
        (22, 'sss'),  (22, 'ssss'),  (22, 'ssss'),  (22, 'ssPP'), (23, 'uPP'),
        (23, 'uPP'),  (23, 'puP'),   (23, 'puP'),   (23, 'uPP'),  (23, 'uPP'),
        (24, 'uP'),   (24, 'uP'),    (24, 'uPP'),   (24, 'uPPu'), (24, 'uPPup'),
    ])
    return near, far


def garter():
    return strokes(44, [(16, 'nWWn'), (16, 'KkkK'), (16, 'nwwn')])


def arm(near):
    if near:
        base = strokes(25, [(16,'uP'),(15,'uPP'),(15,'pPP'),(14,'uPPp'),
                           (14,'uPP'),(14,'pPP'),(13,'uPP'),(13,'pPP'),
                           (13,'pPu'),(12,'uPP'),(12,'uP'),(12,'uP'),(12,'sp')])
    else:
        base = strokes(25, [(23,'pu'),(23,'upu'),(24,'pu'),(24,'pu'),
                           (24,'puu'),(25,'pu'),(25,'pu'),(25,'puu'),
                           (26,'pu'),(26,'pu'),(26,'puu'),(27,'pu'),
                           (27,'pu'),(27,'su')])
    hand = frame('Elaina2body.png', 2 if near else 8)
    for y in range(37,41):
        for x in range(40):
            color = hand.getpixel((x,y))
            if color[:3] in ((254,233,221), (216,160,139)) and color[3]:
                base.putpixel((x,y),color)
    return base

def sleeve(near):
    if near:
        return strokes(30, [(14,'mnw'),(13,'nwWWn'),(12,'nWWWn'),
                            (12,'mnwmz'),(11,'wWWwn'),(10,'nwWWm'),
                            (10,'mnWWn'),(13,'wn')])
    return strokes(30, [(24,'mnw'),(24,'mwwn'),(25,'nww'),(25,'wnww'),
                        (25,'mwnnw'),(25,'nnwwn'),(26,'mwwwn'),
                        (26,'mnww'),(26,'mn')])

def bodice():
    return strokes(23, [(19,'sttspps'),(17,'ppsttsuup'),(16,'uPuuusuuup'),
                       (16,'uPPPPuuPPu'),(16,'uPPPPPPPPu'),(16,'uPPPPPPPPu'),
                       (16,'pPPPPPPPPPu'),(16,'puPPPPPPPPu'),(16,'suuPPPPPPPP'),
                       (17,'spppppppu'),(17,'sppppuuP'),(18,'puuPPPP'),(18,'uPPPPpP'),
                       (17,'uPPPPPuu'),(17,'puuPPPPPu'),(16,'ppuPPPPPPu'),(17,'ppuuuuuup')])

def swim_top_layers():
    # 手改稿两根短缎带的末端。两侧的白布均从缎带内缘接入领口。
    near_x, far_x, tip_y = 18, 24, 26
    straps = strokes(tip_y - 1, [(near_x - 1, 'K'), (near_x, 'K')])
    strokes(tip_y - 1, [(far_x, 'K'), (far_x, 'k')], straps)

    flounce = strokes(28, [
        (16, 'nW.Www.mnW'), (16, 'nWWWWWwWWwn'), (16, 'nWWWwnWWwnw'),
        (16, 'mwnWwnWWWnm'), (16, 'KkKnwnKkwnK'), (19, 'KkK..Kk'),
    ])
    strokes(tip_y, [(near_x + 1, 'w'), (near_x + 1, 'W')], flounce)
    strokes(tip_y, [(far_x - 1, 'n'), (far_x - 1, 'w.w')], flounce)
    return flounce, straps


def swimskirt():
    return strokes(36, [(17,'nw.....m'),(17,'nwwwWnnww'),(16,'nWWWWwwWWWw'),
                        (15,'nWWWwnWwWWwn'),(15,'KwnnKwnWmwwmK'),
                        (15,'kKKkKkKwnKKkk'),(16,'......Kk')])

def placket():
    return strokes(31, [(15,'nw'),(15,'nw'),(15,'mw'),(15,'nw'),
                        (14,'mnw'),(14,'nw'),(13,'mnw'),(13,'nw'),
                        (12,'mnw'),(11,'mnw'),(10,'mnw'),(9,'mnw'),
                        (8,'nnw'),(7,'nw'),(7,'n')])

def get_layers():
    near,far = legs()
    flounce, straps = swim_top_layers()
    return {
        '01 后发 · 披散长发': hair(),
        '01a 发饰 · 粉色蝴蝶结': hair_bows(),
        '02 罩衫 · 后摆': shirt_back(),
        '03 远腿 · 裸足': far,
        '04 近腿 · 裸足': near,
        '05 腿饰 · 黑带白褶': garter(),
        '06 远臂 · 肩臂与手': arm(False),
        '07 罩衫 · 远袖': sleeve(False),
        '08 身体 · 颈肩与腰腹': bodice(),
        '09 泳装 · 荷叶裙边': swimskirt(),
        '10 泳装 · 荷叶上衣': flounce,
        '11 罩衫 · 近侧衣襟': placket(),
        '12 近臂 · 肩臂与手': arm(True),
        '12a 泳装 · 黑色肩带': straps,
        '13 罩衫 · 近袖': sleeve(True),
        '14 头部 · 眉眼与前发': head(),
    }


def read_rgba(path):
    with Image.open(path) as image:
        return image.convert('RGBA')


def export_sprite(layers, full):
    layer_dir = OUTPUT / '图层'
    layer_dir.mkdir(parents=True, exist_ok=True)
    for name, layer in layers.items():
        layer.save(layer_dir / f'{name}.png')
    full.save(OUTPUT / f'{NAME}.png')
    full.resize((400, 560), NN).save(OUTPUT / f'{NAME}_10倍预览.png')
    write_ora = run_path(str(POSE / '跑步研究/爱丽丝五帧审稿/build.py'))['ora']
    write_ora(OUTPUT / f'{NAME}.ora', list(layers), list(layers.values()), full)


def verify(layers, full):
    merged = read_rgba(OUTPUT / f'{NAME}.png')
    assert merged.size == CANVAS and merged.tobytes() == full.tobytes()
    assert set(merged.getchannel('A').getextrema()) == {0, 255}
    assert all(level in (0, 255) for count, level in merged.getchannel('A').getcolors())
    assert merged.getbbox()[1::2] == (7, 56)
    preview = read_rgba(OUTPUT / f'{NAME}_10倍预览.png')
    assert preview.tobytes() == merged.resize((400, 560), NN).tobytes()
    paths = sorted((OUTPUT / '图层').glob('*.png'))
    assert [path.stem for path in paths] == list(layers)
    disk_layers = [read_rgba(path) for path in paths]
    assert alpha_stack(disk_layers).tobytes() == merged.tobytes()
    with ZipFile(OUTPUT / f'{NAME}.ora') as archive:
        stack = ElementTree.fromstring(archive.read('stack.xml')).findall('stack/layer')[::-1]
        assert [node.get('name') for node in stack] == list(layers)
        for node, layer in zip(stack, disk_layers):
            assert layer.size == CANVAS
            assert read_rgba(BytesIO(archive.read(node.attrib['src']))).tobytes() == layer.tobytes()
        assert read_rgba(BytesIO(archive.read('mergedimage.png'))).tobytes() == merged.tobytes()

    # 露肩后，颈部和金环之间应完整遮住背景，两枚肩头落点也须在合成图上可见。
    assert merged.getchannel('A').crop((17, 23, 26, 26)).getextrema() == (255, 255)
    straps = layers['12a 泳装 · 黑色肩带']
    assert straps.getchannel('A').histogram()[255] == 4
    for pos, tone in (((17, 25), 'K'), ((18, 26), 'K'), ((24, 25), 'K'), ((24, 26), 'k')):
        assert merged.getpixel(pos) == straps.getpixel(pos) == INK[tone]

    original_head = frame('Elaina2head.png')
    portrait = layers['14 头部 · 眉眼与前发']
    bows = layers['01a 发饰 · 粉色蝴蝶结']
    back_hair = layers['01 后发 · 披散长发']
    for y in range(original_head.height):
        for x in range(original_head.width):
            pos = (x, y)
            original = original_head.getpixel(pos)
            assert portrait.getpixel(pos) == EYE_TINTS.get(original, original)
            bow = bows.getpixel(pos)
            if bow[3]:
                assert back_hair.getpixel(pos)[3] == 255 and merged.getpixel(pos) == bow
    for pos in ((26, 24), (26, 25)):
        assert merged.getpixel(pos) == original_head.getpixel(pos)

    # 核对原站姿两脚的接地范围，防止脚底的透明断口把足跟分成独立一格。
    for leg_name, left, right in (('04 近腿 · 裸足', 14, 17), ('03 远腿 · 裸足', 24, 28)):
        sole = layers[leg_name].getchannel('A').crop((0, 55, 40, 56))
        assert sole.getbbox() == (left, 0, right + 1, 1)
        assert sole.crop((left, 0, right + 1, 1)).getextrema() == (255, 255)

    # 原帧两只手的五格掌面都保留，合成时近手五格和远手四格可见。
    original_pose = read_rgba(POSE / '图解/伊蕾娜无帽站姿.png')
    for index, name, expected_visible in ((2, '12 近臂 · 肩臂与手', 5), (8, '06 远臂 · 肩臂与手', 4)):
        original_arm = frame('Elaina2body.png', index)
        palm = [(x, y) for x in range(40) for y in range(37, 41)
                if original_arm.getpixel((x, y)) in (INK['P'], INK['s'])]
        assert len(palm) == 5
        visible = 0
        for pos in palm:
            color = original_arm.getpixel(pos)
            assert layers[name].getpixel(pos) == color
            assert (merged.getpixel(pos) == color) == (original_pose.getpixel(pos) == color)
            visible += merged.getpixel(pos) == color
        assert visible == expected_visible


def study_sheet(layers, full, references):
    board = Image.new('RGB', (1400, 1040), '#f5f0ec')
    draw = ImageDraw.Draw(board)
    ink, muted, rule = '#362f3d', '#746776', '#cfc3cb'
    panel, tile = '#433e50', '#504b5e'
    fonts = Path('C:/Windows/Fonts')
    title_font = ImageFont.truetype(str(fonts / 'NotoSerifSC-VF.ttf'), 48)
    title_font.set_variation_by_axes([600])
    label_font = ImageFont.truetype(str(fonts / 'msyhbd.ttc'), 20)
    body_font = ImageFont.truetype(str(fonts / 'msyh.ttc'), 17)
    small_font = ImageFont.truetype(str(fonts / 'msyh.ttc'), 15)
    numerals = ImageFont.truetype(str(fonts / 'consola.ttf'), 16)

    def text(xy, value, font=body_font, fill=ink, anchor='lm'):
        draw.text(xy, value, font=font, fill=fill, anchor=anchor)

    def centered(photo, x, y):
        board.paste(photo, (round(x - photo.width / 2), round(y - photo.height / 2)), photo)

    def reference_photo(path, box, silhouette=False):
        photo = read_rgba(path)
        if silhouette:
            mask = photo.getchannel('A').point(lambda a: 255 if a > 12 else 0)
            x0, y0, x1, y1 = mask.getbbox()
            photo = photo.crop((max(0, x0 - 8), max(0, y0 - 8),
                                min(photo.width, x1 + 8), min(photo.height, y1 + 8)))
        left, top, right, bottom = box
        photo.thumbnail((right - left, bottom - top), Image.Resampling.LANCZOS)
        centered(photo, (left + right) / 2, (top + bottom) / 2)

    text((48, 66), '伊蕾娜 · 泳装站姿', title_font)
    text((1352, 69), f'向右站姿   /   40 × 56 px   /   {len(layers)} 层', body_font, muted, 'rm')
    draw.line((48, 112, 1352, 112), fill=rule)
    text((48, 144), '像素立绘', label_font)
    text((576, 144), '泳装与发型参考', label_font)
    text((1016, 144), '全身补图', label_font)
    text((1352, 145), 'AI 生成', small_font, muted, 'rm')

    draw.rectangle((48, 170, 551, 627), fill=panel)
    for factor, origin in [(8, (109, 172)), (1, (438, 564))]:
        image = full.resize((40 * factor, 56 * factor), NN)
        board.paste(image, origin, image)
    text((68, 601), '8×', numerals, '#ded4e1')
    text((459, 545), '1×', numerals, '#ded4e1', 'mm')

    draw.rectangle((576, 170, 991, 627), fill='#e9dee2')
    reference_photo(references[0], (586, 182, 780, 581))
    reference_photo(references[1], (789, 180, 980, 378))
    reference_photo(HERE / '发型参考.png', (789, 409, 980, 577))
    text((683, 600), '侧面与罩衫', small_font, muted, 'mm')
    text((884, 390), '正面褶边', small_font, muted, 'mm')
    text((884, 600), '发环与蝴蝶结', small_font, muted, 'mm')
    draw.rectangle((1016, 170, 1352, 627), fill='#ddd3df')
    reference_photo(references[2], (1027, 177, 1341, 620), silhouette=True)

    draw.line((48, 659, 1352, 659), fill=rule)
    text((48, 689), '独立图层', label_font)
    text((1352, 690), '依编号从后向前叠合', small_font, muted, 'rm')
    labels = ['常服后发', '粉色蝴蝶结', '罩衫后摆', '远腿与裸足', '近腿与裸足', '黑带白褶腿饰', '远臂与手',
              '罩衫远袖', '颈肩与腰腹', '荷叶裙边', '荷叶上衣', '近侧衣襟', '近臂与手', '黑色肩带', '罩衫近袖', '眉眼与前发']
    for index, ((name, image), caption) in enumerate(zip(layers.items(), labels, strict=True)):
        x = 48 + index % 8 * 165
        y = 715 + index // 8 * 148
        draw.rectangle((x, y, x + 149, y + 104), fill=tile)
        crop = image.crop(image.getbbox())
        factor = min(5, 137 // crop.width, 91 // crop.height)
        enlarged = crop.resize((crop.width * factor, crop.height * factor), NN)
        centered(enlarged, x + 75, y + 52)
        text((x + 1, y + 125), name.split()[0], numerals, muted)
        text((x + 35, y + 125), caption, small_font)
    board.save(OUTPUT / f'{NAME}_分层图.png', optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--references', nargs=3, type=Path, metavar=('侧面', '正面', '全身'))
    args = parser.parse_args()
    layers = get_layers()
    full = alpha_stack(layers.values())
    export_sprite(layers, full)
    verify(layers, full)
    if args.references:
        study_sheet(layers, full, args.references)
    print(f'{CANVAS[0]} × {CANVAS[1]}，{len(layers)} 个透明图层。PNG、ORA 和 10 倍预览均已通过逐像素校验。')


if __name__ == '__main__':
    main()
