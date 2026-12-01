"""风、水、冰与焦痕残页共用纸形；运行后重建六张 PNG 和四系对照图。"""

from PIL import Image, ImageColor, ImageDraw

from draw_page import HERE, TEXTURE
from draw_scorched_page import BACK_PAGE, ROWS


FRONT = [(left, y, row) for y, (left, row) in enumerate(ROWS, 2)]


def paint_rows(image, rows, colors):
    draw = ImageDraw.Draw(image)
    for left, y, row in rows:
        for x, key in enumerate(row, left):
            if key != '.':
                draw.point((x, y), fill=colors[key])


def wind(surface, advanced):
    draw = ImageDraw.Draw(surface)
    # 右上小回旋向下抽成长笔，纸脚留一层翻过来的浅绿色背光。
    draw.line([(24, 10), (23, 9), (22, 9), (21, 10)], '#47947a')
    draw.line([(24, 11), (24, 12), (22, 14), (19, 15), (16, 15), (13, 17)], '#497e6c')
    draw.line([(23, 11), (23, 12), (21, 14), (18, 14)], '#a6dba7')
    draw.line([(18, 17), (15, 17), (12, 19), (9, 20)], '#87b599')
    draw.line([(13, 22), (10, 23), (7, 23), (6, 22)], '#568e75')
    draw.line([(11, 24), (8, 25), (6, 24)], '#e4f3c8')
    if advanced:
        draw.line([(11, 12), (13, 11), (15, 12), (17, 12), (20, 10)], '#8bcc96')
        draw.line([(12, 12), (13, 11)], '#edf8cc')


def water(surface, advanced):
    draw = ImageDraw.Draw(surface)
    # 水位斜穿手稿。两段短反光与水珠顶面的反光同向。
    draw.polygon([(2, 19), (8, 20), (12, 18), (15, 18), (19, 15), (24, 15),
                  (28, 12), (28, 30), (2, 30)], '#7cbbc6')
    draw.line([(6, 20), (8, 20), (12, 18), (15, 18), (19, 15), (24, 15)], '#5689a0')
    draw.line([(7, 21), (9, 21), (12, 19)], '#bde3de')
    draw.line([(17, 17), (20, 16), (22, 16)], '#c5eae4')
    draw.line([(6, 25), (8, 26), (10, 25)], '#578fa7')
    colors = {'b': '#36637e', 'm': '#5da9c0', 's': '#a5dedf', 'w': '#e8fff4'}
    paint_rows(surface, [(21, 8, 's'), (20, 9, 'wmb'), (20, 10, 'smb'), (21, 11, 'bb'),
                         (9, 22, 's'), (8, 23, 'wmb'), (9, 24, 'bb')], colors)
    if advanced:
        draw.line([(11, 12), (13, 12), (16, 15), (18, 15), (20, 14)], '#66aecc')
        draw.point((12, 12), '#e8fff4')


def ice(surface, advanced):
    draw = ImageDraw.Draw(surface)
    # 大切面只改变纸面色阶，卷角、墨字与缺口仍由原稿勾出。
    draw.polygon([(7, 5), (18, 6), (14, 12)], '#e6f1fa')
    draw.polygon([(18, 6), (24, 8), (18, 17), (14, 12)], '#b5cbea')
    draw.polygon([(24, 8), (24, 15), (17, 18)], '#a2b9e2')
    draw.polygon([(7, 14), (14, 12), (9, 20), (5, 24)], '#d2ebed')
    draw.polygon([(9, 20), (17, 17), (12, 24), (6, 27)], '#aec2e8')
    draw.line([(7, 25), (8, 23), (10, 21)], '#e5f7fa')
    gem = {'b': '#555783', 'v': '#797ab2', 'm': '#76b8db', 's': '#ace8fb', 'w': '#f6ffff'}
    # 页口是一大一小两颗晶粒，页脚另留一颗扁晶；冰点只占一两格。
    paint_rows(surface, [(22, 11, 'v'), (21, 12, 'swb'), (20, 13, 'swmv'),
                         (20, 14, 'smvb'), (21, 15, 'vb'), (23, 14, 'ws'),
                         (23, 15, 'vb'), (8, 23, 's'), (7, 24, 'wmb'),
                         (7, 25, 'svb'), (8, 26, 'v'), (17, 7, 's'),
                         (16, 8, 'wmb'), (17, 9, 'vb'),
                         (10, 17, 'w'), (15, 20, 's')], gem)
    if advanced:
        draw.line([(11, 12), (13, 12), (16, 15), (18, 15), (20, 13)], '#91a4d4')
        draw.line([(13, 12), (15, 14)], '#efffff')
        paint_rows(surface, [(6, 8, 'w'), (6, 9, 'mv'), (18, 15, 'w')], gem)


# 依次是轮廓、暗边、断面、过渡、阴影、纸面、高光、首字、正文。
DESIGNS = [
    ('GaleTornPage', wind, ('#394845', '#597266', '#76917a', '#a8ba90', '#cdd2a9',
                            '#ece6bd', '#fff3ce', '#477c68', '#80907a')),
    ('TidewornPage', water, ('#354650', '#496881', '#678b9b', '#9aafb0', '#c6cbc0',
                             '#eee1ba', '#fff2ce', '#446d86', '#82949a')),
    ('RimeboundPage', ice, ('#454363', '#666187', '#8585b0', '#a6add5', '#bed2e6',
                            '#dce6f2', '#f4fdff', '#65618b', '#94a0ba')),
]


def draw_icon(style, values, tier):
    colors = dict(zip('kabtgphri', values, strict=True))
    front = Image.new('RGBA', (32, 32))
    paint_rows(front, FRONT, colors)
    original = front.copy()
    style(front, tier == 2)
    # 断面的厚度、首字与细笔迹贯穿各类材质；进阶咒文允许在墨上着色。
    protected = {ImageColor.getcolor(colors[key], 'RGBA') for key in 'kab'}
    ink = {ImageColor.getcolor(colors[key], 'RGBA') for key in 'ri'}
    for y in range(front.height):
        for x in range(front.width):
            pixel = original.getpixel((x, y))
            if pixel in protected or (pixel in ink and (tier == 1 or x < 13 or y < 11)):
                front.putpixel((x, y), pixel)
    front = Image.composite(front, Image.new('RGBA', front.size), original.getchannel('A'))
    if tier == 1:
        return front
    bound = Image.new('RGBA', front.size)
    paint_rows(bound, BACK_PAGE, colors)
    bound.alpha_composite(front)
    return bound


def export():
    sheet = Image.new('RGB', (544, 392), '#37314a')
    for tier in (1, 2):
        top = (tier - 1) * 196
        sheet.paste('#e5e1d7', (0, top + 140, sheet.width, top + 196))
        suffix = '' if tier == 1 else '2'
        with Image.open(TEXTURE.with_name(f'ScorchedPage{suffix}.png')) as fire:
            icons = [fire.convert('RGBA')]
        for name, style, values in DESIGNS:
            icon = draw_icon(style, values, tier)
            icon.save(TEXTURE.with_name(f'{name}{suffix}.png'))
            icons.append(icon)
        for col, icon in enumerate(icons):
            enlarged = icon.resize((128, 128), Image.Resampling.NEAREST)
            sheet.paste(enlarged, (col * 136 + 4, top + 6), enlarged)
            sheet.paste(icon, (col * 136 + 52, top + 152), icon)
    sheet.save(HERE / 'weathered_pages.png')


if __name__ == '__main__':
    export()
