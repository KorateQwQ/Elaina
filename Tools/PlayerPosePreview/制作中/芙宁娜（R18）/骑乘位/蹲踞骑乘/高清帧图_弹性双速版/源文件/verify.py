"""检查解码后的时间、眼睑、嘴形、承重、遮挡及循环。无需显示窗口。"""
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median

from PIL import Image, ImageChops, ImageStat


def require(ok, message):
    if not ok:
        raise ValueError(message)


def face(im, row):
    # 以头部旋转中心为原点取样，避开脸部两侧发梢。闭眼时不用移位的眼线重新定位。
    theta = math.radians(row['angle'])
    scale = 1 + row['pitch'] * .019
    cs, sn = scale * math.cos(theta), scale * math.sin(theta)

    def patch(left, top, width, height):
        for y in range(top, top + height):
            v = y - 296
            for _ in range(3):
                t = max(0, min(1, (v + 80) / 235))
                v = y - 296 - row['pitch'] * (8 * t*t*(3-2*t) - 1.9)
            for x in range(left, left + width):
                u = x - 425
                yield im.getpixel((round(row['center']+cs*u-sn*v), round(row['eyeY']+sn*u+cs*v)))

    def iris(box):
        return sum(b-r > 46 and b > 106 and g < 194 for r, g, b, _ in patch(*box))

    mouth = sum(r < 189 and g < 141 for r, g, b, _ in patch(415, 373, 52, 45))
    return iris((314, 293, 67, 51)), iris((473, 265, 66, 38)), mouth


def arc(im, row, center):
    # 110 px 弦长，三处分别取九列的描线中位数。Y 向下，数值越小越平。
    def edge(x):
        samples = []
        top = round(1014 - row['lift'])
        for u in range(x-4, x+5):
            for y in range(top, top+44):
                _, green, _, alpha = im.getpixel((u, y))
                if green < 117 and alpha > 216:
                    samples.append(y)
                    break
        require(len(samples) >= 5, (row['n'], x, '下缘描线不足'))
        return median(samples)

    return edge(center) - (edge(center - 55) + edge(center + 55)) / 2


def spread(im, row):
    y = round(893 - row['lift'])

    def line(start, stop):
        return median(x for x in range(start, stop) for v in range(y-2, y+3)
                      if im.getpixel((x, v))[1] < 116 and im.getpixel((x, v))[3] > 218)

    return line(523, 642) - line(288, 390)


def verify(root):
    folder, preview = root/'逐帧', root/'试播'
    meta = json.loads((folder/'frames.json').read_text(encoding='utf-8'))
    rows = meta['frames']
    require((meta['width'], meta['height'], meta['once'], meta['durationMs']) == (896, 1152, 26, 1060), '时间轴')
    require(len(rows) == meta['frameCount'] == len({f['rgba'] for f in rows}) == 41, '帧数或重复帧')
    require([r['n'] for r in rows if 'key' in r] == [1,11,13,14,15,16,18,20,23,26,33], '关键帧次序')
    require(len(list(folder.glob('*.png'))) == 41 and len(list((root/'关键帧').glob('*.png'))) == 11, '帧图数量')
    old = Path(__file__).resolve().parents[2]/'高清帧图_落定版'/'逐帧'
    elapsed = gif_elapsed = 0
    faces, arcs, widths = {}, {}, {}
    with (Image.open(preview/'循环_透明.webp') as webp, Image.open(preview/'单次_透明.apng') as once,
          Image.open(preview/'循环预览.gif') as gif):
        for clip, count, loop in [(webp,41,0), (once,26,1), (gif,41,0)]:
            require(clip.size == (896,1152) and clip.n_frames == count and clip.info['loop'] == loop, clip.format)
        for n, row in enumerate(rows, 1):
            require((row['n'],row['startMs'],row['gifStartMs']) == (n,elapsed,gif_elapsed), (n,'时间轴'))
            require(row['ms'] >= 11 and row['gifMs'] >= 20, (n, '过短曝光'))
            if n == 15:
                require(elapsed == gif_elapsed == 320, '首次接触时刻')
            for clip in [webp,gif] + ([once] if n <= 26 else []):
                clip.seek(n-1)
                clip.load()
                require(clip.info['duration'] == row['gifMs' if clip is gif else 'ms'], (n,clip.format,'曝光'))
            elapsed += row['ms']
            gif_elapsed += row['gifMs']
            if n == 26:
                require(elapsed == gif_elapsed == 700, '收势时刻')
            im = webp.convert('RGBA')
            file = folder/row['file']
            with Image.open(file) as ref, Image.open(old/row['file']) as base:
                require(ref.mode == 'RGBA' and sha256(ref.tobytes()).hexdigest() == row['rgba'], (n,'PNG'))
                if 'key' in row:
                    require(file.read_bytes() == (root/'关键帧'/(row['key']+'.png')).read_bytes(), (n,'关键稿'))
                if n <= 26:
                    require(once.convert('RGBA').tobytes() == ref.tobytes(), (n,'APNG'))
                alpha = im.getchannel('A')
                visible = alpha.point([0]+[255]*255)
                diff = ImageChops.difference(im.convert('RGB'), ref.convert('RGB'))
                require(alpha.tobytes() == ref.getchannel('A').tobytes() and
                        not ImageChops.multiply(diff, visible.convert('RGB')).getbbox(), (n,'WebP 可见像素'))
                matte = Image.new('RGB', im.size, (33,35,51))
                matte.paste(im, mask=alpha)
                error = ImageStat.Stat(ImageChops.difference(matte, gif.convert('RGB'))).mean
                require(max(error) < 4, (n, 'GIF 色差或顺序', error))
                # 无损 WebP 可舍弃全透明区的隐藏 RGB。原画保护区在两套 PNG 之间逐字节比较。
                for box in [(400,900,520,1111), (0,1112,896,1152), (0,540,896,800)]:
                    require(ref.crop(box).tobytes() == base.crop(box).tobytes(), (n,'遮挡、腕部或上身',box))
                if n in (1,40,41):
                    require(ref.tobytes() == base.tobytes(), (n, '循环接缝'))
                if 15 <= n <= 29:
                    require(alpha.crop((215,935,707,1110)).getextrema()[0] >= 224, (n, '接触裂缝'))
                if n in (14,15,16,17,18,20,23,26):
                    arcs[n] = [arc(im,row,x) for x in (312,605)]
                    widths[n] = spread(im,row)
            faces[n] = face(im, row)
    require(elapsed == gif_elapsed == 1060, '循环时长')
    for k in range(2):
        require(faces[1][k] > faces[12][k] > faces[14][k] > 0, '闭眼过渡')
        require(max(faces[n][k] for n in range(15,21)) <= 4, '闭合时虹膜残留')
        require(faces[20][k] < faces[23][k] < faces[26][k] < faces[37][k], '重新睁眼')
        require(arcs[14][k] > 7 and arcs[14][k] > arcs[15][k] > arcs[16][k] <= 1.5, '落定压缩')
        require(arcs[16][k] < arcs[18][k] < arcs[20][k] and 2 < arcs[26][k] < arcs[20][k], '回弹和落定')
    require(faces[18][2] > faces[16][2] > faces[15][2] > faces[1][2] and faces[18][2] > 2*faces[26][2], '嘴形变化')
    require(widths[17] > widths[15] > widths[20] and widths[17]-widths[20] > 20, '横向展宽')
    print('回读通过，透明循环与 GIF 均为 41 帧 1060 ms，单次 APNG 为 26 帧 700 ms')
    print('两侧弧高 px', arcs, '横向间距 px', widths)
    print('双眼虹膜与嘴形取样面积', {n:faces[n] for n in [1,13,16,18,23,26,37]})


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
