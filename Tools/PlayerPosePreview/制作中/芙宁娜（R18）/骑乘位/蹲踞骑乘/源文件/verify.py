"""校验正式动画与逐帧曝光。仅输出数值，无窗口。"""
from pathlib import Path
from hashlib import sha256
import json
import sys
from PIL import Image, ImageChops


frames, dest = (Path(arg).resolve() for arg in sys.argv[1:])
root = Path(__file__).resolve().parents[1]
meta = json.loads((frames / 'frames.json').read_text(encoding='utf-8'))
index = json.loads((frames / 'gif.json').read_text(encoding='utf-8'))
seq = meta['frames']
size = (896, 1152)
once = meta['once']


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def same_visible(a, b):
    diff = ImageChops.difference(a, b)
    area = b.getchannel(3).point([0] + [255] * 255)
    return not diff.getchannel(3).getbbox() and all(
        not ImageChops.multiply(diff.getchannel(k), area).getbbox() for k in range(3))


def delta(a, b):
    hist = ImageChops.difference(a, b).histogram()
    return sum((i % 256) * n for i, n in enumerate(hist)) / (4 * a.width * a.height)


keys = [(i, r['key']) for i, r in enumerate(seq, 1) if 'key' in r]
require(keys == [(1, 0), (11, 1), (15, 2)], '关键姿势次序')
require(once == 26 and len(seq) == 41, '帧数')
require(len({r['rgba'] for r in seq}) == len(seq), '重复曝光')
require(len(index['indices']) == len(seq), '预览索引数')
distance = [r['contact'] - r['foreground'] for r in seq]
require(all(a < b for a, b in zip(distance[5:15], distance[6:16])), '落下折返')
require(all(a > b for a, b in zip(distance[25:40], distance[26:41])), '回升折返')
require(all(r['decoration'] == 0 for r in seq[14:]), '装饰倒放')
for k, expected in [('load', 16), ('shoulder', 17), ('head', 18), ('hair', 20)]:
    require(max(range(14, once), key=lambda j: seq[j][k]) + 1 == expected, (k, '收势峰值'))

with (Image.open(dest / '单次_透明.apng') as apng,
      Image.open(dest / '循环_透明.webp') as webp,
      Image.open(dest / '循环预览.gif') as gif):
    for im, n, loop in [(apng, once, 1), (webp, len(seq), 0), (gif, len(seq), 0)]:
        require(im.is_animated and im.size == size and im.n_frames == n, (im.format, '画幅或帧数'))
        require(im.info['loop'] == loop, (im.format, '播放模式'))
    palette = bytes.fromhex(''.join(index['colors']))
    require(gif.getpalette() == list(palette), '调色板')
    elapsed = 0
    prev = first = None
    changes = []
    tails = []
    for i, row in enumerate(seq, 1):
        require(row['startMs'] == elapsed and row['ms'] % 10 == 0, (i, '曝光时间'))
        elapsed += row['ms']
        with Image.open(frames / row['file']) as ref:
            ref.load()
            require(sha256(ref.tobytes()).hexdigest() == row['rgba'], (i, '逐帧稿'))
            if 'key' in row:
                with Image.open(root / meta['originals'][row['key']]) as key:
                    require(ref.tobytes() == key.convert('RGBA').tobytes(), (i, '原画'))
            for im in ([apng] if i <= once else []) + [webp, gif]:
                im.seek(i - 1)
                im.load()
                require(im.info['duration'] == row['ms'], (im.format, i, '停留时间'))
            if i <= once:
                require(apng.convert('RGBA').tobytes() == ref.tobytes(), (i, 'APNG'))
            rgba = webp.convert('RGBA')
            require(same_visible(rgba, ref), (i, 'WebP'))
            raw = (frames / ('idx-' + row['file'][:2])).read_bytes()
            require(sha256(raw).hexdigest() == index['indices'][i - 1], (i, 'GIF 索引'))
            indexed = Image.frombytes('P', size, raw)
            indexed.putpalette(palette)
            require(indexed.convert('RGB').tobytes() == gif.convert('RGB').tobytes(), (i, 'GIF'))
            require(rgba.getpixel((32, 218))[3] == 0, (i, '透明背景'))
            strip = rgba.crop((445, round(row['contact']) - 8, 468, 1063))
            require(strip.getchannel(3).getextrema()[0] >= 200, (i, '中心接缝'))
            require(sum(strip.getchannel(1).histogram()[:92]) > 350, (i, '原画遮挡'))
            for x in [round(row['armLeft']) + 18, round(row['armRight']) - 18, 450]:
                require(rgba.getpixel((x, 860))[3] >= 200, (i, '支撑区', x))
            premul = rgba.convert('RGBa')
            if prev is None:
                first = premul
            else:
                changes.append(delta(prev, premul))
            prev = premul
            if 30 <= i <= 35:
                brush = premul.crop((0, 577, 260, 800))
                tails.append(sum(ImageChops.subtract(brush.getchannel(2), brush.getchannel(0)).histogram()[5:]))
            if i == once:
                require(elapsed == 1400, '单次总时长')
    require(elapsed == meta['durationMs'] == 2120, '循环总时长')
    require(all(a > b for a, b in zip(tails, tails[1:])), '回程发束应逐渐收起')
    seam = delta(first, prev)
    peak = max(changes)
    require(seam < changes[-1] < changes[-2] and seam < .1 * peak, '循环接缝过大')
    print('逐帧回读通过，关键帧', [i for i, _ in keys], '单次 / 循环 1400 / 2120 毫秒')
    print('回程左侧发束面积', tails)
    print('首尾差、最大相邻差、回程最大相邻差', round(seam, 3), round(peak, 3), round(max(changes[once-1:]), 3))
