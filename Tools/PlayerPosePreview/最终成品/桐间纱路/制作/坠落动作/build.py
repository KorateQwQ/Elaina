"""从纱路受击失衡的分层稿重建 56×40 的向后坠落关键帧。"""
from argparse import ArgumentParser
from math import radians, sin, tan
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1]
SOURCE = CHARACTER / '受击动作'
OUT = CHARACTER / '坠落动作'
NAME = '桐间纱路_坠落'
SIZE = (56, 40)
PORTRAIT = run_path(str(HERE.parent / 'build.py'))
TOOLS = run_path(str(CHARACTER.parents[1] / '跑步研究/桐间纱路/run.py'))


def blank():
    return Image.new('RGBA', SIZE)


def paint(top, rows, layer=None):
    return PORTRAIT['paint'](top, rows, blank() if layer is None else layer)


def recline(source, pivot, degrees):
    # 在横向画布上让头绕下巴、胸身绕肩分别旋转。三次整数错位可逆，眼线与马甲扣都不丢格。
    layer = source.transpose(Image.Transpose.ROTATE_90)
    out = blank()
    px, py = pivot
    angle = radians(degrees)
    shear = -tan(angle / 2)
    rise = sin(angle)
    for y in range(layer.height):
        for x in range(layer.width):
            color = layer.getpixel((x, y))
            if not color[3]:
                continue
            u, v = x - px, y - py
            u += round(shear * v)
            v += round(rise * u)
            u += round(shear * v)
            point = (px + u, py + v + 4)
            assert 0 <= point[0] < SIZE[0] and 0 <= point[1] < SIZE[1], point
            out.putpixel(point, color)
    return out


def fall(source):
    parts = {i: recline(source[i], (27, 17), 15) for i in (2, 13, 14, 15)}
    parts.update({i: recline(source[i], (30, 19), -8) for i in (6, 10, 11)})

    # 短卷从后脑分成两束，外束被气流掀向左，贴脸的齐刘海仍与眼位同转。
    hair = parts[2]
    hair.paste((0, 0, 0, 0), (0, 23, SIZE[0], SIZE[1]))
    paint(20, [(10, 'd'), (10, 'cdd'), (10, 'cdddd'), (11, 'cddddgdddddddddd'),
               (12, 'cddddggddddddddd'), (12, 'ccdddggdddddddc'), (12, 'cdddddddddcddc'),
               (12, 'ccdddcdddddcc'), (13, 'ccc..cddddc'), (19, 'cdddc'), (20, 'cc')], hair)

    # 远带从头顶翻过去，近带绕在黑箍外侧，中段反折显出灰紫背面。
    parts[1] = paint(2, [(13, 'oo'), (12, 'owwwo'), (12, 'owwwwo'), (13, 'oowwwo'),
                         (15, 'onwwo'), (16, 'nowo'), (17, 'non'), (18, 'no'), (19, 'nq')])
    parts[16] = paint(12, [(4, 'oo'), (3, 'owwo'), (3, 'wwwwo'), (3, 'wwwwn'),
                           (3, 'owwwon'), (4, 'owwwoo'), (5, 'owwwoo'), (6, 'oowwoo'),
                           (7, 'noowwo'), (9, 'noowwo'), (11, 'noowon'), (13, 'onq')])

    # 两掌沿用站姿五格掌形，转向各自腕饰。远手上扬，近手向后探。
    parts[3] = paint(5, [(31, 'ps'), (31, 'pps'),
                         (32, 'oqx'), (32, 'wqk'), (33, 'uup'), (33, 'supp'), (34, 'sup'),
                         (33, 'uupu'), (32, 'uupu'), (29, 'owppu'), (28, 'owwwu'),
                         (28, 'noow'), (29, 'no')])
    parts[12] = paint(23, [(28, 'ow'), (27, 'owww'), (27, 'nowww'), (28, 'nowo'),
                           (29, 'suu'), (30, 'upp'), (30, 'uppp'), (31, 'supp'),
                           (30, 'upppu'), (28, 'uppppu'), (26, 'oqwppu'), (26, 'qxqo'),
                           (24, 'ppsx'), (24, 'ps')])

    # 远腿顺着髋向右送，搭扣与鞋面留在白袜前端。近腿先提膝，再把小腿向右上挑起。
    parts[4] = paint(16, [(50, 'yxq'), (50, 'xyyq'), (39, 'sssss......xwyq'),
                          (36, 'ssssuuupp......nowq'), (35, 'sssssuuuppnowwwqowq'),
                          (35, 'ssssssuuuunowwwoqqk'), (36, 'sssssuuuuunoooonxk'),
                          (37, 'sssssss....nnnqq'), (37, 'sss')])
    parts[5] = paint(5, [(48, 'yyq'), (48, 'xyyq'), (47, 'xwwxq'), (46, 'wwowqk'),
                         (44, 'wwwqoxk'), (42, 'wwwwonq'), (40, 'pwwwon'), (39, 'pppwoo'),
                         (38, 'uppppn'), (38, 'upppu'), (38, 'suppu'), (38, 'supp'),
                         (38, 'ssupp'), (38, 'ssup'), (37, 'sssup'), (37, 'sssu'),
                         (36, 'ssss'), (35, 'sssss'), (35, 'sssss'), (35, 'ssss'), (36, 'sss')])

    # 外裙贴腰后向右兜起。白衬裙只在折面的转角露边，前面的围裙有自己较小的弧度。
    parts[7] = paint(17, [(37, 'noo'), (36, 'nowww'), (35, 'noowwww'), (34, 'noowwwww'),
                          (33, 'noowwwwwww'), (33, 'oowwwwwwwwww'), (30, 'oowwwwwwwwwwwwon'),
                          (29, 'nowwwwwwwwwwwwwwon'), (29, 'owwwwwwwwwwwwwwwon'),
                          (30, 'oowwwwwwwwwwwwwwon'), (30, 'nowwwwwwwwwwwwwon'),
                          (31, 'nowwwwwwwwwwwwwon'), (32, 'owwwwwwwwwwwwoo'),
                          (33, 'noownoowwwwwon'), (35, 'oo...noowwo'), (41, 'noo')])
    parts[8] = paint(17, [(37, 'qxq'), (36, 'qxxxq'), (35, 'qxyyxq'), (34, 'qxyyyxxq'),
                          (33, 'qxxyyxxxqq'), (33, 'qxxxyyxxxxyq'), (31, 'qxxxxyyxxxyyyxq'),
                          (30, 'qxyyxxxyyxxyyyyq'), (29, 'qxyyyxxxqqxxyyyyxq'),
                          (30, 'qxyyyxxqxxqxxxyyxq'), (31, 'qxyyyxqxyyxqxxyxq'),
                          (31, 'qxxyxxqxyyyxqxxxq'), (32, 'qxxxq..xyyyyxxxq'),
                          (33, 'qqq....qxyyyxq'), (40, 'qxxq')])
    parts[9] = paint(18, [(36, 'noo'), (35, 'nowwo'), (34, 'nowwwo'), (33, 'nownwwo'),
                          (33, 'oowwffwo'), (32, 'nowwwffwwo'), (32, 'oowwwffwwo'),
                          (33, 'owwwwwwwon'), (34, 'oowwwwwon'), (35, 'nwowwon'), (36, 'on.no')])
    return parts


def composite(images):
    frame = blank()
    for im in images:
        frame.alpha_composite(im)
    return frame


def render_comparison(hurt, falling):
    card = Image.new('RGB', (520, 292), '#f4f1eb')
    draw = ImageDraw.Draw(card)
    style = ImageFont.truetype('msyh.ttc', 17)
    for x, width, im, text in ((10, 210, hurt, '失衡'), (230, 280, falling, '坠落')):
        draw.rectangle((x, 9, x + width - 1, 246), fill='#afbdba')
        zoom = 4
        large = im.resize((im.width * zoom, im.height * zoom), Image.Resampling.NEAREST)
        card.paste(large, (x + (width - large.width) // 2, 13 + (224 - large.height) // 2), large)
        draw.text((x + width // 2, 260), text, font=style, fill='#394542', anchor='mt')
    card.save(OUT / '失衡与坠落.png')


def main(from_layers):
    strips = TOOLS['read_ora'](SOURCE / '桐间纱路_受击帧条.ora', SOURCE / '图层', SOURCE / '桐间纱路_受击帧条.png')
    names = list(strips)
    layer_dir = OUT / '图层'
    if not from_layers:
        source = {int(name[:2]): strip.crop((0, 112, 40, 168)) for name, strip in strips.items()}
        layers = fall(source)
        layer_dir.mkdir(parents=True, exist_ok=True)
        for name in names:
            layers[int(name[:2])].save(layer_dir / f'{name}.png')
    plates = [PORTRAIT['native'](layer_dir / f'{name}.png') for name in names]
    assert all(im.size == SIZE for im in plates)
    frame = composite(plates)
    frame.save(OUT / f'{NAME}.png')
    TOOLS['write_ora'](OUT / f'{NAME}.ora', names, plates, frame)
    TOOLS['read_ora'](OUT / f'{NAME}.ora', layer_dir, OUT / f'{NAME}.png')
    render_comparison(PORTRAIT['native'](SOURCE / '桐间纱路_向右受击.png'), frame)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--from-layers', action='store_true', help='按独立图层 PNG 重新合成')
    main(parser.parse_args().from_layers)
