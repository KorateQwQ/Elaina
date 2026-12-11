"""用泳装立绘的服装图层制作一张正面时装物品贴图。"""

from pathlib import Path

from PIL import Image


HERE = Path(__file__).resolve().parent
LAYERS = HERE.parent / '立绘' / '图层'
TEXTURE = HERE.parents[4] / 'Items/Armors/ElainaSwimsuit.png'
PREVIEW = HERE / '泳装物品_8倍.png'

# 缝边沿用立绘中白布与肩带的颜色。
THREAD = {
    'k': (81, 69, 84, 255),
    'z': (159, 135, 158, 255),
    'm': (189, 169, 188, 255),
    'n': (217, 200, 214, 255),
    'w': (238, 227, 233, 255),
}
TOP_EDGE = (
    '...z......k..',
    '..k.......k..',
    '.zkn.m.m.k.k.',
    'z..w...n...zk',
    'z...........k',
    'k...........k',
    'k...........k',
)
BOTTOM_EDGE = (
    '.............m.',
    'k.............k',
    '..kz..zmnz.kz..',
)


def read_layer(name):
    with Image.open(LAYERS / f'{name}.png') as source:
        return source.convert('RGBA')


def finish_edges(layer, edge_rows, offset):
    left, top, _, _ = layer.getbbox()
    backing = Image.new('RGBA', layer.size)
    for y, row in enumerate(edge_rows, top + offset[1]):
        for x, color in enumerate(row, left + offset[0]):
            if color != '.':
                backing.putpixel((x, y), THREAD[color])
    backing.alpha_composite(layer)
    return backing.crop(backing.getbbox())


def take_in(image, *, omit_columns, omit_rows):
    columns = [x for x in range(image.width) if x not in omit_columns]
    rows = [y for y in range(image.height) if y not in omit_rows]
    fitted = Image.new('RGBA', (len(columns), len(rows)))
    for y, source_y in enumerate(rows):
        for x, source_x in enumerate(columns):
            fitted.putpixel((x, y), image.getpixel((source_x, source_y)))
    return fitted


def main():
    top = read_layer('10 泳装 · 荷叶上衣')
    top.alpha_composite(read_layer('12a 泳装 · 黑色肩带'))
    top = finish_edges(top, TOP_EDGE, (-1, 0))
    # 两根肩带各收掉内侧一列，胸前保留白色褶面与下缘的阴影。
    top = take_in(top, omit_columns=(3, 9), omit_rows=(3, 5))

    # 取原裙边中四行白褶，再用一行深浅相间的像素收出波浪形下缘。
    skirt = read_layer('09 泳装 · 荷叶裙边')
    left, waist_y, right, _ = skirt.getbbox()
    fabric = skirt.crop((left, waist_y + 1, right, waist_y + 5))
    flounce = Image.new('RGBA', skirt.size)
    flounce.alpha_composite(fabric, (left, waist_y + 1))
    bottom = finish_edges(flounce, BOTTOM_EDGE, (-1, 2))
    # 两端各收进一列，再收薄腰下的亮面。
    bottom = take_in(bottom, omit_columns=(1, 13), omit_rows=(1,))

    width = max(top.width, bottom.width)
    icon = Image.new('RGBA', (width, top.height + 1 + bottom.height))
    icon.alpha_composite(top, ((width - top.width) // 2, 0))
    icon.alpha_composite(bottom, ((width - bottom.width) // 2, top.height + 1))
    texture = icon.resize((icon.width * 2, icon.height * 2), Image.Resampling.NEAREST)
    texture.save(TEXTURE, optimize=True)

    swatch = Image.new('RGB', (texture.width + 8, texture.height + 8), '#59688b')
    swatch.paste(texture, (4, 4), texture)
    swatch.resize((swatch.width * 8, swatch.height * 8), Image.Resampling.NEAREST).save(PREVIEW, optimize=True)


if __name__ == '__main__':
    main()
