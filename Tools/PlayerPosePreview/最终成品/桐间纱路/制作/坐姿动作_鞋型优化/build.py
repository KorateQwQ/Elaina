"""为两种坐姿另画搭扣鞋，从各自的踝带行起笔。"""
from pathlib import Path
from runpy import run_path
from shutil import copyfile

from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1]
INPUT = CHARACTER / '坐姿动作_脚型精修'
OUTPUT = CHARACTER / '坐姿动作_鞋型优化'
shared = run_path(str(HERE.parent / '坐姿动作_脚型精修/build.py'))
NEAR, FAR = shared['NEAR'], shared['FAR']
paint, composite = shared['paint'], shared['composite']
read_ora, write_ora = shared['read_ora'], shared['write_ora']
STRAP = {NEAR: 47, FAR: 48}

# 从踝带往下依次为露出的白袜、鞋口、前掌和薄底。主要转折在前掌，外侧后跟托住脚踝。
SHOES = {
    '非内八': {
        NEAR: [(24, 'qyx'), (24, 'now'), (24, 'xowx'), (24, 'qxyyx'), (24, 'qxlxq'), (25, 'kqq')],
        FAR:  [(30, 'qxx'), (30, 'noo'), (30, 'xowx'), (30, 'qxyyx'), (30, 'kxxlq'), (31, 'qqq')],
    },
    '内八': {
        NEAR: [(22, 'qyx'), (22, 'now'), (22, 'xowx'), (22, 'qxyyx'), (23, 'qxlyx'), (24, 'kqq')],
        FAR:  [(32, 'xyq'), (32, 'won'), (31, 'xwox'), (30, 'xyyxq'), (30, 'qxlyq'), (30, 'qqqk')],
    },
}


def export(label, previous_label):
    old_dir = INPUT / previous_label
    old_stem = f'桐间纱路_向右坐姿_{previous_label}'
    old_png = old_dir / (old_stem + '.png')
    original = read_ora(old_dir / (old_stem + '.ora'), old_dir / '图层', old_png)
    revised = original.copy()
    for name, rows in SHOES[label].items():
        y = STRAP[name]
        layer = original[name].copy()
        layer.paste((0, 0, 0, 0), (0, y, layer.width, layer.height))
        revised[name] = paint(y, rows, layer)

    out = OUTPUT / label
    layers = out / '图层'
    layers.mkdir(parents=True, exist_ok=True)
    for name, layer in revised.items():
        path = layers / (name + '.png')
        if name in STRAP:
            layer.save(path)
        else:
            copyfile(old_dir / '图层' / path.name, path)

    stem = f'桐间纱路_向右坐姿_{label}'
    full = composite(revised.values())
    meta = PngInfo()
    with Image.open(old_png) as old:
        for field in ('Facing', 'SeatContact'):
            meta.add_text(field, old.info[field])
    full.save(out / (stem + '.png'), pnginfo=meta)
    write_ora(out / (stem + '.ora'), list(revised), list(revised.values()), full)
    saved = read_ora(out / (stem + '.ora'), layers, out / (stem + '.png'))
    for name, layer in saved.items():
        if name in STRAP:
            upper = (0, 0, 40, STRAP[name])
            assert layer.crop(upper).tobytes() == original[name].crop(upper).tobytes(), name
        else:
            assert layer.tobytes() == original[name].tobytes(), name
    return composite(original.values()), full


def review(poses):
    board = Image.new('RGB', (636, 416), '#f3f0e9')
    draw = ImageDraw.Draw(board)
    title = ImageFont.truetype('msyhbd.ttc', 22)
    caption = ImageFont.truetype('msyh.ttc', 15)

    def stamp(image, x, y, scale):
        scaled = image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)
        board.paste(scaled, (x, y), scaled)

    for idx, (name, (old, new)) in enumerate(poses.items()):
        x = 16 + idx * 310
        draw.text((x, 14), name, font=title, fill='#333a40', anchor='lt')
        draw.rectangle((x, 49, x + 292, 271), fill='#bac3c5')
        stamp(new, x + 36, 49, 4)
        stamp(new, x + 219, 180, 1)
        for col, (label, image) in enumerate((('调整前', old), ('调整后', new))):
            left = x + col * 150
            draw.rectangle((left, 282, left + 142, 377), fill='#c9d0d0')
            stamp(image.crop((19, 44, 37, 55)), left + 8, 291, 7)
            draw.text((left + 49, 387), label, font=caption, fill='#535c64', anchor='lt')
    board.save(OUTPUT / '搭扣鞋对照.png')


if __name__ == '__main__':
    review({'非内八': export('非内八', '非内八修整'), '内八': export('内八', '内八')})
