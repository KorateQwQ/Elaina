"""对齐眼线，左边为原版，右边为固定前景版。"""
from pathlib import Path
import json
import sys
from PIL import Image


def eyes(image, x, y):
    crop = image.convert('RGBA').crop((x-396, y-212, x+396, y+112))
    tile = Image.new('RGB', crop.size, matte)
    tile.paste(crop, mask=crop.getchannel(3))
    return tile.resize((440, 180), Image.Resampling.LANCZOS)


frames, dest = map(Path, sys.argv[1:])
root = Path(__file__).resolve().parents[1]
seq = json.loads((frames / 'frames.json').read_text(encoding='utf-8'))['frames']
matte = (33, 35, 51)
preview = []
with (Image.open(root / '循环_透明.webp') as before, Image.open(dest / '循环_透明.webp') as after):
    for index, row in enumerate(seq):
        before.seek(index)
        after.seek(index)
        frame = Image.new('RGB', (882, 180), matte)
        frame.paste(eyes(before, row['sourceX'], row['sourceY']), (0, 0))
        frame.paste(eyes(after, row['center'], row['eyeY']), (442, 0))
        preview.append(frame)

file = dest / '眼神与光影对比.webp'
preview[0].save(file, save_all=True, append_images=preview[1:], loop=0, lossless=True,
                duration=[row['ms'] for row in seq], method=3)
with Image.open(file) as result:
    if result.n_frames != len(seq) or result.info['loop'] != 0 or result.size != preview[0].size:
        raise ValueError('对比动图的帧数、循环或画幅不符')
    for index, expected in enumerate(preview):
        result.seek(index)
        if result.convert('RGB').tobytes() != expected.tobytes() or result.info['duration'] != seq[index]['ms']:
            raise ValueError(f'对比动图第 {index+1} 帧画面或时长不符')
print(file.name, file.stat().st_size)
