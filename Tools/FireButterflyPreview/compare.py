"""给 FNA 并排原帧加对照标记，保留底排 1:1 采样，导出循环动画。"""
from pathlib import Path
import sys
from PIL import Image, ImageChops, ImageDraw, ImageFont

out = Path(sys.argv[1])
count = int((out / 'count.txt').read_text())
font = ImageFont.truetype('msyh.ttc', 17)
small = ImageFont.truetype('segoeui.ttf', 13)


def load(folder, i):
    with Image.open(out / folder / f'{i:03}.png') as frame:
        return frame.convert('RGB')


def label(frame, samples):
    draw = ImageDraw.Draw(frame, 'RGBA')
    half, h = frame.width // 2, frame.height
    draw.line((half, 0, half, h), fill=(205, 220, 255, 38))
    for x, title in [(0, 'A    原版圆翼'), (half, 'B    新版燕尾')]:
        draw.text((x + 23, 17), title, font=font, fill=(240, 245, 255, 225))
        if samples:
            draw.line((x + 22, h - 74, x + half - 22, h - 74), fill=(205, 220, 255, 40))
            draw.text((x + 22, h - 48), '1:1', font=small, fill=(215, 227, 255, 175))
    return frame


def export(folder, name):
    samples = folder != 'swarm'
    first = load(folder, 0)
    half, h = first.width // 2, first.height
    diff = ImageChops.difference(first.crop((0, 0, half, h)), first.crop((half, 0, 2*half, h)))
    if not diff.crop((0, 0, half, h - 74)).getbbox() or (samples and not diff.crop((0, h - 74, half, h)).getbbox()):
        raise ValueError(f'{name}: 两个轮廓没有差别')
    motion = ImageChops.difference(first, load(folder, count // 3))
    if not all(motion.crop((x, 0, x + half, h - 74)).getbbox() for x in (0, half)):
        raise ValueError(f'{name}: 缺少扇翅动作')

    # 两列共用一张调色板，避免翼缘随帧闪色。静帧直接保留 FNA 的真彩色。
    label(first, samples).save(out / (name + '.png'))
    colors = set()
    for j in range(4):
        frame = label(load(folder, j * count // 8), samples)
        colors.update(c for _, c in frame.getcolors(frame.width * h))
    # 不让夜空占满色表。各色取一次，再补少量按实际面积加权的背景样本。
    side = round((len(colors) / 3) ** .5)
    thumbnail = first.resize((side, side))
    sample = Image.new('RGB', (len(colors) + side*side, 1))
    sample.putdata(sorted(colors) + [c for n, c in thumbnail.getcolors(side*side) for _ in range(n)])
    palette = sample.quantize(colors=256)
    frames = [label(load(folder, i), samples).quantize(palette=palette, dither=Image.Dither.NONE) for i in range(count)]
    frames[0].save(out / (name + '.gif'), save_all=True, append_images=frames[1:], loop=0,
                   duration=[(30, 30, 40)[i % 3] for i in range(count)], optimize=False, disposal=1)


with Image.open(out / 'without-bloom.png') as unlit:
    pen = unlit.getchannel('R')
    light = ImageChops.subtract(load('frames', 0).getchannel('R'), pen)
    outside = pen.point(lambda v: 255 if v == pen.getpixel((0, 0)) else 0)
    if sum(ImageChops.multiply(light, outside).histogram()[5:]) < 100:
        raise ValueError('缺少蝶翼轮廓外的 KL Bloom')
export('frames', 'fire')
export('closeup', 'moonlight')
export('swarm', 'swarm')
print(f'{count} frames per comparison: {out}')
