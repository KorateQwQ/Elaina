"""拼接隐藏 FNA 宿主的逐 tick 画面，并标注同帧地形碰撞矩形。"""
import json
from pathlib import Path
import re
from sys import argv

from PIL import Image, ImageDraw, ImageFont


root = Path(argv[1])


def frame(scene, tick):
    with Image.open(root / f'{scene}-{tick:02}.png') as image:
        return image.convert('RGB')


def page(tick):
    cells = [frame(i, tick) for i in range(4)]
    width, height = cells[0].size
    # 平地版不需要给骑乘高度留白。两行都保留原本的固定相机和地线。
    top = 64
    result = Image.new('RGB', (width * 2 + 2, height * 2 - top + 2), '#242e33')
    for i, cell in enumerate(cells):
        if i < 2:
            cell = cell.crop((0, top, width, height))
        result.paste(cell, ((i % 2) * (width + 2), (i // 2) * (height - top + 2)))
    return result.resize((result.width * 2, result.height * 2), Image.Resampling.NEAREST)


# 取最近的游戏 tick，避免浏览器把 10 ms 的 GIF 帧延长为 100 ms。
def animate(path, render):
    frames = [render(round(i * 60 / 50)) for i in range(67)]
    durations = [20] * len(frames)
    durations[-1] += 900
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=durations, loop=0, disposal=1)


animate(root / 'death.gif', page)

# 用较高的骑乘场景检查完整循环，按导帧日志中的实际腰点取景。
track = re.compile(r'([23]): (\d+) (\w+) \{X:([\d.]+) Y:([\d.]+)\}')
samples = track.findall((root / 'checks.log').read_text(encoding='utf-8-sig'))
assert len(samples) == 16, samples
review = Image.new('RGB', (8 * 172, 2 * 160), '#242e33')
for index, (scene, tick, name, x, y) in enumerate(samples):
    shot = frame(int(scene), int(tick))
    cx = round(float(x) - 800) + (109 if scene == '2' else 155)
    cy = round(float(y) - 800) + 178
    top = min(cy - 42, shot.height - 78)
    crop = shot.crop((cx - 42, top, cx + 42, top + 78))
    review.paste(crop.resize((168, 156), Image.Resampling.NEAREST), (index % 8 * 172, index // 8 * 160))
review.save(root / 'death.png')


# 直接读取同一 tick 的绘制画面与实际物理矩形，不从贴图透明度反推尺寸。
diagrams = Path(__file__).resolve().parent / '图解' / '死亡动画碰撞箱'
diagrams.mkdir(parents=True, exist_ok=True)
poses = {'Rise': '捂腹', 'Apex': '直腿', 'Fall1': '下落 1', 'Fall2': '下落 2',
         'Fall3': '下落 3', 'Impact': '触地', 'Landed': '落腿', 'Rest': '侧躺'}
outfits = ('常服', '泳装')
records = json.loads((root / 'follow.json').read_text(encoding='utf-8-sig'))
scenes = [[r for r in records if r['scene'] == scene] for scene in range(len(outfits))]
ink, panel, white, muted = '#15222c', '#22343f', '#f1f5f7', '#b6cad3'
mint, gold = '#5df4cc', '#ffcd62'
title_font = ImageFont.truetype('msyhbd.ttc', 30)
label_font = ImageFont.truetype('msyhbd.ttc', 20)
note_font = ImageFont.truetype('msyh.ttc', 17)


def caption(draw, x, y, width, record, name):
    draw.text((x + 14, y), name, fill=white, font=label_font, anchor='lm')
    draw.text((x + width - 14, y), f"{record['w']} × {record['h']} px", fill=mint, font=label_font, anchor='rm')


def marked(record, scale, crop=False):
    image = frame(f"follow-{record['scene']}", record['tick'])
    cx, cy = round(record['cx']), round(record['cy'])
    left = top = 0
    if crop:
        left, top = cx - 32, cy - 32
        image = image.crop((left, top, left + 64, top + 64))
    image = image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(image)
    # FNA 将腰点吸附到整数像素，碰撞框也在同一原生像素网格上标注。
    x, y = (round(record['x']) - left) * scale, (round(record['y']) - top) * scale
    right, bottom = x + record['w'] * scale, y + record['h'] * scale
    draw.rectangle((x - 1, y - 1, right, bottom), outline=ink, width=3)
    draw.rectangle((x, y, right - 1, bottom - 1), outline=mint, width=2)
    draw.circle(((cx - left) * scale, (cy - top) * scale), scale + 1, fill=gold, outline=ink, width=2)
    return image


def sheet(scene, outfit):
    width, gap, pad, header, label = 320, 12, 22, 84, 48
    board = Image.new('RGB', (width * 4 + gap * 3 + pad * 2, header + 2 * (width + label) + gap + pad), ink)
    draw = ImageDraw.Draw(board)
    draw.text((pad, 40), f'伊蕾娜 · {outfit}    死亡动画碰撞箱', fill=white, font=title_font, anchor='lm')
    x = board.width - pad
    draw.rectangle((x - 392, 33, x - 371, 47), outline=mint, width=2)
    draw.text((x - 359, 40), '碰撞箱宽 × 高', fill=muted, font=note_font, anchor='lm')
    draw.circle((x - 209, 40), 5, fill=gold)
    draw.text((x - 194, 40), '腰点', fill=muted, font=note_font, anchor='lm')
    draw.text((x, 40), '每格 16 px', fill=muted, font=note_font, anchor='rm')
    for index, (key, name) in enumerate(poses.items()):
        # 直腿取后仰转平的一刻，其他动作取首次出现的画面。
        samples = [r for r in scene if r['frame'] == key]
        record = samples[-1] if key == 'Apex' else samples[0]
        x = pad + index % 4 * (width + gap)
        y = header + index // 4 * (width + label + gap)
        draw.rectangle((x, y, x + width - 1, y + label - 1), fill=panel)
        caption(draw, x, y + label // 2, width, record, f'{index + 1:02}   {name}')
        board.paste(marked(record, 5, crop=True), (x, y + label))
    board.save(diagrams / f'{outfit}.png')


def follow_page(tick):
    shots = [marked(scene[tick], 2) for scene in scenes]
    width, height = shots[0].size
    result = Image.new('RGB', (width * 2 + 4, height + 46), ink)
    draw = ImageDraw.Draw(result)
    for i, shot in enumerate(shots):
        x = i * (width + 4)
        record = scenes[i][tick]
        caption(draw, x, 22, width, record, f"{outfits[i]}  /  {poses[record['frame']]}")
        result.paste(shot, (x, 46))
    return result


for scene, outfit in zip(scenes, outfits):
    sheet(scene, outfit)
animate(diagrams / '镜头跟随.gif', follow_page)
