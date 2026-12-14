"""用泳装站姿分层稿与伊蕾娜的装备帧制作向右空手跑步。"""

from io import BytesIO
from math import sin, tau
from pathlib import Path
from runpy import run_path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1] / '最终成品/伊蕾娜（泳装）'
STANDING = CHARACTER / '立绘'
OUT = CHARACTER / '跑步'
NAME = '伊蕾娜_泳装'
SLOTS = (7, 8, 9, 10, 11, 12, 13, 14, 9, 10, 11, 12, 13)
FRAME_MS = 90

portrait = run_path(str(CHARACTER / '制作/build.py'))
SIZE, INK = portrait['CANVAS'], portrait['INK']
empty, paint, read = portrait['empty'], portrait['strokes'], portrait['read_rgba']
over = portrait['alpha_stack']
study = run_path(str(HERE.parent / '爱丽丝五帧审稿/build.py'))
frame, atlas, bend, write_ora = (study[key] for key in ('frame', 'atlas', 'bend', 'ora'))
ARMOR, ARMS = study['SRC'], study['ARM']
NN = Image.Resampling.NEAREST


def master():
    with ZipFile(STANDING / f'{NAME}.ora') as archive:
        root = ET.fromstring(archive.read('stack.xml'))
        layers = {}
        for node in reversed(root.findall('stack/layer')):
            name = node.attrib['name']
            layer = read(BytesIO(archive.read(node.attrib['src'])))
            assert node.get('x') == node.get('y') == '0' and layer.size == SIZE, name
            assert node.get('visibility') == 'visible' and node.get('opacity') == '1.0', name
            assert layer.tobytes() == read(STANDING / '图层' / f'{name}.png').tobytes(), name
            layers[name] = layer
        assert over(layers.values()).tobytes() == read(STANDING / f'{NAME}.png').tobytes()
        assert over(layers.values()).tobytes() == read(BytesIO(archive.read('mergedimage.png'))).tobytes()
    return layers


def row_span(image, y):
    left, _, right, _ = image.crop((0, y, image.width, y + 1)).getbbox()
    return left, right


def head_layers(row, still):
    # 跑步原画已经分别画了贴脸卷、金环发束和后发的摆动。染眼沿用站姿调色。
    head = frame(ARMOR / 'Elaina2head.png', row)
    bob = head.getbbox()[1] - still['14'].getbbox()[1]
    body = frame(ARMOR / '身体部分.png', row)
    hair = empty()
    for y in range(SIZE[1]):
        for x in range(SIZE[0]):
            colour = head.getpixel((x, y))
            if colour in portrait['EYE_TINTS']:
                head.putpixel((x, y), portrait['EYE_TINTS'][colour])
            colour = body.getpixel((x, y))
            if colour in portrait['BACK_HAIR_COLORS']:
                hair.putpixel((x, y), colour)
    bows = empty()
    # 每只蝴蝶结保持两行结翼，分别跟住这一帧对应高度的发束外缘。
    for y in (23, 28):
        dx = row_span(hair, y + bob)[0] - row_span(still['01'], y)[0]
        bows.paste(still['01a'].crop((0, y, SIZE[0], y + 2)), (dx, y + bob))
    return head, hair, bows, bob


# 短荷叶边的前后角贴近髋部，跟随本帧步态。
FRILL_ENDS = {
    7: ((-2, -1), (0, -1)), 8: ((-1, -1), (1, 0)), 9: ((-1, 0), (1, -1)),
    10: ((-2, -1), (1, -1)), 11: ((-3, -2), (0, -1)), 12: ((-3, -2), (-1, -1)),
    13: ((-2, -2), (0, -1)), 14: ((-1, -1), (1, 0)),
}


def flowing(layer, root_y, tip_y, across, dx, bob, trailing, leading):
    result = empty()
    for x in range(SIZE[0]):
        mix = min(1, max(0, (x - dx - across[0]) / (across[1] - across[0])))
        drift, lift = (a + (b - a) * mix for a, b in zip(trailing, leading))
        for y in range(root_y + bob, SIZE[1]):
            along = min(1, (y - bob - root_y) / (tip_y + lift - root_y))
            sx, sy = round(x - dx - drift * along), round(y - bob - lift * along)
            if 0 <= sx < SIZE[0] and 0 <= sy < SIZE[1]:
                result.putpixel((x, y), layer.getpixel((sx, sy)))
    return result


def coat_patterns(still):
    # 袖根沿用站姿。后片在腰下积出一兜布，向后翻卷的小角露出灰紫色里侧。
    back = empty()
    back.paste(still['02'].crop((0, 30, SIZE[0], 34)), (2, 30))
    paint(34, [
        (15, 'nnnmmmmmmzzzzmz'), (14, 'nnwnmmmmzzzmmmmz'),
        (14, 'nwwnmmmzzmmmmmmz'), (13, 'nwwnnmmzmmmmmmnnmz'),
        (13, 'nwwnnmmmmmmmnnnnmz'), (12, 'nnwwnmmmmnnnnwwnnm'),
        (11, 'nnwwnmmmnnwwwwnmmmn'), (10, 'nnwwnnmnnwwwnmmm..nm'),
        (8, 'mnnwwwnnnwwnnmmmm...nm'),
        (5, 'nnmnnnwwwwwnnnmmm'), (5, 'nmzmmnnnwwnnmmm'),
        (5, 'mmzzmmnnnnnmm'), (6, 'nmmmmnnnnmm'), (8, 'mnnnnmm'),
    ], back)
    facing = empty()
    facing.paste(still['11'].crop((0, 31, SIZE[0], 35)), (2, 31))
    paint(35, [(16, 'mnw'), (16, 'nw'), (15, 'mnw'), (15, 'nw'),
               (15, 'nw'), (14, 'nw'), (13, 'mnw'), (12, 'nw'),
               (10, 'nnw'), (9, 'mn'), (8, 'm')], facing)
    return back, facing


def running_coat(patterns, slot, bob):
    # 一个循环两次落脚。腰侧起伏先到布腹，再到翻折处，最后才带起自由角。
    phase = 2 * tau * (slot - 3) / len(SLOTS)
    belly, fold, corner = sin(phase + .75), sin(phase - .2), sin(phase - 1.25)
    # 各纵截面的原 x、落点 x、上缘和下缘的纵向位移。卷起时两缘靠近，露出的里侧变窄。
    sections = (
        (4, 4 - 1.5 * fold - .35 * corner, -2.8 * corner, -3.3 * corner),
        (9, 9 - 1.2 * fold, -1.5 * fold, -2.5 * fold),
        (13, 13 - .8 * belly, -.7 * belly, -1.9 * belly),
        (16, 16, bob, bob - .8 * belly), (19, 19, bob, bob), (39, 39, bob, bob),
    )
    interpolate = study['interpolate']
    source_x = [(moved, x) for x, moved, _, _ in sections]
    upper = [(x, top) for x, _, top, _ in sections]
    lower = [(x, bottom) for x, _, _, bottom in sections]
    back, facing = empty(), empty()
    for x in range(round(source_x[0][0]), SIZE[0]):
        sx = interpolate(x, source_x)
        top, bottom = interpolate(sx, upper), interpolate(sx, lower)
        cuts = ((30 + bob, 30), (37 + top, 37), (46 + bottom, 46), (55 + bottom, 55))
        for y in range(30 + bob, SIZE[1]):
            src = (round(sx), round(interpolate(y, cuts)))
            back.putpixel((x, y), patterns[0].getpixel(src))
            facing.putpixel((x, y), patterns[1].getpixel(src))
    return back, facing


# 足部画稿以踝为原点。P 为向光的脚背，u、p 留给跟底和趾腹。
SWING_FOOT = ((0, 'PPP'), (0, 'PP'), (0, 'uPPP'), (1, 'puP'))
HEEL_FOOT = ((0, 'PP'), (0, 'PP..PP'), (0, 'PPPPPP'), (1, 'uPPP'), (2, 'pu'))
PUSH_FOOT = ((1, 'PPP'), (0, 'PPP'), (0, 'uPPP'), (1, 'PPPP'), (2, 'puP'))

# 各姿势按同相位的原画定位。从髋往下，每行两个 x 都包含在轮廓内，随后接踝和脚掌。
FORWARD_STRIDE = (((23,26),(24,28),(24,29),(25,29),(25,29),(25,30),(25,30),
                   (26,30),(26,30),(28,30),(28,30),(29,30),(29,31),(29,31)), 30, HEEL_FOOT)
TRAILING_SHIN = ((19,23),(19,23),(19,23),(18,23),(17,22),(16,21),(16,20),(15,18),(15,17),(14,16))
LEGS = {
    # 07 右侧胫骨微向前倾，从膝下到踝连续收窄。
    7: ((((22,25),(23,27),(24,28),(24,28),(25,29),(25,29),(25,30),
          (26,30),(26,30),(27,30),(27,30),(28,30),(28,30),(28,30)), 28,
         ((0,'PPP'),(0,'PPPP'),(0,'uPPPP'),(1,'puP'))),
        (((19,22),(19,23),(18,23)) + TRAILING_SHIN, 13, SWING_FOOT)),
    8: (FORWARD_STRIDE,
        (((20,23),(20,24),(19,24),(20,24),(20,24),(20,23),(19,23),
          (18,23),(17,22),(17,21),(16,19),(16,18),(15,17)), 14, SWING_FOOT)),
    # 09 画面右脚承重，胫骨落到足跟上。左脚回摆时跟先转，趾腹斜向下。
    9: ((((23,26),(23,28),(24,28),(24,28),(24,28),(24,28),(24,28),
          (24,27),(24,27),(24,26),(24,26),(23,26),(23,25),(23,25),(23,25)), 23,
         ((0,'PPP'),(-1,'PPPPP'),(-1,'uPPPPP'),(0,'ppuPP'))),
        (((20,23),(20,24),(19,24),(20,24),(20,24),(20,24),(20,24),
          (19,23),(18,22),(17,21),(17,20),(16,19)), 15,
         ((0,'PPPP'),(-1,'uPPP'),(0,'pPPP'),(2,'puP')))),
    10: ((((23,26),(23,28),(24,29),(24,28),(25,29),(25,29),(25,29),(25,28),
           (24,27),(24,27),(23,25),(23,25),(22,24),(22,23),(21,23)), 19, PUSH_FOOT),
         (((20,23),(20,24),(20,25),(20,24),(21,25),(21,24),(22,25),
           (21,24),(20,23),(21,23),(20,22),(19,21),(19,20)), 18,
          ((0,'PPP'),(0,'uPPP'),(1,'PPPP'),(2,'puP')))),
    11: ((((22,25),(22,27),(23,28),(23,27),(24,28),(24,28),(23,28),
           (21,26),(20,23),(20,23),(19,22),(19,21),(18,20)), 17, SWING_FOOT),
         (((19,22),(20,24),(19,24),(20,24),(20,24),(21,24),(21,24),
           (23,26),(23,26),(24,26),(24,26),(25,26),(25,27),(25,27)), 26, HEEL_FOOT)),
    # 12 收腿，右大腿连续几行共享外缘，小腿斜向支撑腿后侧。
    12: ((((22,25),(22,27),(23,27),(23,27),(24,28),(24,28),(24,28),
           (23,28),(23,27),(23,26),(22,25)), 21,
          ((0,'PPP'),(0,'PP'),(0,'uPP'),(1,'puP'))),
         (((19,22),(19,23),(19,24),(19,23),(20,24),(20,23),(20,23),
           (19,22),(19,22),(20,22),(20,21),(20,21),(19,21),(19,21),(19,20)), 19,
          ((0,'PP'),(0,'PPP'),(0,'PPPP'),(0,'ppuPP')))),
    # 13 屈膝的两条边一起向前再折回。踝在膝后，抬脚趾尖对齐原靴的末行。
    13: ((((22,25),(23,27),(23,27),(24,28),(24,28),(25,29),(26,29),(26,29),
           (25,28),(24,28),(24,27),(23,26)), 22,
          ((1,'PPP'),(0,'PPP'),(1,'uPP'),(2,'pu'))),
         (((19,22),(19,23),(19,24),(19,23),(20,24),(20,24),(20,24),(19,23),
           (19,22),(18,22),(18,21),(17,21),(17,20),(16,19),(16,19)), 15, PUSH_FOOT)),
    14: (FORWARD_STRIDE, (((20,23),(20,24),(19,24)) + TRAILING_SHIN, 13, SWING_FOOT)),
}
LEG_SKIN = {(*bytes.fromhex(rgb), 255) for rgb in study['SKIN']}
DEEP_SHADOW = (192, 130, 107, 255)
NATIVE_SHADOW = {INK['p'], INK['s'], DEEP_SHADOW}
# 按原画膝下暗面选腿。07–09、14 是带腿饰的一侧，交步后换到另一侧。
# 图层顺序只决定遮挡，不能用它决定整个循环的受光。
SHADED_LEG = {7: '04', 8: '04', 9: '04', 10: '03', 11: '03', 12: '03', 13: '03', 14: '04'}
SHADED_SKIN = {INK['P']: INK['p'], INK['u']: INK['s'], INK['p']: INK['s'],
               INK['s']: INK['s'], DEEP_SHADOW: DEEP_SHADOW}


def bare_leg(hip_y, outline, ankle_x, foot):
    rows = [(left, 'P' * (right - left + 1)) for left, right in outline]
    rows.extend((ankle_x + dx, colours) for dx, colours in foot)
    return paint(hip_y, rows)


def running_legs(row, hip_y, skirt):
    far, near = (bare_leg(hip_y, *design) for design in LEGS[row])
    native = frame(ARMOR / 'Elaina2legs.png', row)
    hem = study['pixels'](skirt)
    foreground = study['pixels'](near)
    touching = {(x + dx, y) for x, y in foreground for dx in (-1, 0, 1)}
    contact_rows = {y for _, y in touching.intersection(study['pixels'](far))}
    soft_rows = {y + dy for y in contact_rows for dy in (-1, 0, 1)}
    # 接触处外侧留一格半影，分开后回到各自的底色。
    soft_contact = {(x + dx, y) for x, y in foreground if y in soft_rows for dx in (-2, 2)}
    for key, layer in (('03', far), ('04', near)):
        for x, y in study['pixels'](layer):
            tone = base = layer.getpixel((x, y))
            native_colour = native.getpixel((x, y))
            if (x, y) in hem or (x, y - 1) in hem:
                tone = INK['s']
            elif layer is far and (x, y) in touching:
                tone = native_colour if native_colour in NATIVE_SHADOW else INK['p']
            elif (x, y - 2) in hem:
                tone = INK['p']
            elif (x, y - 3) in hem and native_colour in NATIVE_SHADOW:
                tone = INK['p'] if native_colour == INK['p'] else INK['u']
            elif layer is far and (x, y) in soft_contact:
                # 原画屈膝内侧的一小块暗肤色随腿交叠，保留它在这一帧的位置。
                tone = INK['p'] if native_colour in NATIVE_SHADOW else INK['u']
            if key == SHADED_LEG[row]:
                # 暗面从膝弯延续到脚背。保留裙下和交叠暗部，脚底再深一档。
                tone = DEEP_SHADOW if base == INK['p'] else SHADED_SKIN[tone]
            layer.putpixel((x, y), tone)
    return far, near


# 近侧大腿上同一条黑带，倾角取自本帧大腿走向。用站姿三行原色环绕腿面。
BAND = {7: (43, .45), 8: (43, .4), 9: (43, .25), 10: (42, -.2),
        11: (44, -.45), 12: (44, .1), 13: (43, .3), 14: (43, .45)}


def garter(near, original, row):
    top, slope = BAND[row]
    left, right = row_span(near, top + 1)
    center = (left + right - 1) / 2
    x0, y0, x1, _ = original.getbbox()
    result = empty()
    for y in range(top - 2, top + 5):
        left, right = row_span(near, y)
        for x in range(left, right):
            band_y = y - top - round((x - center) * slope)
            if 0 <= band_y <= 2 and near.getpixel((x, y))[3]:
                band_x = x0 + round((x - left) * (x1 - x0 - 1) / (right - left - 1))
                result.putpixel((x, y), original.getpixel((band_x, y0 + band_y)))
    return result


# 裸臂轮廓经过肩、肘和腕。宽松的白袖单画在肘下，折回的手腕从袖口伸出。
# 末端的肤色掌面由对应的原手帧定位并叠回。
NEAR = {
    7: (((19,26),(21,27),(20,31),(19,34),(22,34),(23,35),(22,36),(18,37),(17,35),(17,32)),
        31, ((17,'mnww'),(16,'nwWWn'),(16,'mwwwmn'),(16,'nWWwnnw'),(16,'nwwmwwn'),(17,'mwWWm'),(18,'zmwn'),(19,'mz'))),
    8: (((19,26),(21,27),(20,31),(19,33),(23,33),(24,34),(23,35),(18,36),(17,34),(17,32)),
        31, ((17,'mnww'),(16,'nwWWn'),(16,'mwwwmnw'),(16,'nWWwnww'),(17,'mwwWWm'),(18,'zmwn'),(19,'mz'))),
    9: (((19,26),(21,27),(20,30),(18,34),(18,36),(21,38),(20,39),(17,37),(16,35),(16,33)),
        31, ((16,'mnww'),(16,'nWWWn'),(15,'nwWwn'),(15,'mnnWw'),(15,'nwWWn'),(15,'mnwWWn'),(16,'nwWWwm'),(16,'zmwn'),(17,'mz'))),
    10: (((19,25),(21,26),(19,30),(17,33),(17,35),(16,38),(15,38),(14,35),(15,31)),
         30, ((16,'mnww'),(15,'nwWWn'),(14,'nWWWn'),(14,'mnwWw'),(13,'nwWWn'),(14,'wnwm'),(14,'mnWz'),(16,'nm'))),
    11: (((19,25),(21,26),(19,29),(16,32),(15,35),(15,38),(13,38),(13,34),(14,30),(16,28)),
         30, ((14,'mnww'),(14,'nWWWn'),(13,'nwWwn'),(13,'mnwwn'),(12,'nwWWn'),(12,'nwwwm'),(12,'mnWWz'),(14,'nm'))),
    13: (((19,25),(21,26),(20,30),(19,33),(22,35),(23,36),(22,37),(18,36),(17,34),(17,31)),
         30, ((17,'mnww'),(16,'nwWWn'),(16,'mwwwm'),(16,'nwWWwn'),(16,'nwmnww'),(17,'nwwWWm'),(18,'zmwn'),(19,'mz'))),
}
FAR = {
    7: (((24,24),(26,25),(26,32),(26,35),(27,38),(26,39),(24,37),(24,33)),
        31, ((24,'mnw'),(23,'mwwn'),(23,'nwwn'),(23,'mwnn'),(23,'nwwn'),(23,'mwwwn'),(24,'mnwn'),(24,'mn'))),
    9: (((24,24),(26,25),(26,30),(27,34),(28,37),(29,38),(28,39),(26,37),(25,34)),
        31, ((25,'mnw'),(24,'mwwn'),(25,'nwwn'),(25,'mwnw'),(25,'nnww'),(25,'mwwwn'),(26,'mnw'),(26,'mn'))),
    10: (((23,24),(25,25),(25,29),(26,33),(29,33),(30,34),(29,35),(26,36),(24,35),(23,30)),
         30, ((23,'mnww'),(24,'nwwn'),(24,'mwnw'),(24,'nnwwn'),(24,'mwwwn'),(24,'nnwwwn'),(25,'mwwnn'),(26,'mn'))),
    11: (((23,25),(25,26),(25,30),(27,34),(30,32),(32,32),(31,34),(28,36),(26,37),(24,35),(23,31)),
         31, ((24,'mnww'),(24,'nwwn'),(25,'mwnwn'),(25,'nnwwwn'),(25,'mwwWwn'),(25,'mnwwn'),(26,'mwn'),(26,'mn'))),
    13: (((24,23),(26,24),(26,30),(25,30),(24,28),(23,25)), 0, ()),
}
PALM = {INK[key] for key in ('s', 'p', 'P')}


def arm(row, near):
    if near:
        drawing = NEAR[{12: 9, 14: 8}.get(row, row)]
        dx, dy = 0, 0
    else:
        drawing = FAR[{8: 7, 12: 10, 14: 7}.get(row, row)]
        dx, dy = (-1, 2) if row == 12 else (0, 0)
    outline, start, folds = drawing
    skin = empty()
    ImageDraw.Draw(skin).polygon([(x + dx, y + dy) for x, y in outline], fill=INK['P' if near else 'u'])
    for y in range(skin.getbbox()[1], skin.getbbox()[3]):
        left, right = row_span(skin, y)
        skin.putpixel((left, y), INK['p' if near else 's'])
        if right - left > 2:
            skin.putpixel((left + 1, y), INK['u' if near else 'p'])
    sleeve = paint(start + dy, [(x + dx, shades) for x, shades in folds])
    original = frame(ARMS / ('近臂_补全.png' if near else '远臂_补全.png'), row - 7)
    for y in range(original.height):
        for x in range(original.width):
            colour = original.getpixel((x, y))
            if colour in PALM:
                skin.putpixel((x, y), colour)
                sleeve.putpixel((x, y), (0, 0, 0, 0))
    return skin, sleeve


def make(slot, still, coat):
    row = SLOTS[slot]
    head, rear, bows, bob = head_layers(row, still)
    hip_dx = 2 if row in (8, 9, 10, 14) else 1
    torso = [(0, 3, bob), (27, 3, bob), (31, 2, bob), (36, hip_dx, bob), (55, hip_dx, bob)]
    back, facing = running_coat(coat, slot, bob)
    frill_back, frill_front = FRILL_ENDS[row]
    skirt = flowing(still['09'], 36, 42, (15, 27), hip_dx, bob - 1, frill_back, frill_front)
    far, near = running_legs(row, still['03'].getbbox()[1] + bob, skirt)
    far_arm, far_sleeve = arm(row, False)
    near_arm, near_sleeve = arm(row, True)
    return {'01': rear, '01a': bows, '02': back, '03': far, '04': near,
            '05': garter(near, still['05'], row), '06': far_arm, '07': far_sleeve,
            '08': bend(still['08'], torso), '09': skirt, '10': bend(still['10'], torso),
            '11': facing, '12': near_arm, '12a': bend(still['12a'], torso),
            '13': near_sleeve, '14': head}


def comparison(sprites, references, standing):
    board = Image.new('RGB', (1240, 547), '#f4f0ed')
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype('msyh.ttc', 15)
    title = ImageFont.truetype('msyhbd.ttc', 26)
    ink, muted = '#343743', '#56666b'
    draw.text((24, 13), '伊蕾娜 · 泳装跑步', font=title, fill=ink)
    draw.text((1215, 32), '向右空手　 /　 40 × 56 px　 /　 07–19', font=font, fill=muted, anchor='rm')
    draw.line((24, 61, 1215, 61), fill='#ccc5c4')
    for i in range(len(sprites)):
        x = 101 + 86 * i
        draw.text((x + 40, 85), f'{i + 7:02}', font=font, fill=ink, anchor='mm')
    for y, label, images in ((102, '原步态', references), (239, '泳装', sprites)):
        draw.text((27, y + 57), label, font=font, fill=muted, anchor='lm')
        for i, image in enumerate(images):
            x = 101 + 86 * i
            draw.rectangle((x, y, x + 79, y + 111), fill='#536476')
            tile = image.resize((80, 112), NN)
            board.paste(tile, (x, y), tile)
            draw.line((x, y + 112, x + 79, y + 112), fill='#8aa4a7')
    draw.line((24, 371, 1215, 371), fill='#ccc5c4')
    draw.text((27, 424), '原尺寸', font=font, fill=muted, anchor='lm')
    draw.rectangle((101, 386, 1212, 465), fill='#536476')
    for i, image in enumerate(sprites):
        board.paste(image, (121 + 86 * i, 397), image)
    draw.text((27, 505), '站姿', font=font, fill=muted, anchor='lm')
    draw.rectangle((101, 475, 180, 535), fill='#536476')
    board.paste(standing, (121, 477), standing)
    draw.text((200, 505), '腿饰随近腿换侧。第 19 帧蹬地后接回第 07 帧。', font=font, fill=muted, anchor='lm')
    board.save(HERE / '逐帧对照.png')


def verify_connected(layer, label):
    remaining = study['pixels'](layer)
    stack = [remaining.pop()]
    while stack:
        x, y = stack.pop()
        for point in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if point in remaining:
                remaining.remove(point)
                stack.append(point)
    assert not remaining, label


def verify_coat_cycle(poses, pattern):
    bends = []
    for row, parts in enumerate(poses, 7):
        back = parts['02']
        left, top, _, _ = back.getbbox()
        assert back.crop((16, top, 28, top + 2)).tobytes() == pattern.crop((16, 30, 28, 32)).tobytes(), row
        assert study['pixels'](parts['11']) <= study['pixels'](back), (row, '衣襟脱离后片')
        verify_connected(back, (row, '翻角出现游离像素'))
        tip = back.crop((left, 0, left + 3, SIZE[1])).getbbox()[3]
        belly = back.crop((12, 0, 15, SIZE[1])).getbbox()[3]
        bends.append(tip - belly)
    # 旧摆的尖角全程高于布腹，仅整片甩动。软摆在一圈里既会卷起，也会垂到布腹以下。
    assert min(bends) < 0 < max(bends), ('衣角未翻转', bends)


def verify_legs(row, original, parts, sprite):
    phase = SLOTS[row - 7]
    bare = over((parts['03'], parts['04']))
    for xy in study['pixels'](original):
        if original.getpixel(xy) in LEG_SKIN:
            colour = bare.getpixel(xy)
            assert colour[3] == 255, (row, '原画膝腿位置', xy)
            band = parts['05'].getpixel(xy)
            assert sprite.getpixel(xy) == (band if band[3] else colour), (row, '裙下露腿', xy)
    hem = study['pixels'](parts['09'])
    front = study['pixels'](parts['04'])
    for key in ('03', '04'):
        leg = parts[key]
        skin_tone = INK['p'] if key == SHADED_LEG[phase] else INK['P']
        verify_connected(leg, (row, key, '从髋到足尖断开'))
        sole = leg.getbbox()[3] - 1
        silhouette = study['pixels'](leg)
        for x, y in silhouette:
            under_skirt = any((x, y - dy) in hem for dy in range(4))
            beside_leg = key == '03' and any((x + dx, y) in front for dx in range(-2, 3))
            underfoot = y >= sole - 2 and (x, y + 1) not in silhouette
            if not (under_skirt or beside_leg or underfoot):
                assert leg.getpixel((x, y)) == skin_tone, (row, key, '小腿和脚背底色', x, y)
        visible = silhouette - hem - study['pixels'](parts['05'])
        if key == '03':
            visible -= front
        assert any(sprite.getpixel(xy) == skin_tone for xy in visible), (row, key, '合成后腿部明暗丢失')
    right = parts['03']  # 以下四个姿势均为画面右腿。
    if phase in (7, 9):
        direction = 1 if phase == 7 else -1
        spans = [row_span(right, y) for y in range(44, 52)]
        for above, below in zip(spans, spans[1:]):
            assert all(0 <= direction * (b - a) <= 1 for a, b in zip(above, below)), (row, '胫骨轮廓折返')
    elif phase in (12, 13):
        knee = 43 if phase == 12 else 42
        cap = [row_span(right, y)[1] - 1 for y in (knee - 1, knee, knee + 1)]
        native_tip = max(x for x in range(SIZE[0]) if original.getpixel((x, knee)) in LEG_SKIN)
        assert max(cap) <= native_tip + 1 and cap.count(max(cap)) >= 2, (row, '屈膝外侧突出', cap)
    floor = original.getbbox()[3]
    assert sprite.getbbox()[3] == floor, row
    contact = (0, floor - 1, SIZE[0], floor)
    assert sprite.crop(contact).getchannel('A').tobytes() == original.crop(contact).getchannel('A').tobytes(), row
    if row == 14:
        widths = [row_span(parts['04'], y) for y in (45, 46, 47)]
        assert [right - left for left, right in widths] == [6, 5, 4], (row, '回摆腿向膝弯收束', widths)


def thigh_comparison(reference, sprite, parts):
    # 留样上下分别是修订前的全身与双腿。用同一裁框，不按各自的包围盒居中。
    sample = HERE / '14_初稿留样.png'
    original = frame(ARMOR / 'Elaina2legs.png', 14)
    draft = frame(sample, 1)
    legs = over((parts['03'], parts['04']))
    missing = {xy for xy in study['pixels'](original) if original.getpixel(xy) in LEG_SKIN and not draft.getpixel(xy)[3]}
    assert missing == {(20, 45), (19, 46), (18, 47)}
    board = Image.new('RGB', (804, 519), '#f4f0ed')
    draw = ImageDraw.Draw(board)
    title = ImageFont.truetype('msyhbd.ttc', 24)
    font = ImageFont.truetype('msyh.ttc', 16)
    ink, muted, well = '#343743', '#56666b', '#445969'
    draw.text((25, 13), '第 14 帧 · 回摆腿', font=title, fill=ink)
    draw.text((779, 32), '同一原点　 /　 上排全身　 /　 下排独立腿层', font=font, fill=muted, anchor='rm')
    draw.line((25, 56, 779, 56), fill='#ccc5c4')
    crop = (11, 40, 37, 56)
    for i, (label, full, leg_layer) in enumerate((('伊蕾娜原画', reference, original),
                                                  ('泳装初稿', frame(sample, 0), draft),
                                                  ('泳装修正', sprite, legs))):
        x = 25 + 259 * i
        center = x + 117
        draw.text((center, 76), label, font=font, fill=ink, anchor='mm')
        draw.rectangle((x, 94, x + 233, 273), fill=well)
        full = full.resize((120, 168), NN)
        board.paste(full, (center - 60, 100), full)
        draw.rectangle((x, 285, x + 233, 428), fill=well)
        detail = leg_layer.crop(crop).resize((234, 144), NN)
        board.paste(detail, (x, 285), detail)
        if i == 1:
            for px, py in missing:
                left, top = x + 9 * (px - crop[0]), 285 + 9 * (py - crop[1])
                draw.rectangle((left, top, left + 8, top + 8), outline='#ffb286', width=2)
        widths = [leg_layer.crop((0, y, 25, y + 1)).getchannel('A').histogram()[255] for y in (45, 46, 47)]
        draw.text((center, 450), ' / '.join(map(str, widths)) + ' px', font=font, fill=ink, anchor='mm')
    draw.line((25, 471, 779, 471), fill='#ccc5c4')
    draw.text((25, 494), '数值为回摆腿在 y = 45、46、47 的宽度。橙框标出初稿漏掉的三个原画肤色像素。',
              font=font, fill=muted, anchor='lm')
    board.save(HERE / '14_腿形对照.png')


def leg_review(poses, sprites, references):
    rows = (7, 9, 12, 13)
    crop = (10, 37, 36, 56)
    zoom = 7
    width, height = (crop[2] - crop[0]) * zoom, (crop[3] - crop[1]) * zoom
    board = Image.new('RGB', (124 + 4 * (width + 8), 60 + 4 * (height + 8)), '#f4f0ed')
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype('msyh.ttc', 17)
    for index, label in enumerate(('伊蕾娜原画', '上版裸腿', '本版裸腿', '泳装合成')):
        draw.text((16, 60 + index * (height + 8) + height // 2), label, font=font, fill='#343743', anchor='lm')
    for col, row in enumerate(rows):
        slot = row - 7
        parts = poses[slot]
        x = 116 + col * (width + 8)
        draw.text((x + width // 2, 30), f'第 {row:02} 帧', font=font, fill='#343743', anchor='mm')
        previous = frame(HERE / '腿部修订前_07-19.png', slot)
        for index, image in enumerate((references[slot], previous, over((parts['03'], parts['04'])), sprites[slot])):
            y = 60 + index * (height + 8)
            tile = image.crop(crop).resize((width, height), NN)
            draw.rectangle((x, y, x + width - 1, y + height - 1), fill='#445969')
            board.paste(tile, (x, y), tile)
    board.save(HERE / '腿脚逐帧核对.png')


def save_loop(path, cards):
    cards[0].save(path, save_all=True, append_images=cards[1:], loop=0, duration=FRAME_MS, disposal=2, optimize=False)
    with Image.open(path) as gif:
        assert gif.n_frames == len(cards) and gif.info['loop'] == 0
        for i, card in enumerate(cards):
            gif.seek(i)
            assert gif.info['duration'] == FRAME_MS and gif.convert('RGB').tobytes() == card.tobytes(), (path, i)


def revision_comparison(cards):
    width, height = cards[0].size
    header = 30
    board = Image.new('RGB', (2 * width + 2, header + height), '#334756')
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype('msyh.ttc', 15)
    for x, label in ((width // 2, '修改前'), (width + 2 + width // 2, '修改后')):
        draw.text((x, header // 2), label, font=font, fill='#f4f0ed', anchor='mm')
    pairs = []
    for i, card in enumerate(cards):
        previous = frame(HERE / '修订前_07-19.png', i)
        pair = board.copy()
        pair.paste(study['card'](previous, '#445969', '#80989c'), (0, header))
        pair.paste(card, (width + 2, header))
        pairs.append(pair)
    save_loop(HERE / '泳装跑步_前后对照.gif', pairs)


def main():
    layers = master()
    still = {name.split()[0]: im for name, im in layers.items()}
    coat = coat_patterns(still)
    poses = [make(slot, still, coat) for slot in range(len(SLOTS))]
    assert all(pose.keys() == still.keys() for pose in poses)
    verify_coat_cycle(poses, coat[0])
    sprites = [over(parts.values()) for parts in poses]
    references = []
    for row, (pose, parts, sprite) in enumerate(zip(SLOTS, poses, sprites, strict=True), 7):
        body, legs, head = (frame(ARMOR / f'{name}.png', row) for name in ('身体部分_Orig', 'Elaina2legs', 'Elaina2head'))
        references.append(over((body, legs, head)))
        verify_legs(row, legs, parts, sprite)
        for side, key in (('远', '06'), ('近', '12')):
            original_arm = frame(ARMS / f'{side}臂_补全.png', row - 7)
            for xy in study['pixels'](original_arm):
                if original_arm.getpixel(xy) in PALM:
                    assert parts[key].getpixel(xy) == original_arm.getpixel(xy), (row, side, xy)
        for x in range(SIZE[0]):
            for y in range(SIZE[1]):
                if head.getpixel((x, y)) in portrait['EYE_TINTS']:
                    assert sprite.getpixel((x, y)) == portrait['EYE_TINTS'][head.getpixel((x, y))], row
                if parts['05'].getpixel((x, y))[3]:
                    assert parts['04'].getpixel((x, y))[3], row
        if row != pose:
            assert references[-1].tobytes() == references[pose - 7].tobytes(), row
            for key in still.keys() - {'02', '11'}:
                assert parts[key].tobytes() == poses[pose - 7][key].tobytes(), (row, key)

    strips, singles = OUT / '图层', OUT / '逐帧'
    strips.mkdir(parents=True, exist_ok=True)
    singles.mkdir(exist_ok=True)
    sheets = []
    for name, key in zip(layers, still, strict=True):
        sheet = atlas([parts[key] for parts in poses])
        path = strips / f'{name}.png'
        sheet.save(path)
        assert sheet.tobytes() == read(path).tobytes(), name
        assert sum(sheet.getchannel('A').histogram()[1:255]) == 0, name
        sheets.append(sheet)
    stem = OUT / f'{NAME}_07-19'
    merged = atlas(sprites)
    merged.save(stem.with_suffix('.png'))
    write_ora(stem.with_suffix('.ora'), list(layers), sheets, merged)
    for i, sprite in enumerate(sprites):
        path = singles / f'{i + 7:02}.png'
        sprite.save(path)
        assert sprite.tobytes() == read(path).tobytes() == frame(stem.with_suffix('.png'), i).tobytes()
    cards = [study['card'](im, '#445969', '#80989c') for im in sprites]
    save_loop(OUT / f'{NAME}跑步.gif', cards)
    revision_comparison(cards)
    comparison(sprites, references, over(still.values()))
    thigh_comparison(references[14 - 7], sprites[14 - 7], poses[14 - 7])
    leg_review(poses, sprites, references)
    print(f'已核对 {len(sprites)} 帧、{len(set(SLOTS))} 个身体姿势、{len(sheets)} 层和 {FRAME_MS} 毫秒循环。')


if __name__ == '__main__':
    main()
