"""校验正式动画与逐帧曝光。仅输出数值，无窗口。"""
from argparse import ArgumentParser
from contextlib import nullcontext
from pathlib import Path
from hashlib import sha256
import json
from PIL import Image, ImageChops, ImageStat


parser = ArgumentParser()
parser.add_argument('frames', type=Path)
parser.add_argument('dest', type=Path)
parser.add_argument('--stable', action='store_true')
args = parser.parse_args()
frames, dest = args.frames.resolve(), args.dest.resolve()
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


def patch(image, x, y, box):
    l, t, r, b = box
    return image.crop((x+l, y+t, x+r, y+b))


def luma(im):
    alpha = im.getchannel(3).point([0] * 224 + [255] * 32)
    stats = ImageStat.Stat(im, alpha)
    require(stats.count[0] > im.width * im.height // 2, '发束取样不足')
    return sum(c * w for c, w in zip(stats.mean, (.2126, .7152, .0722)))


def check_stable(i, row, image, original, fixed, hair, previous_hair):
    original.seek(i - 1)
    src = original.convert('RGBA')
    require(original.info['duration'] == row['ms'], (i, '原版表情曝光时长'))
    x, y = row['center'], row['eyeY']
    sx, sy = row['sourceX'], row['sourceY']
    # 分别覆盖双眼眼线、瞳孔与下睑。右眼外侧有刘海，分两段避开收边区。
    boxes = [(-158, -55, -33, 66), (57, -13, 140, 48), (90, 0, 158, 56)]
    for box in boxes:
        require(patch(image, x, y, box).tobytes() == patch(src, sx, sy, box).tobytes(),
                (i, '眼神像素与原版不符', box))
    # 发梢可以掠过手背，检查所有姿势下都没有被遮住的腹部与两侧。
    for box in [(0, 1024, 896, 1152), (0, 936, 95, 1024), (803, 983, 896, 1024),
                (382, 987, 516, 1024)]:
        require(image.crop(box).tobytes() == fixed.crop(box).tobytes(), (i, '前景漂移', box))
    for side, box in enumerate([(-336, -160, -266, -15), (278, -140, 351, 10)]):
        hair[side].append(luma(patch(image, x, y, box)))
        previous_hair[side].append(luma(patch(src, sx, sy, box)))
    require(hair[0][-1] > hair[1][-1] + 40, (i, '侧发光向改变'))
    # 以第一张的马赛克作统一前景，随头部遮挡逐渐减少可见面积。
    # 16 px 偏移和 6 px 模糊的下颌投影可覆盖上缘，避开投影过渡带。
    top = max(742, round(row['edgeY']) + 42)
    if top < 849:
        box = (410, top, 488, 849)
        require(image.crop(box).tobytes() == fixed.crop(box).tobytes(), (i, '遮挡底图变化'))
    if row['edgeY'] < 707:
        # 旧下颌投影的清理范围曾越过遮挡，形成横向亮带。仅检查上缘可见的曝光。
        rim = image.getchannel(1).crop((393, 716, 505, 739))
        require(rim.getextrema()[1] < 200, (i, '遮挡上缘有亮带'))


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

if args.stable:
    require({r['foregroundY'] for r in seq} == {1006}, '前景定位不固定')
    hair, previous_hair = ([], []), ([], [])

with ((Image.open(root / '循环_透明.webp') if args.stable else nullcontext()) as original,
      Image.open(dest / '单次_透明.apng') as apng,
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
            if not args.stable and 'key' in row:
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
            if args.stable:
                if i == 1:
                    fixed = rgba.copy()
                check_stable(i, row, rgba, original, fixed, hair, previous_hair)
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
            cheek = rgba.crop((365 + x, y + 78, 492 + x, y + 131))
            tint.append(ImageStat.Stat(cheek).mean[1])
            alpha = rgba.getchannel(3)
            lo, hi = round(row['edgeY']), round(row['foregroundY'])
            require(alpha.crop((408, lo - 10, 488, hi + 7)).getextrema()[0] >= 210, (i, '中心接缝'))
            require(alpha.crop((0, 1127, 896, 1152)).getextrema()[0] >= 245, (i, '底边'))
            if not args.stable and .545 <= row['p'] < 1.67:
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
        # 固定机位后眼线行程从 206 增到 284 像素，扣除额外平移再查原有跳变上限。
        track = [v - (row['eyeY'] - row['sourceY']) for v, row in zip(path, seq)] if args.stable else path
        require(min(steps(track[25:])) > -25, '回程换稿时眼线跳变')
    if args.stable:
        for label, before, after in zip(['左侧发', '右侧发'], previous_hair, hair):
            old = max(map(abs, steps(before)))
            new = max(map(abs, steps(after)))
            require(new < 3 and new < old / 3, (label, '亮度跳变', new))
            print(label, '最大相邻亮度差', round(old, 3), '→', round(new, 3))
        print('43 帧双眼核心区与原版逐像素一致，前景固定区逐帧一致')
    require(max(map(abs, steps(tint))) < 8, '随脸颊取样的亮度跳变')
    seam = delta(first, prev)
    peak = max(changes)
    require(seam < changes[-1] < changes[-2] and seam < .1 * peak, '循环接缝过大')
    print('逐帧回读通过，关键帧', [i for i, _ in keys], '单次 / 循环 1330 / 2110 毫秒')
    print('回程眼线最大步长，面颊绿色通道相邻最大差', round(-min(steps(left[25:]) + steps(right[25:])), 3), round(max(map(abs, steps(tint))), 3))
    print('首尾差、最大相邻差、回程最大相邻差', round(seam, 3), round(peak, 3), round(max(changes[once-1:]), 3))
