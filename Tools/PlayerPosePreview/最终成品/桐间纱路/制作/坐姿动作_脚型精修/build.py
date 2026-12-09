"""在纱路腿部优化稿上修整白袜和膝形，并从同一修整稿另画内八脚位。"""
from pathlib import Path
from runpy import run_path
from shutil import copyfile

from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1]
SOURCE = CHARACTER / '坐姿动作_腿部优化'
SOURCE_NAME = '桐间纱路_向右坐姿_腿部优化'
OUTPUT = CHARACTER / '坐姿动作_脚型精修'
previous = run_path(str(HERE.parent / '坐姿动作_腿部优化/build.py'))
FAR, NEAR = previous['FAR'], previous['NEAR']
paint, composite = previous['paint'], previous['composite']
read_ora, write_ora = previous['read_ora'], previous['write_ora']
NN = Image.Resampling.NEAREST


def replace_rows(image, start, rows):
    plate = image.copy()
    plate.paste((0, 0, 0, 0), (0, start, image.width, start + len(rows)))
    return paint(start, rows, plate)


def clean_legs(original):
    # 裙边盖住膝头。袜口的肤色接回腿面，小腿上的半暗面顺着同一侧收向脚踝。
    far = replace_rows(original[FAR], 38, [
        (22, 'sssuuupppu'), (23, 'ssuuupppu'), (25, 'ssupppuo'), (27, 'supoww'),
        (28, 'nooww'), (28, 'nooww'), (29, 'noow'), (29, 'noww'),
        (29, 'noww'), (30, 'oww'),
    ])
    near = replace_rows(original[NEAR], 39, [
        (18, 'sssuuuppp'), (20, 'ssuuppuo'), (22, 'soowww'), (23, 'oowww'),
        (23, 'owww'), (23, 'owww'), (23, 'owww'), (24, 'oww'),
    ])
    return {FAR: far, NEAR: near}


def turned_in(clean):
    # 两膝先靠拢，小腿向各自外侧放松。从踝部搭扣到外底，鞋背亮面随鞋尖转向内侧。
    far = replace_rows(clean[FAR], 43, [
        (29, 'nooww'), (29, 'nowww'), (30, 'noow'), (31, 'ooww'), (32, 'oww'),
        (32, 'xyq'), (31, 'xwwq'), (30, 'xwwoq'), (29, 'xyyxq'), (29, 'xqqk'),
    ])
    near = replace_rows(clean[NEAR], 43, [
        (23, 'owww'), (22, 'owww'), (22, 'owww'), (22, 'oww'),
        (22, 'qxq'), (22, 'qwwx'), (22, 'qowwx'), (23, 'qxyyx'), (24, 'kqqx'),
    ])
    return {FAR: far, NEAR: near}


def export(original, legs, label, metadata):
    name = '桐间纱路_向右坐姿_' + label
    folder = OUTPUT / label
    separate = folder / '图层'
    separate.mkdir(parents=True, exist_ok=True)
    plates = original | legs
    for layer_name, plate in plates.items():
        target = separate / (layer_name + '.png')
        if layer_name in legs:
            plate.save(target)
        else:
            copyfile(SOURCE / '图层' / target.name, target)
    full = composite(plates.values())
    full.save(folder / (name + '.png'), pnginfo=metadata)
    write_ora(folder / (name + '.ora'), list(plates), list(plates.values()), full)
    read_ora(folder / (name + '.ora'), separate, folder / (name + '.png'))
    return full


def previews(frames):
    board = Image.new('RGB', (548, 442), '#f4f0e8')
    draw = ImageDraw.Draw(board)
    label = ImageFont.truetype('msyhbd.ttc', 22)
    small = ImageFont.truetype('msyh.ttc', 13)

    def stamp(image, left, top, zoom):
        scaled = image.resize((zoom * image.width, zoom * image.height), NN)
        board.paste(scaled, (left, top), scaled)

    for i, (name, frame) in enumerate(frames.items()):
        x = 16 + 268 * i
        draw.text((x + 1, 15), name, font=label, fill='#343944', anchor='lt')
        draw.rectangle((x, 51, x + 246, 280), fill='#b9c1c3')
        stamp(frame, x + 44, 49, 4)
        draw.rectangle((x, 290, x + 246, 402), fill='#cbd0d0')
        stamp(frame.crop((18, 37, 36, 54)), x + 24, 295, 6)
        stamp(frame, x + 168, 317, 1)
        draw.text((x + 43, 412), '腿部 6×', font=small, fill='#4f5961', anchor='lt')
        draw.text((x + 170, 412), '原尺寸', font=small, fill='#4f5961', anchor='lt')
    board.save(OUTPUT / '两版坐姿对照.png')


def main():
    reference_png = SOURCE / (SOURCE_NAME + '.png')
    original = read_ora(SOURCE / (SOURCE_NAME + '.ora'), SOURCE / '图层', reference_png)
    metadata = PngInfo()
    with Image.open(reference_png) as source:
        for key in ('Facing', 'SeatContact'):
            metadata.add_text(key, source.info[key])
    clean = clean_legs(original)
    inward = turned_in(clean)
    for name, strap in [(NEAR, 47), (FAR, 48)]:
        box = (0, strap, 40, 56)
        assert clean[name].crop(box).tobytes() == original[name].crop(box).tobytes()
        assert inward[name].crop((0, 0, 40, 43)).tobytes() == clean[name].crop((0, 0, 40, 43)).tobytes()
    frames = {'非内八修整': export(original, clean, '非内八修整', metadata),
              '内八': export(original, inward, '内八', metadata)}
    previews(frames)


if __name__ == '__main__':
    main()
