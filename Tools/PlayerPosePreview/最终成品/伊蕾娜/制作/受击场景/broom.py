"""用已有骑乘截图、道具和角色帧导出骑扫帚坠地预览。"""
from pathlib import Path
from runpy import run_path

from PIL import Image


HERE = Path(__file__).resolve().parent
ground = run_path(str(HERE / 'build.py'))
FLOOR, ROOT, SCALE, scene = (ground[k] for k in ('FLOOR', 'ROOT', 'SCALE', 'scene'))
REPO = ROOT.parents[3]
OUT = ROOT / '受击场景/伊蕾娜_骑扫帚受击与坠地.gif'
LAUNCH_OUT = OUT.with_name('伊蕾娜_骑扫帚捂腹击飞试拍.gif')
NEAREST = Image.Resampling.NEAREST
IMPACT = 43
APEX = 15
ASCENT = (
    (0, '捂腹', 0), (5, '直腿', -52), (7, '直腿', -32),
    (9, '直腿', -15), (11, '直腿', -5), (13, '直腿', 0),
)


def enlarge(image):
    return image.resize((image.width * SCALE, image.height * SCALE), NEAREST)


def props():
    with Image.open(REPO / 'Mounts/扫帚_Back.png') as source:
        broom = source.convert('RGBA').crop(source.getbbox())
    with Image.open(REPO / 'Items/accessories/ElainHatFrame.png') as source:
        hat = source.convert('RGBA').crop((0, 0, source.width, source.height // 20))
        hat = hat.crop(hat.getbbox())
    return broom, hat


def props_and_rider():
    broom, hat = props()
    with Image.open(HERE / '参考_用户骑扫帚.png') as source:
        ride = source.crop((161, 80, 341, 186)).resize((90, 53), NEAREST).convert('RGBA')
    # 截图是两倍整数缩放。只去掉纯色背景和杆上可见的像素，保留挡在杆前的膝盖。
    backdrop = ride.getpixel((0, 0))
    for y in range(ride.height):
        for x in range(ride.width):
            color = ride.getpixel((x, y))
            on_broom = 1 <= x < 1 + broom.width and 37 <= y < 37 + broom.height
            if color == backdrop or (on_broom and color == broom.getpixel((x - 1, y - 37))):
                ride.putpixel((x, y), (0, 0, 0, 0))
    return enlarge(ride), enlarge(broom), enlarge(hat)


def place(canvas, image, x, y, angle=0):
    rotated = image.rotate(angle, NEAREST, expand=True) if angle else image
    origin = round(x * SCALE - rotated.width / 2), round(y * SCALE - rotated.height / 2)
    canvas.paste(rotated, origin, rotated)


def falling_pose(tick):
    cycle = ground['cycle']
    phase = tick * 20 // cycle['FRAME_MS'] % cycle['NFRAMES']
    return f'坠落{phase + 1}'


def launch_pose(tick, start_x, start_y):
    end_x, end_y = start_x - 100, FLOOR - 8
    if tick >= IMPACT:
        pose, x = ground['landing'](tick - IMPACT, end_x, -10)
        return pose, x, end_y, 0

    t = tick / IMPACT
    x = start_x - (start_x - end_x) * t * (1.35 - .35 * t)
    # 受力后竖直速度逐渐归零再转为下落，换原画时不重置轨迹。
    gravity = (end_y - start_y) / (IMPACT * (IMPACT - 2 * APEX))
    y = start_y + gravity * tick * (tick - 2 * APEX)
    if tick <= APEX:
        pose, angle = ground['held_pose'](ASCENT, tick)
        return pose, x, y, angle
    # 下落稿头部比直腿稿更靠近腰。先按头部对位，再逐渐回到落地腰点。
    blend = (IMPACT - tick) / (IMPACT - APEX - 1)
    return falling_pose(tick - APEX - 1), x - 5 * blend, y + 3 * blend, 0


def flight(out, ride, broom, hat, art, *, launch=False):
    stage = scene['backdrop']()
    frames, durations = [], []
    start_x, start_y = (151, 53) if launch else (107, 44)
    for tick in range(-20, 60):
        canvas = stage.copy()
        # 受击当帧离杆，扫帚带着原速度飞出画面。
        place(canvas, broom, start_x - 2 + tick * 3, start_y + 4.5)
        if tick < 0:
            canvas = scene['render'](canvas, ride, (47, 40), start_x + 3 * tick, start_y, 0)
        else:
            if launch:
                pose, x, y, angle = launch_pose(tick, start_x, start_y)
            else:
                angle = 0
                t = min(tick / IMPACT, 1)
                x = start_x + 42 * (1 - (1 - t) ** 2)
                if tick < IMPACT:
                    pose = falling_pose(tick)
                    # 泳装下摆比常服低一格，最后一帧仍要留在地线上方。
                    y = start_y + (FLOOR - 9 - start_y) * t ** 2
                else:
                    pose, x = ground['landing'](tick - IMPACT, x, 4)
                    y = FLOOR - 8
            canvas = scene['render'](canvas, *art[pose], x, y, angle)

            # 帽子保留骑乘惯性，不随身体一起击退。
            drift = 2.7 * min(tick, 10) if launch else 1.4 * min(tick, 6)
            hx = start_x - 1 + drift - .46 * min(max(tick - 8, 0), 38)
            hat_angle = 35 * min(tick / 30, 1)
            rotated = hat.rotate(hat_angle, NEAREST, expand=True)
            bottom = (rotated.getbbox()[3] - rotated.height / 2) / SCALE
            lift = 1.6 * tick * (1 - min(tick / 43, 1)) if launch else 0
            hy = min(start_y - 29 - .2 * tick + .045 * tick ** 2 - lift, FLOOR - bottom)
            place(canvas, hat, hx, hy, hat_angle)
        frames.append(canvas)
        durations.append(1000 if tick == 59 else 20)

    ground['save_scene'](out, frames, durations)


def main():
    art = ground['poses']()
    art['直腿'] = run_path(str(HERE / 'straight.py'))['straight_pose'](ground)
    flight(LAUNCH_OUT, *props_and_rider(), art, launch=True)


if __name__ == '__main__':
    main()
