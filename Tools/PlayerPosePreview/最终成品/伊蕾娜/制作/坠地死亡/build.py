"""在 Tools 内导出伊蕾娜的倒地动作。手改图层 PNG 后用 --from-layers 重组。"""

from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1]
PREVIEW = CHARACTER.parents[1]
OUT = CHARACTER / '坠地死亡'
SIZE = (56, 40)
FRAMES = ('躺地', '侧躺')

# 取自画师的无帽常服。按材质依次为银发、肤色、外袍与内衬、白衬衣、领结与发环、靴子。
COLORS = {
    'H': 'edf0f3', 'h': 'c2c8cf', 's': 'a1a9b2', 'b': '808b97', 'c': '606a74',
    'P': 'fee9dd', 'p': 'ecbca9', 't': 'd8a08b', 'r': 'b86969',
    'k': '2d2934', 'd': '3e3847', 'v': '4e4659', 'l': '7c6c80', 'm': '978b9a',
    'a': 'b0a5b3', 'C': 'c9c0cc', 'i': 'f7f7f2', 'w': 'd0d0d0', 'n': 'b2b2b2',
    'G': 'd8b97d', 'g': 'ab8f56', 'o': '8e723a', 'L': 'edc982', 'T': 'ceae6e',
    'R': 'cb8eb1', 'u': 'a16687', 'q': '804967',
}
INK = {key: (*bytes.fromhex(rgb), 255) for key, rgb in COLORS.items()}


def read_layers(path, size=SIZE, ink=INK):
    """[图层名] y 指定起始行，每个 x 色串画一行，点表示透出下层。"""
    layers = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):
            continue
        if line.startswith('['):
            name, first_row = line[1:].split('] ')
            if name not in layers:
                layers[name] = Image.new('RGBA', size)
            y = int(first_row)
            continue
        left, row = line.split()
        x = int(left)
        assert 0 <= y < size[1] and 0 <= x < x + len(row) <= size[0], (path, name, line)
        for col, key in enumerate(row, x):
            if key != '.':
                layers[name].putpixel((col, y), ink[key])
        y += 1
    return layers


def vertical_strip(top, bottom):
    sheet = Image.new('RGBA', (SIZE[0], SIZE[1] * 2))
    sheet.paste(top, (0, 0))
    sheet.paste(bottom, (0, SIZE[1]))
    return sheet


def review(frames):
    reference = CHARACTER.parent / '桐间纱路/坠地死亡/桐间纱路_坠落与着地.png'
    with Image.open(reference) as strip:
        assert strip.size == (56, 120)
        syaro = [strip.convert('RGBA').crop((0, y, 56, y + 40)) for y in (40, 80)]

    board = Image.new('RGB', (808, 354), '#f1eee8')
    draw = ImageDraw.Draw(board)
    title = ImageFont.truetype('msyhbd.ttc', 20)
    label = ImageFont.truetype('msyh.ttc', 16)
    for x, caption in zip((111, 458), ('躺地　屈膝触地', '侧躺　收手定格'), strict=True):
        draw.text((x, 11), caption, font=title, fill='#354340')
    for y, character, row in ((47, '伊蕾娜', frames), (204, '桐间纱路', syaro)):
        draw.text((97, y + 84), character, font=label, fill='#354340', anchor='rm')
        for x, frame in zip((111, 458), row, strict=True):
            # 只在对照图裁去头顶留空。四格采用相同的 6× 最近邻和地线。
            panel = Image.new('RGB', (56, 24), '#95a6a3')
            sprite = frame.crop((0, 17, 56, 40))
            panel.paste(sprite, (0, 0), sprite)
            ImageDraw.Draw(panel).line((0, 23, 55, 23), fill='#70847e')
            board.paste(panel.resize((336, 144), Image.Resampling.NEAREST), (x, y))
    board.save(OUT / '倒地姿势对照.png')


def main(from_layers=False):
    folder = OUT / '图层'
    if from_layers:
        sheets = {}
        for path in sorted(folder.glob('*.png')):
            with Image.open(path) as image:
                sheets[path.stem] = image.convert('RGBA')
        if not sheets:
            raise FileNotFoundError(f'找不到独立图层 PNG：{folder}')
    else:
        flat, side = [read_layers(HERE / f'{pose}.pixels') for pose in FRAMES]
        assert flat.keys() == side.keys()
        sheets = {name: vertical_strip(flat[name], side[name]) for name in sorted(flat)}

    width, height = SIZE
    strip = Image.new('RGBA', (width, height * len(FRAMES)))
    for name, sheet in sheets.items():
        if sheet.size != strip.size:
            raise ValueError(f'{name} 图层尺寸应为 {strip.size}，实际为 {sheet.size}')
        strip.alpha_composite(sheet)
    frames = [strip.crop((0, i * height, width, (i + 1) * height)) for i in range(len(FRAMES))]
    assert all(frame.getbbox() and frame.getbbox()[3] == height for frame in frames)

    if not from_layers:
        folder.mkdir(parents=True, exist_ok=True)
        for name, sheet in sheets.items():
            sheet.save(folder / f'{name}.png')
    write_ora = run_path(str(PREVIEW / '跑步研究/爱丽丝五帧审稿/build.py'))['ora']
    write_ora(OUT / '伊蕾娜_倒地.ora', list(sheets), list(sheets.values()), strip)
    strip.save(OUT / '伊蕾娜_倒地.png')
    for pose, frame in zip(FRAMES, frames, strict=True):
        frame.save(OUT / f'伊蕾娜_{pose}.png')
    review(frames)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--from-layers', action='store_true', help='从已有的图层 PNG 重组单帧、帧条和 ORA')
    main(parser.parse_args().from_layers)
