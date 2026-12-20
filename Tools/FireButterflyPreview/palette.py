"""只拼接 FNA 的燕尾栏。取原对照动图 0.26 秒处的第 008 号原帧。"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

out = Path(sys.argv[1])
count = int((out / 'count.txt').read_text())
reference = 8
columns = [('Blue', '燕尾  ·  参考蓝'), ('Red', '燕尾  ·  旧版火红'), ('Ember', '燕尾  ·  正式轻透红')]
font = ImageFont.truetype('msyh.ttc', 17)


def read(name, frame):
    with Image.open(out / name / f'{frame}.png') as source:
        return source.crop((source.width // 2, 0, source.width, source.height))


def join(index, detail=False):
    sheet = Image.new('RGB', (480 * len(columns), 728 if detail else 432))
    ink = ImageDraw.Draw(sheet, 'RGBA')
    for n, (name, title) in enumerate(columns):
        frame = read(name, f'{index:03}').convert('RGB')
        x = n * 480
        sheet.paste(frame, (x, 0))
        ink.text((x + 23, 17), title, font=font, fill=(240, 245, 255, 225))
        if detail:
            # 同一块 160×120 区域等比放大，直接看前后翅、亮边和尾丝，不作单独调色。
            crop = frame.crop((153, 140, 313, 260)).resize((480, 360), Image.Resampling.BILINEAR)
            sheet.paste(crop, (x, 368))
            ink.line((x, 367, x + 479, 367), fill=(205, 220, 255, 80))
        if n:
            ink.line((x, 0, x, sheet.height), fill=(205, 220, 255, 64))
    return sheet


mask = read('Blue', 'raw').getchannel('A')
if sum(mask.histogram()[1:255]) < 1000:
    raise ValueError('缺少半透明燕尾')
area = mask.point(lambda a: 255 if a else 0)
for name, _ in columns:
    if ImageChops.difference(mask, read(name, 'raw').getchannel('A')).getbbox():
        raise ValueError(f'{name}: 翼形或覆盖率不一致')
    # 左栏是同位置的空背景。只统计蝶翼覆盖处的灰度增量，不把外围光晕或天空算入。
    with Image.open(out / name / f'{reference:03}.png') as scene:
        half = scene.width // 2
        sky = scene.crop((0, 0, half, scene.height)).convert('L')
        wings = scene.crop((half, 0, scene.width, scene.height)).convert('L')
        delta = ImageStat.Stat(wings, area).mean[0] - ImageStat.Stat(sky, area).mean[0]
        print(f'{name}: mean grayscale above sky = {delta:.1f} / 255')
mask.save(out / 'alpha.png')
join(reference, detail=True).save(out / 'same-frame.png')
frames = [join((reference + i) % count) for i in range(count)]
frames[0].save(out / 'same-flight.webp', save_all=True, append_images=frames[1:], lossless=True, method=2,
               duration=[(33, 33, 34)[i % 3] for i in range(count)], loop=0)
