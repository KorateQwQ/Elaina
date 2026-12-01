"""重建五张 36×36 的透明书本图标和残页对照图。依赖 Pillow。"""

from PIL import Image, ImageDraw

from draw_page import HERE, SIGILS, TEXTURE, draw_page


# 书衣从暗到亮四阶；页芯单独配色，页口延续各自残页的材质。
BOOKS = {
    'Arcane': ('SpellbookPageFragment', ('#372c43', '#594368', '#806289', '#bc96aa'),
               ('#9e795d', '#e0b985', '#fff0c3')),
    'Fire': ('ScorchedPage3', ('#462932', '#823d3e', '#b3503e', '#e18655'),
             ('#845043', '#d49b66', '#ffe2a3')),
    'Wind': ('GaleTornPage2', ('#293e3f', '#385e54', '#50836b', '#92b58c'),
             ('#778671', '#c1c49a', '#f3e9ba')),
    'Water': ('TidewornPage2', ('#27374c', '#34526b', '#416f87', '#7badb2'),
              ('#5d8293', '#a2c5c4', '#e0e5c8')),
    'Ice': ('RimeboundPage2', ('#39364f', '#575478', '#79799c', '#aaaac5'),
            ('#8789aa', '#bdcce0', '#eff7fb')),
}


def make_cover(element, leather):
    edge, shadow, body, shine = leather
    gold, brass, light = '#9e6d58', '#d4a76f', '#ffe3a3'
    if element == 'Ice':
        gold, brass, light = '#777393', '#a6bad2', '#e7faff'
    cover = Image.new('RGBA', (24, 25), edge)
    d = ImageDraw.Draw(cover)
    d.rectangle((1, 1, 22, 23), fill=shadow)
    d.rectangle((5, 1, 22, 21), fill=body)
    d.line((5, 1, 20, 1), fill=shine)
    d.line((5, 2, 5, 21), fill=shadow)
    d.line((1, 2, 1, 22), fill=shine)
    d.line((4, 1, 4, 23), fill=edge)
    for y in (4, 18):
        d.rectangle((0, y, 4, y + 2), fill=gold)
        d.line((1, y, 3, y), fill=light)
        d.point((2, y + 1), fill=brass)

    # 角铁各有一颗铆钉，留出封面中部给大轮廓。
    for y, step in ((1, 1), (23, -1)):
        d.polygon([(17, y), (22, y), (22, y + step * 5)], fill=gold)
        d.line((18, y, 22, y), fill=light)
        d.line((22, y + step, 22, y + step * 3), fill=brass)
        d.point((21, y + step), fill=edge)

    if element == 'Arcane':
        d.arc((8, 5, 20, 18), 110, 245, fill=brass)
        d.arc((8, 5, 20, 18), 289, 62, fill=shine)
        d.polygon([(14, 5), (15, 10), (19, 11), (15, 13), (13, 17),
                   (12, 13), (9, 12), (12, 10)], fill='#ead0ae')
        d.line((14, 9, 13, 13), fill='#fff1d7')
        d.point((18, 5), fill=light)
    else:
        if element == 'Fire':
            d.arc((7, 4, 21, 19), 60, 236, fill='#e59b61')
            d.line([(18, 18), (17, 20), (15, 21)], fill='#f6bb6d')
            colors = ('#67313c', '#f3914d', '#ffe6a1')
        elif element == 'Wind':
            d.line([(7, 18), (10, 19), (15, 19), (19, 17), (21, 14)], fill=shine)
            d.line([(8, 6), (11, 6), (14, 4), (17, 4)], fill='#98c398')
            colors = ('#324f49', '#abda9c', '#f3f3c3')
        elif element == 'Water':
            d.polygon([(6, 17), (10, 18), (14, 16), (18, 16), (22, 13),
                       (22, 20), (17, 22), (6, 22)], fill='#365d76')
            d.line([(7, 18), (10, 19), (15, 17), (18, 17), (21, 15)], fill='#99d4cd')
            d.line([(9, 21), (11, 21), (13, 20)], fill=shine)
            colors = ('#29465d', '#66c1d1', '#ddf5df')
        else:
            d.polygon([(6, 2), (12, 2), (7, 8)], fill='#989db8')
            d.polygon([(16, 22), (21, 14), (21, 20)], fill='#909ec1')
            d.line([(7, 21), (10, 17), (8, 13)], fill=shine)
            colors = ('#4a496f', '#9fcde5', '#f0fcff')
        inks = dict(zip('#+o', colors, strict=True))
        for y, row in enumerate(SIGILS[element][1], 6):
            for x, key in enumerate(row, 8):
                if key != '.':
                    d.point((x, y), fill=inks[key])
    return cover


def make_book(element, leather, paper):
    book = Image.new('RGBA', (36, 36))
    d = ImageDraw.Draw(book)
    edge, shadow, body, shine = leather
    shade, leaf, glint = paper
    # 后封比封面低四格，切口向右露出。上下两道页线随封面坡度走。
    d.polygon([(3, 29), (28, 22), (31, 3), (33, 5), (30, 30),
               (8, 34), (5, 34), (3, 32)], fill=edge)
    d.line([(4, 32), (6, 33), (8, 33), (29, 29)], fill=body)
    d.polygon([(4, 27), (26, 22), (30, 5), (32, 5), (29, 26),
               (29, 28), (8, 32), (6, 32), (4, 31)], fill=shade)
    d.polygon([(5, 28), (27, 22), (30, 6), (31, 6), (28, 27),
               (8, 32), (6, 31)], fill=leaf)
    d.line([(7, 31), (24, 27)], fill=glint)
    d.line([(21, 29), (28, 27)], fill=shade)
    d.line([(31, 7), (30, 13)], fill=glint)
    d.polygon([(12, 28), (16, 27), (16, 33), (14, 32), (12, 34)], fill=edge)
    d.line((13, 29, 13, 32), fill=shine)
    d.line((14, 29, 15, 31), fill=body)
    cover = make_cover(element, leather)
    for y in range(cover.height):
        for x in range(cover.width):
            book.putpixel((8 + x - (y + 2) // 5, 6 + y - (x + 2) // 5), cover.getpixel((x, y)))
    return book


def export():
    sheet = Image.new('RGB', (760, 248), '#363247')
    d = ImageDraw.Draw(sheet)
    d.rectangle((0, 188, 759, 247), fill='#e5e1d7')
    for i, (element, (page_name, leather, paper)) in enumerate(BOOKS.items()):
        book = make_book(element, leather, paper)
        book.save(TEXTURE.with_name(f'{element}BoundSpellbook.png'))
        with (draw_page() if element == 'Arcane' else Image.open(TEXTURE.with_name(f'{page_name}.png'))) as page:
            for icon, scale, center, top in ((page, 2, 76, 6), (book, 3, 76, 73),
                                             (page, 1, 55, 204), (book, 1, 97, 201)):
                icon = icon.resize((icon.width * scale, icon.height * scale), Image.Resampling.NEAREST)
                sheet.paste(icon, (i * 152 + center - icon.width // 2, top), icon)
    sheet.save(HERE / 'bound_spellbooks.png')


if __name__ == '__main__':
    export()
