"""地面重击从屈膝后仰直接切到触地。每个时间单位为 20 ms。"""
from pathlib import Path
from runpy import run_path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / '受击场景/伊蕾娜_重击与坠地.gif'
keys = run_path(str(Path(__file__).with_name('keyposes.py')))
cycle = run_path(str(ROOT / '制作/坠落动作/build_cycle.py'))
# 两个角色共用舞台、阴影和最近邻绘制方法。角色 PNG 在下面单独指定。
scene = run_path(str(ROOT.parent / '桐间纱路/制作/受击场景/build.py'))
FLOOR, SCALE = scene['FLOOR'], scene['SCALE']
LOOP_MS = 2580


def load(path, size, mirror=False):
    with Image.open(path) as source:
        assert source.size == size, path
        sprite = source.convert('RGBA')
    if mirror:
        sprite = sprite.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return sprite


def poses(root=ROOT, name='伊蕾娜', *, swimsuit=False, export_to=None):
    artwork = {'捂腹': (load(root / f'受击动作/{name}_向右受击_捂腹.png', (40, 56)), (21, 34))}
    # 空中原稿的靴尖朝左；镜像后脚朝右，头部沿击退方向先着地。
    for i in range(1, cycle['NFRAMES'] + 1):
        path = root / f'坠落动作/持续下落/逐帧/{i:02}.png'
        artwork[f'坠落{i}'] = (load(path, (56, 40), mirror=True), (29, 29))
    for pose in ('躺地', '侧躺'):
        artwork[pose] = (load(root / f'坠地死亡/{name}_{pose}.png', (56, 40)), (30, 32))
    for pose, image in keys['build'](root, swimsuit, export_to).items():
        artwork[pose] = (image, keys['WAIST'])
    return {pose: (im.resize((im.width * SCALE, im.height * SCALE), Image.Resampling.NEAREST), pivot)
            for pose, (im, pivot) in artwork.items()}


# 每行是切换时刻、原画和画面角度。位移沿轨迹走，姿势与倾角一直保持到下次切换。
GROUND = (
    (1, '捂腹', 0),
    (10, '屈膝', 13), (14, '屈膝', 27), (17, '屈膝', 45), (20, '屈膝', 63),
    (23, '屈膝', 78), (26, '屈膝', 90), (29, '屈膝', 104),
)


def held_pose(track, tick):
    return next((pose, angle) for start, pose, angle in reversed(track) if start <= tick)


def landing(tick, start, distance):
    # 撞地停住 60 ms 后开始滑行，80 ms 时双腿落下，200 ms 时收手侧躺。
    t = min(1, max(0, (tick - 2) / 10))
    pose = '触地' if tick < 4 else '躺地' if tick < 10 else '侧躺'
    return pose, start + distance * (1 - (1 - t) ** 2)


def ground(out, art):
    stage = scene['backdrop']()
    frames, durations = [], []

    def add(pose, x, y, angle=0, ms=20):
        frames.append(scene['render'](stage, *art[pose], x, y, angle))
        durations.append(ms)

    # 后仰时发梢低于腰约 19 格。最后一拍仍在地线上方，撞地时换成铺开的头发。
    start_y, arc_end_y, landing_y = FLOOR - 22, FLOOR - 16, FLOOR - 8
    flight_ticks = 32
    arc = 112
    add('捂腹', 179, start_y, ms=240)
    for tick in range(1, flight_ticks):
        t = tick / flight_ticks
        x = 179 - 124 * t
        y = start_y + (arc_end_y - start_y) * t - arc * t * (1 - t)
        pose, angle = held_pose(GROUND, tick)
        add(pose, x, y, angle)

    for tick in range(13):
        pose, x = landing(tick, 55, -14)
        add(pose, x, landing_y)

    # 地面版先倒下，余下时间定格，两个场景仍能同步循环。
    durations[-1] += LOOP_MS - sum(durations)
    save_scene(out, frames, durations)


def save_scene(out, frames, durations):
    out.parent.mkdir(exist_ok=True)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0, disposal=1)
    with Image.open(out) as gif:
        assert gif.info['loop'] == 0
        elapsed = 0
        for i in range(gif.n_frames):
            gif.seek(i)
            elapsed += gif.info['duration']
        assert elapsed == sum(durations) == LOOP_MS
        print(f'{out.name}  {gif.size}  {elapsed} ms')


def main():
    ground(OUT, poses(export_to=OUT.parent / '伊蕾娜_受击关键帧'))


if __name__ == '__main__':
    main()
