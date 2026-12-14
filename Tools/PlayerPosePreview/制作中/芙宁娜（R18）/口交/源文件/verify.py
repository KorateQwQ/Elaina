"""校验正式动画与逐帧曝光。仅输出数值，无窗口。"""
from pathlib import Path
from hashlib import sha256
import json
import sys
from PIL import Image, ImageChops, ImageStat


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


def eyelid(im, box):
    region = im.crop(box)
    red, green, _, alpha = region.split()
    mask = ImageChops.multiply(red.point([255] * 120 + [0] * 136),
                               green.point([255] * 81 + [0] * 175))
    mask = ImageChops.multiply(mask, alpha.point([0] * 128 + [255] * 128))
    weights = [mask.crop((0, y, mask.width, y + 1)).histogram()[255] for y in range(mask.height)]
    require(sum(weights) > 400, ('眼线像素不足', box))
    return box[1] + sum(i * n for i, n in enumerate(weights)) / sum(weights)


def steps(values):
    return [b - a for a, b in zip(values, values[1:])]


keys = [(i, r['key']) for i, r in enumerate(seq, 1) if 'key' in r]
require(keys == [(1, 0), (11, 1), (16, 2)], '关键姿势次序')
require(once == 26 and len(seq) == 43, '帧数')
require(len({r['rgba'] for r in seq}) == len(seq), '重复曝光')
require(len(index['indices']) == len(seq), '预览索引数')
distance = [r['edgeY'] - r['foregroundY'] for r in seq]
require(min(steps(distance[5:17])) > 0, '接近过程中折返')
require(max(steps(distance[25:])) < 0, '回程折返')
for k, expected in [('chin', 17), ('head', 18), ('shoulder', 19), ('locks', 20)]:
    require(max(range(15, once), key=lambda j: seq[j][k]) + 1 == expected, (k, '收势峰值'))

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
    left, right, tint = [], [], []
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
            require(rgba.getpixel((744, 80))[3] == 0, (i, '透明背景'))
            y = round(row['eyeY'])
            x = round(row['center'] - 440)
            left.append(eyelid(rgba, (278 + x, y - 40, 391 + x, y + 56)))
            right.append(eyelid(rgba, (505 + x, y - 36, 582 + x, y + 73)))
            patch = rgba.crop((365 + x, y + 78, 492 + x, y + 131))
            tint.append(ImageStat.Stat(patch).mean[1])
            alpha = rgba.getchannel(3)
            lo, hi = round(row['edgeY']), round(row['foregroundY'])
            require(alpha.crop((408, lo - 10, 488, hi + 7)).getextrema()[0] >= 210, (i, '中心接缝'))
            require(alpha.crop((0, 1127, 896, 1152)).getextrema()[0] >= 245, (i, '底边'))
            if .545 <= row['p'] < 1.67:
                # 中间原画上的四条黑色遮挡逐帧核对，不允许重采样后丢失。
                cover = rgba.getchannel(1).crop((394, lo, 496, hi))
                bars = [cover.crop((0, m, cover.width, m + 1)).histogram() for m in range(cover.height)]
                rows = [sum(hist[:26]) >= 80 for hist in bars]
                require(sum(val and not prev for val, prev in zip(rows, [False] + rows)) == 4, (i, '遮挡条数'))
            premul = rgba.convert('RGBa')
            if prev is None:
                first = premul
            else:
                changes.append(delta(prev, premul))
            prev = premul
            if i == once:
                require(elapsed == 1330, '单次总时长')
    require(elapsed == meta['durationMs'] == 2110, '循环总时长')
    for path in [left, right]:
        require(min(steps(path[5:18])) > 0, '眼线下行出现折返')
        require(max(steps(path[25:])) < 0, '眼线回程出现折返')
        require(min(steps(path[25:])) > -25, '回程换稿时眼线跳变')
    require(max(map(abs, steps(tint))) < 8, '随脸颊取样的亮度跳变')
    seam = delta(first, prev)
    peak = max(changes)
    require(seam < changes[-1] < changes[-2] and seam < .1 * peak, '循环接缝过大')
    print('逐帧回读通过，关键帧', [i for i, _ in keys], '单次 / 循环 1330 / 2110 毫秒')
    print('回程眼线最大步长，面颊绿色通道相邻最大差', round(-min(steps(left[25:]) + steps(right[25:])), 3), round(max(map(abs, steps(tint))), 3))
    print('首尾差、最大相邻差、回程最大相邻差', round(seam, 3), round(peak, 3), round(max(changes[once-1:]), 3))
