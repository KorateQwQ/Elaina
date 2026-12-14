"""导出向右捂腹受击单帧。手修独立图层后可用 --from-layers 重组。"""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1]
PREVIEW = CHARACTER.parents[1]
OUT = CHARACTER / '受击动作'
STEM = '伊蕾娜_向右受击_捂腹'
SIZE = (40, 56)
COLORS = {
    'W': 'edf0f3', 'h': 'c2c8cf', 'm': 'a1a9b2', 'n': '808b97', 'b': '606a74',
    'P': 'fee9dd', 'p': 'ecbca9', 't': 'd8a08b', 'r': 'b86969',
    'K': '2d2934', 'D': '3e3847', 'V': '4e4659', 'l': '7c6c80', 'L': '978b9a',
    'c': 'b0a5b3', 'C': 'c9c0cc', 'I': 'f7f7f2', 'i': 'd0d0d0',
    'G': 'edc982', 'g': 'd8b97d', 'a': 'ab8f56', 'o': '8e723a',
    'R': 'cb8eb1', 'u': 'a16687', 'k': '804967',
}
INK = {key: (*bytes.fromhex(value), 255) for key, value in COLORS.items()}


def paint():
    layers = {}
    for line in (HERE / '捂腹.pixels').read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):
            continue
        if line.startswith('['):
            name, first_y = line[1:].split('] ')
            if name not in layers:
                layers[name] = Image.new('RGBA', SIZE)
            y = int(first_y)
            continue
        left, row = line.split()
        x = int(left)
        if not (0 <= y < SIZE[1] and 0 <= x <= SIZE[0] - len(row)):
            raise ValueError(f'{name} 第 {y} 行超出画布 {line}')
        for column, key in enumerate(row, x):
            if key != '.':
                layers[name].putpixel((column, y), INK[key])
        y += 1
    return layers


def read_rgba(path):
    with Image.open(path) as image:
        return image.convert('RGBA')


def save_review(frame):
    reference = CHARACTER.parent / '桐间纱路/受击动作/桐间纱路_向右受击.png'
    board = Image.new('RGB', (532, 388), '#edf0ec')
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype('msyh.ttc', 17)
    for x, label, sprite in ((12, '纱路 · 动作参考', read_rgba(reference)),
                             (280, '伊蕾娜 · 捂腹受击', frame)):
        panel = Image.new('RGB', SIZE, '#92a1a3')
        panel.paste(sprite, mask=sprite.getchannel('A'))
        board.paste(panel.resize((240, 336), Image.Resampling.NEAREST), (x, 10))
        draw.line((x, 346, x + 239, 346), fill='#79898a')
        draw.text((x + 120, 366), label, font=font, anchor='mm', fill='#354042')
    board.save(OUT / '捂腹受击对照.png')


def export(from_layers):
    folder = OUT / '图层'
    layers = paint()
    if from_layers:
        layers = {name: read_rgba(folder / f'{name}.png') for name in layers}
    folder.mkdir(parents=True, exist_ok=True)
    merged = Image.new('RGBA', SIZE)
    for name, layer in layers.items():
        assert layer.size == SIZE and layer.getbbox(), name
        assert not any(layer.getchannel('A').histogram()[1:255]), name
        if not from_layers:
            layer.save(folder / f'{name}.png')
        merged.alpha_composite(layer)
    merged.save(OUT / f'{STEM}.png')
    write_ora = run_path(str(PREVIEW / '跑步研究/爱丽丝五帧审稿/build.py'))['ora']
    write_ora(OUT / f'{STEM}.ora', list(layers), list(layers.values()), merged)
    save_review(merged)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--from-layers', action='store_true')
    export(parser.parse_args().from_layers)
