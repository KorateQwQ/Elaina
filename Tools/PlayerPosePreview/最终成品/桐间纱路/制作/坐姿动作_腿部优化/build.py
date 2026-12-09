"""由上一版纱路坐姿的 ORA 派生。膝踝与鞋尖角度参考伊蕾娜，两条腿按纱路色表逐行绘制。"""
from pathlib import Path
from runpy import run_path
from shutil import copyfile

from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1]
ORIGINAL = CHARACTER / '坐姿动作'
OUTPUT = CHARACTER / '坐姿动作_腿部优化'
BASE_NAME = '桐间纱路_向右坐姿'
NAME = BASE_NAME + '_腿部优化'
base = run_path(str(HERE.parent / '坐姿动作/build.py'))
paint, composite, native = base['paint'], base['composite'], base['native']
read_ora, write_ora = base['read_ora'], base['write_ora']
NEAREST = Image.Resampling.NEAREST
FAR = '03 远腿 · 白长袜与搭扣鞋'
NEAR = '04 近腿 · 白长袜与搭扣鞋'


def leg_layers():
    # 远腿的膝头在近腿右侧，沿袜面追至踝带，向右只偏一格。
    far = paint(35, [
        (21, 'sssuuu'), (21, 'ssuuuppp'), (21, 'ssuuuupppp'),
        (22, 'sssuuuppppu'), (23, 'sssuuupppu'), (25, 'ssuupppn'),
        (27, 'suonww'), (28, 'nooww'), (28, 'nowwn'), (29, 'noow'),
        (29, 'noww'), (29, 'noww'), (30, 'now'),
        (30, 'qxq'), (30, 'qowx'), (30, 'qowx'), (30, 'qxyyx'), (31, 'kqqx'),
    ])
    # 近膝从手下转向画面前方，袜面在小腿肚最宽，顺着脚背的亮面收成圆鞋尖。
    near = paint(36, [
        (17, 'sssss'), (17, 'sssuuupp'), (17, 'sssuuupppp'),
        (18, 'sssuuupppu'), (20, 'ssupppu'), (22, 'suowwn'),
        (23, 'owwwn'), (23, 'nowww'), (23, 'owww'), (23, 'noww'),
        (24, 'oww'), (24, 'qxq'), (24, 'qwwx'), (24, 'qowx'),
        (24, 'qxyyx'), (25, 'kqq'),
    ])
    return {FAR: far, NEAR: near}


def comparison(before, after):
    board = Image.new('RGB', (630, 410), '#f4f1eb')
    draw = ImageDraw.Draw(board)
    header = ImageFont.truetype('msyhbd.ttc', 22)
    label = ImageFont.truetype('msyh.ttc', 15)
    draw.text((18, 12), '桐间纱路　坐姿', font=header, fill='#34383c', anchor='lt')
    for index, (caption, frame) in enumerate((('原版', before), ('腿部优化版', after))):
        x = 17 + index * 305
        draw.rectangle((x, 55, x + 289, 352), fill='#bcc4c5')
        # 左侧是同原点全身，右侧放大相同的膝盖至鞋底区域。
        full = frame.resize((160, 224), NEAREST)
        board.paste(full, (x + 6, 82), full)
        crop = frame.crop((18, 38, 37, 54)).resize((114, 96), NEAREST)
        board.paste(crop, (x + 172, 207), crop)
        board.paste(frame, (x + 205, 107), frame)
        draw.text((x + 4, 365), caption, fill='#34383c', font=header, anchor='lt')
        draw.text((x + 167, 371), '膝盖至鞋尖 6×', fill='#5c626b', font=label, anchor='lt')
    board.save(OUTPUT / '坐姿腿部对照.png')


def main():
    original = read_ora(ORIGINAL / (BASE_NAME + '.ora'), ORIGINAL / '图层', ORIGINAL / (BASE_NAME + '.png'))
    plates = original.copy()
    plates.update(leg_layers())
    folder = OUTPUT / '图层'
    folder.mkdir(parents=True, exist_ok=True)
    for name, plate in plates.items():
        target = folder / (name + '.png')
        if name in (FAR, NEAR):
            assert plate.getchannel('A').getcolors() and set(plate.getchannel('A').getextrema()) == {0, 255}
            plate.save(target)
        else:
            copyfile(ORIGINAL / '图层' / target.name, target)
    full = composite(plates.values())
    metadata = PngInfo()
    with Image.open(ORIGINAL / (BASE_NAME + '.png')) as old_png:
        for key in ('Facing', 'SeatContact'):
            metadata.add_text(key, old_png.info[key])
    full.save(OUTPUT / (NAME + '.png'), pnginfo=metadata)
    full.resize((400, 560), NEAREST).save(OUTPUT / (NAME + '_10倍.png'))
    write_ora(OUTPUT / (NAME + '.ora'), list(plates), list(plates.values()), full)
    saved = read_ora(OUTPUT / (NAME + '.ora'), folder, OUTPUT / (NAME + '.png'))
    assert list(saved) == list(original)
    assert {key for key in original if original[key].tobytes() != saved[key].tobytes()} == {FAR, NEAR}
    before = composite(original.values())
    assert before.crop((0, 0, 40, 35)).tobytes() == full.crop((0, 0, 40, 35)).tobytes()
    assert all(full.getpixel((x, 41))[3] and not full.getpixel((x, 42))[3] for x in range(16, 23))
    comparison(before, full)
    print('40 × 56，已回读透明成图与 16 个 ORA 图层，差异仅在 03 远腿和 04 近腿。')


if __name__ == '__main__':
    main()
