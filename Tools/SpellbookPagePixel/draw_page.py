"""重建 32×32 魔法书残页及深浅底对照图。依赖 Pillow。

左上方来光。旧象牙纸的右上角向前卷折，下缘沿裂口撕开。
断环内留一颗紫墨四芒星，底下只留半行笔记。
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


HERE = Path(__file__).resolve().parent
TEXTURE = HERE.parents[1] / 'Items' / '魔法书' / 'SpellbookPageFragment.png'
EDGE = '#463248'
SHADE = '#926559'
CREASE = '#bd8968'
GOLD = '#e3b985'
PAPER = '#f2d8a4'
LIGHT = '#fff0c3'
INK = '#614570'
VIOLET = '#916da2'
LILAC = '#cfaec9'


# 三档墨色分别用于勾线、填色和受光面。符号按最终像素手绘。
SIGILS = {
    'Wind': (('#285752', '#39836d', '#84bc94'), (
        '.......##...',
        '......#++#..',
        '.......o+#..',
        '..++oo++#...',
        '.###++##....',
        '............',
        '....++++oo+.',
        '.###+++###..',
        '......#+#...',
        '.....#++#...',
        '......##....',
    )),
    'Water': (('#294c78', '#327fa9', '#8ddae3'), (
        '.......#....',
        '......#+#...',
        '.....#++#...',
        '....#o+++#..',
        '...#oo+++#..',
        '..#oo+++++#.',
        '..#o++++++#.',
        '..#+++++++#.',
        '..#++++++##.',
        '...##+++##..',
        '.....###....',
    )),
    'Fire': (('#863e42', '#d1623f', '#ffd17a'), (
        '......##....',
        '......#+#...',
        '.....#++#...',
        '..#..#+++#..',
        '..#+#++++#.#',
        '..#++++++#+#',
        '.#++++o++++#',
        '.#+++oo+++##',
        '..#++ooo++#.',
        '...#++o++#..',
        '....#####...',
    )),
    'Ice': (('#554777', '#8278b2', '#c4e8f0'), (
        '.....##.....',
        '..#..o#..#..',
        '..++.+#.++..',
        '.##+#+#++##.',
        '....+o++....',
        '.....oo.....',
        '....+o#+....',
        '.##+++#++##.',
        '..++.+#.++..',
        '..#..+#..#..',
        '.....##.....',
    )),
}


def draw_sigil(draw, element):
    colors, rows = SIGILS[element]
    ink = dict(zip('#+o', colors))
    for y, row in enumerate(rows, 9):
        for x, pixel in enumerate(row, 10):
            if pixel != '.':
                draw.point((x, y), fill=ink[pixel])


def draw_page(element=None, tier=1):
    image = Image.new('RGBA', (32, 32))
    draw = ImageDraw.Draw(image)

    # 每行的左右边界决定纸张的弯曲和倾斜。下缘分裂成三瓣。
    spans = [
        (21, 23), (16, 25), (11, 26), (7, 26), (5, 27), (5, 27),
        (6, 28), (6, 28), (6, 28), (7, 26), (7, 25), (7, 25),
        (7, 25), (7, 25), (7, 25), (6, 25), (6, 25), (6, 25),
        (5, 25), (5, 24), (5, 24), (4, 24), (4, 23), (3, 22),
        (3, 21), (3, 17), (4, 13), (4, 9),
    ]
    mask = Image.new('L', image.size)
    shape = ImageDraw.Draw(mask)
    for y, (left, right) in enumerate(spans, 2):
        shape.line((left, y, right, y), fill=255)
    shape.polygon([(8, 30), (12, 24), (11, 30)], fill=0)
    shape.polygon([(16, 29), (20, 22), (19, 28)], fill=0)
    image.paste(PAPER, mask=mask)
    draw.polygon([(5, 6), (22, 2), (21, 5), (8, 9)], fill=LIGHT)
    draw.polygon([(6, 8), (9, 10), (9, 16), (7, 21)], fill=GOLD)
    draw.polygon([(4, 24), (9, 22), (15, 22), (24, 18), (25, 28), (4, 30)], fill=GOLD)
    draw.polygon([(4, 27), (9, 25), (7, 29), (4, 30)], fill=CREASE)
    draw.line([(13, 25), (15, 24), (17, 24)], fill=LIGHT)
    draw.line([(20, 24), (23, 22)], fill=CREASE)

    # 卷角的背面压在纸上，最深处只落在下缘。
    draw.polygon([(21, 3), (25, 3), (29, 10), (22, 12)], fill=SHADE)
    draw.polygon([(22, 3), (25, 4), (28, 9), (24, 10)], fill=GOLD)
    draw.line([(23, 4), (24, 7), (25, 8), (27, 8)], fill=LIGHT)

    if element is None:
        # 通用页沿用斜置断环和四芒星。
        draw.line([(10, 16), (10, 14), (13, 11), (15, 10)], fill=VIOLET)
        draw.line([(17, 9), (19, 9)], fill=LILAC)
        draw.line([(21, 13), (21, 15), (18, 18), (16, 19)], fill=VIOLET)
        draw.point((13, 19), fill=LILAC)
        draw.polygon([(16, 10), (17, 13), (20, 13), (17, 15),
                      (15, 18), (14, 15), (11, 15), (14, 13)], fill=INK)
        draw.line([(16, 12), (15, 14)], fill=VIOLET)
        draw.point((16, 14), fill=LIGHT)
    else:
        draw_sigil(draw, element)
    draw.line([(9, 22), (11, 21), (13, 21)], fill=SHADE)
    draw.line([(15, 21), (17, 20), (19, 20)], fill=SHADE)
    draw.point((21, 19), fill=CREASE)

    # 最后沿实际撕裂轮廓收边，避免两层线条把薄纸画成厚书。
    for y in range(1, 31):
        for x in range(1, 31):
            if mask.getpixel((x, y)) and any(
                mask.getpixel((x + dx, y + dy)) == 0
                for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1))
            ):
                draw.point((x, y), fill=EDGE)
    image.putalpha(mask)
    transparent = Image.new('RGBA', image.size)
    page = Image.composite(image, transparent, mask)
    if tier == 2:
        # 两枚错位的金页签扣住左上页边。页签伸出轮廓，缩小时仍可辨认。
        binding = ImageDraw.Draw(page)
        for x, y in ((1, 9), (2, 15)):
            binding.polygon([(x, y), (x+6, y-2), (x+7, y-2), (x+7, y+1),
                             (x+2, y+4), (x, y+4)], fill=EDGE)
            binding.line([(x+1, y+1), (x+6, y-1)], fill='#ffdc83')
            binding.line([(x+1, y+2), (x+6, y)], fill='#c28c42')
    return page


def make_preview(image):
    preview = Image.new('RGB', (280, 264))
    for row, background in enumerate(('#37314a', '#e5e1d7')):
        top = row * 132
        preview.paste(background, (0, top, preview.width, top + 132))
        for sprite, scale, left in ((image, 1, 12), (ImageOps.mirror(image), 2, 60),
                                    (image, 4, 144)):
            size = 32 * scale
            tile = sprite.resize((size, size), Image.Resampling.NEAREST)
            preview.paste(tile, (left, top + (132 - size) // 2), tile)
    return preview


if __name__ == '__main__':
    page = draw_page()
    page.save(TEXTURE)
    make_preview(page).save(HERE / 'preview.png')
    sheet = Image.new('RGB', (480, 348))
    for tier in (1, 2):
        top = (tier - 1) * 174
        sheet.paste('#37314a', (0, top, 480, top + 122))
        sheet.paste('#e5e1d7', (0, top + 122, 480, top + 174))
        for column, element in enumerate(SIGILS):
            icon = draw_page(element, tier)
            icon.save(TEXTURE.with_name(f'{element}SpellbookPage{tier}.png'))
            large = icon.resize((96, 96), Image.Resampling.NEAREST)
            sheet.paste(large, (column * 120 + 12, top + 13), large)
            sheet.paste(icon, (column * 120 + 44, top + 132), icon)
    sheet.save(HERE / 'elements.png')
