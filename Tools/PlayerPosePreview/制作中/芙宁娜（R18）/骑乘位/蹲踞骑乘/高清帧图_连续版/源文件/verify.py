"""从成品回读位移、接缝、表情、接触弧和六轮视频的时序。"""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageChops, ImageStat


measure = run_path(str(Path(__file__).resolve().parents[2]/'高清帧图_弹性双速版'/'源文件'/'verify.py'))
require, face, arc, spread = (measure[name] for name in ('require', 'face', 'arc', 'spread'))


def change(a, b):
    means = ImageStat.Stat(ImageChops.difference(a, b)).mean
    return sum(means) / len(means)


def marker(im):
    # 与落定版使用相同的下缘暗色标记。取连续四行的起点，排除孤立描线。
    stripe = im.getchannel('G').crop((432, 908, 480, 1111))
    hits = [y+908 for y in range(stripe.height)
            if sum(stripe.crop((0, y, 48, y+1)).histogram()[:109]) > 18]
    return next(a for a, b in zip(hits, hits[3:]) if b == a+3)


def check_motion(positions, changes):
    steps = [b-a for a, b in zip(positions, positions[1:] + positions[:1])]
    require(max(map(abs, steps)) <= 11, '下缘单步位移过大')
    require(max(abs(a-b) for a, b in zip(steps, steps[1:] + steps[:1])) <= 4, '突然变速')
    require(all(v > 0 for v in steps[:22]) and all(v < 0 for v in steps[22:-1]), '行程中停顿或反向')
    require(max(positions)-min(positions) >= 130, '行程缩短')
    require(min(changes) > 2 and max(changes) < 11, '相邻画面近乎静止或跳变')
    require(abs(changes[-1] - (changes[0]+changes[-2])/2) < 1, '循环接缝与前后速度不符')
    print('下缘最大步长', max(map(abs, steps)), 'px，接缝周围相邻帧平均差',
          [round(v, 2) for v in (changes[-2], changes[-1], changes[0])])


def verify_animation(root):
    png, preview = root/'逐帧', root/'试播'
    timeline = json.loads((png/'frames.json').read_text(encoding='utf-8'))
    rows = timeline['frames']
    require(timeline['frameCount'] == timeline['once'] == len(rows) == 53, '帧数量')
    require(timeline['durationMs'] == 1060 and len({r['rgba'] for r in rows}) == 53, '时长或重帧')
    require(len(list(png.glob('*.png'))) == 53 and len(list((root/'关键帧').glob('*.png'))) == 12, '导出目录')
    positions, changes, gaps, reference = [], [], [], []
    eyes, arcs, widths = {}, {}, {}
    with (Image.open(preview/'循环_透明.webp') as webp, Image.open(preview/'循环预览.gif') as gif,
          Image.open(preview/'单次_透明.apng') as apng):
        for clip in (webp, gif, apng):
            require(clip.size == (896,1152) and clip.n_frames == 53 and clip.info['loop'] == int(clip is apng), clip.format)
        for n, row in enumerate(rows, 1):
            require((row['n'], row['startMs'], row['ms']) == (n, 20*(n-1), 20), (n, '时间轴'))
            for clip in (webp, gif, apng):
                clip.seek(n-1)
                clip.load()
                require(clip.info['duration'] == 20, (n,clip.format,'帧时长'))
            file = png/row['file']
            with Image.open(file) as image:
                require(sha256(image.tobytes()).hexdigest() == row['rgba'], (n,'逐帧图'))
                require(image.tobytes() == apng.convert('RGBA').tobytes(), (n,'APNG'))
                if 'key' in row:
                    require(file.read_bytes() == (root/'关键帧'/(row['key']+'.png')).read_bytes(), (n,'关键稿'))
                im = webp.convert('RGBA')
                alpha = im.getchannel('A')
                diff = ImageChops.difference(im.convert('RGB'), image.convert('RGB'))
                visible = alpha.point([0]+[255]*255).convert('RGB')
                require(alpha.tobytes() == image.getchannel('A').tobytes() and
                        not ImageChops.multiply(diff,visible).getbbox(), (n,'WebP 可见像素'))
            matte = Image.new('RGB', im.size, (33,35,51))
            matte.paste(im, mask=alpha)
            require(change(matte, gif.convert('RGB')) < 4, (n, 'GIF 帧序或颜色'))
            reference.append(matte.resize((224,288), Image.Resampling.BOX))
            premul = im.convert('RGBa')
            if n == 1:
                first = premul
                fixed = im.crop((0,1112,896,1152)).tobytes()
            else:
                changes.append(change(previous, premul))
            previous = premul
            require(im.crop((0,1112,896,1152)).tobytes() == fixed, (n,'腕部漂移'))
            require(alpha.crop((433,920,480,1100)).getextrema()[0] >= 224, (n,'中央遮挡'))
            gap = alpha.crop((215,935,707,1110))
            gaps.append(sum(gap.histogram()[:128]))
            if 19 <= n <= 28:
                require(gap.getextrema()[0] >= 224, (n,'接触透明缝'))
            positions.append(marker(im))
            eyes[n] = face(im,row)
            if n in (17,19,23,24,27,30):
                arcs[n] = [arc(im,row,x) for x in (312,605)]
                widths[n] = spread(im,row)
    changes.append(change(previous, first))
    check_motion(positions, changes)
    require(all(b < a for a,b in zip(gaps[:18],gaps[1:19])) and
            all(b > a for a,b in zip(gaps[27:],gaps[28:])), '接触间隙折返')
    for i in (0,1):
        require(eyes[1][i] > eyes[17][i] > eyes[20][i] > eyes[23][i] == 0, '眼睑闭合')
        require(eyes[27][i] < eyes[31][i] < eyes[43][i], '重新睁眼')
        require(arcs[17][i] > arcs[19][i] > arcs[23][i] <= 1.5 and
                arcs[23][i] < arcs[27][i] < arcs[30][i], '接触弧度')
    require(widths[24] > widths[23] > widths[19] and widths[24]-widths[30] > 25, '展宽与回弹')
    require(eyes[26][2] > eyes[23][2] > eyes[19][2], '嘴形相位')
    print('53 帧，1060 ms，三种格式核对通过。承重两侧弧高', arcs)
    return reference


def verify_video(root, reference, ffmpeg, ffprobe):
    file = str(root/'试播'/'连续六轮_50fps.mp4')
    info = json.loads(subprocess.check_output([ffprobe, '-v','error','-select_streams','v:0',
        '-show_entries','stream=width,height,duration:frame=best_effort_timestamp_time','-of','json',file]))
    stream, frames = info['streams'][0], info['frames']
    require((stream['width'],stream['height'],float(stream['duration']),len(frames)) == (896,1152,6.36,318), '视频尺寸或时长')
    require(all(float(f['best_effort_timestamp_time']) == n/50 for n,f in enumerate(frames)), '视频帧时间戳')
    raw = subprocess.check_output([ffmpeg,'-v','error','-nostdin','-i',file,'-vf',
        'scale=224:288:flags=area:in_color_matrix=bt709,format=rgb24','-fps_mode','passthrough','-f','rawvideo','-'])
    size = 224*288*3
    require(len(raw) == 318*size, '视频解码帧数')
    for i in range(318):
        im = Image.frombytes('RGB',(224,288),raw[i*size:(i+1)*size])
        before, here, after = [change(im,reference[(i+k)%53]) for k in (-1,0,1)]
        require(here < 4 and here + 1 < min(before,after), (i+1, '视频重帧或错位'))
    print('六轮视频核对通过，318 帧，50 fps，6360 ms')


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    verify_video(dest, verify_animation(dest), *sys.argv[2:4])
