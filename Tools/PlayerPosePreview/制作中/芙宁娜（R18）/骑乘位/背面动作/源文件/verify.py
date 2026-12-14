"""只读检查 PNG、APNG、WebP 和 GIF，逐帧核对原始曝光。"""
from pathlib import Path
import hashlib
import json
import sys
from PIL import Image, ImageChops

frames = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
source = Path(__file__).resolve().parents[1]
table = json.loads((frames / 'frames.json').read_text(encoding='utf8'))
entries = table['frames']
once = table['once']
gifmeta = json.loads((frames / 'gif.json').read_text(encoding='utf8'))
size = (table['width'], table['height'])


def check(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def equal_visible(img, ref):
    # WebP 允许把透明度恰好为零的像素的 RGB 归零。
    diff = ImageChops.difference(img, ref)
    if diff.getchannel(3).getbbox():
        return False
    area = ref.getchannel(3).point([0] + [255] * 255)
    return all(not ImageChops.multiply(diff.getchannel(i), area).getbbox() for i in range(3))


def difference(a, b):
    # 按预乘后的颜色和透明度测接缝，忽略完全透明位置上编解码器保留的隐藏底色。
    def premultiplied(src):
        r, g, b, alpha = src.split()
        return Image.merge('RGBA', (ImageChops.multiply(r, alpha), ImageChops.multiply(g, alpha),
                                    ImageChops.multiply(b, alpha), alpha))
    accum = ImageChops.difference(premultiplied(a), premultiplied(b)).histogram()
    return sum((i % 256) * count for i, count in enumerate(accum)) / (4 * size[0] * size[1])


check(size == (896, 1152), '尺寸')
keys = [(i, d['key']) for i, d in enumerate(entries) if 'key' in d]
check([k for _, k in keys] == [0, 1, 2], '关键帧次序')
start, mid, end = [i for i, k in keys]
check(start == 0 and end < once and entries[mid]['ms'] <= 50, '落定与过渡的时序')
check(all(entries[i]['contact'] < entries[i+1]['contact'] for i in range(mid-4, end)), '下落轨迹折返')
check(all(entries[i]['contact'] > entries[i+1]['contact'] for i in range(once, len(entries)-1)), '回升轨迹折返')
check(len(entries) == len({x['rgba'] for x in entries}), '重复曝光应合并到停留时间')
check(len(entries) == len(gifmeta['indices']), '调色板帧数')

with Image.open(out / '单次_透明.apng') as apng, Image.open(out / '循环_透明.webp') as webp, Image.open(out / '循环预览.gif') as gif:
    for im, n, repeat in ((apng, once, 1), (webp, len(entries), 0), (gif, len(entries), 0)):
        check(im.is_animated and im.size == size and im.n_frames == n and im.info['loop'] == repeat, (im.format, '尺寸、帧数或循环'))
    palette = bytes.fromhex(''.join(gifmeta['colors']))
    check(gif.getpalette() == list(palette), 'GIF 全局调色板不符')
    # Pillow 会将后续 GIF 帧展开为 RGB，按统一调色板对照编码前的索引色曝光。
    first = last = None
    peak = 0
    for i, record in enumerate(entries):
        with Image.open(frames / record['file']) as ref:
            ref.load()
            check(digest(ref.tobytes()) == record['rgba'], (i, '输出帧损坏'))
            if 'key' in record:
                with Image.open(source / table['originals'][record['key']]) as anchor:
                    check(ref.tobytes() == anchor.tobytes(), (i, '原稿不一致'))
            if i < once:
                apng.seek(i)
                apng.load()
                check(apng.info['duration'] == record['ms'] and apng.convert('RGBA').tobytes() == ref.tobytes(), (i, 'APNG'))
            webp.seek(i)
            webp.load()
            rgba = webp.convert('RGBA')
            check(webp.info['duration'] == record['ms'] and equal_visible(rgba, ref), (i, 'WebP'))
            check(rgba.getpixel((40, 40))[3] == 0 and rgba.getpixel((448, 1070))[3] > 200, (i, '透明底或前景'))
            gif.seek(i)
            gif.load()
            check(gif.info['duration'] == record['ms'], (i, 'GIF 帧时长'))
            indexed = (frames / ('idx-' + record['file'][:2])).read_bytes()
            check(digest(indexed) == gifmeta['indices'][i], (i, '索引数据'))
            sample = Image.frombytes('P', size, indexed)
            sample.putpalette(palette)
            check(sample.convert('RGB').tobytes() == gif.convert('RGB').tobytes(), (i, 'GIF 像素'))
            if i == 0:
                first = rgba
            else:
                peak = max(peak, difference(last, rgba))
            last = rgba
    seam = difference(last, first)
    check(seam < 3 and seam < .2 * peak, '循环首尾变化过大')
    print('逐帧回读通过，三张原图对应帧', [i+1 for i, k in keys])
    print('单次与循环时长（毫秒）', sum(f['ms'] for f in entries[:once]), sum(f['ms'] for f in entries))
    print('末帧到首帧、相邻帧最大平均差', round(seam, 3), round(peak, 3))
