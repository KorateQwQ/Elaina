"""用 Pillow 重建同级成品目录里的循环动图。时间单位为 20 毫秒。"""
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / '受击场景' / '桐间纱路_重击与坠地.gif'
SIZE = (224, 120)
SCALE = 4
FLOOR = 106
NEAREST = Image.Resampling.NEAREST


def read_strip(path, width, height, count):
    with Image.open(path) as source:
        assert source.size == (width, height * count), path
        sheet = source.convert('RGBA')
    return [sheet.crop((0, i * height, width, (i + 1) * height)) for i in range(count)]


def backdrop():
    image = Image.new('RGB', SIZE, '#394851')
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, FLOOR, SIZE[0], SIZE[1]), fill='#465156')
    draw.line((0, FLOOR, SIZE[0], FLOOR), fill='#728080')
    draw.line((0, FLOOR + 2, SIZE[0], FLOOR + 2), fill='#3d494e')
    for x in range(11, SIZE[0], 47):
        draw.line((x, FLOOR + 1, x - 4, SIZE[1]), fill='#404c51')
    return image.resize((SIZE[0] * SCALE, SIZE[1] * SCALE), NEAREST)


def render(stage, sprite, pivot, x, y, angle):
    # 以腰部对齐两种画布。先整数放大再旋转，眼线与发丝在转身途中仍可辨认。
    side = 128 * SCALE
    center = side // 2
    tile = Image.new('RGBA', (side, side))
    tile.paste(sprite, (center - pivot[0] * SCALE, center - pivot[1] * SCALE))
    tile = tile.rotate(angle, NEAREST)
    left, top, right, bottom = tile.getbbox()
    dx, dy = round(x * SCALE) - center, round(y * SCALE) - center
    assert left + dx >= 0 and right + dx <= stage.width and top + dy >= 0
    clearance = FLOOR * SCALE - (bottom + dy)
    assert clearance >= 0, (x, y, angle, clearance)
    canvas = stage.copy()
    proximity = max(0, 1 - clearance / (55 * SCALE))
    radius = round((8 + 8 * proximity) * SCALE)
    mid = (left + right) // 2 + dx
    shade = tuple(round(c - proximity * d) for c, d in zip((65, 78, 82), (22, 24, 23)))
    ImageDraw.Draw(canvas).ellipse((mid - radius, FLOOR * SCALE + 1,
                                    mid + radius, FLOOR * SCALE + 2 + round(5 * proximity)), fill=shade)
    canvas.paste(tile, (dx, dy), tile)
    return canvas


def main():
    hurt = read_strip(ROOT / '受击动作/桐间纱路_受击帧条.png', 40, 56, 4)
    fall = read_strip(ROOT / '坠地死亡/桐间纱路_坠落与着地.png', 56, 40, 3)
    # 三段绕各自腰部旋转。受击的收势本用于恢复站姿，此处从失衡直接起飞。
    poses = hurt[:3] + fall
    pivots = [(20, 33)] * 3 + [(33, 23), (32, 31), (32, 31)]
    enlarged = [p.resize((p.width * SCALE, p.height * SCALE), NEAREST) for p in poses]
    stage = backdrop()
    frames, durations = [], []

    def add(pose, x, y, angle=0, ticks=1):
        frames.append(render(stage, enlarged[pose], pivots[pose], x, y, angle))
        durations.append(ticks * 20)

    standing_y = FLOOR - (56 - pivots[0][1])
    ground_y = FLOOR - (40 - pivots[-1][1])
    add(0, 178, standing_y, ticks=22)
    add(1, 178, standing_y, ticks=4)
    add(2, 175, standing_y, ticks=3)

    # 质心的抛物线贯穿换帧点。空中原画本身已横身，换帧时扣除这部分倾角。
    for i in range(1, 37):
        t = i / 36
        x = 175 - 123 * t
        y = standing_y + 7 * t - 196 * t * (1 - t)
        if i < 10:
            add(2, x, y, 5 * i)
        else:
            add(3, x, y, -27 + 33 * (i - 10) / 26)

    # 落地消掉竖直速度，水平余速逐渐衰减，末帧与触地帧共用地线。
    for i in range(1, 12):
        t = i / 11
        x = 52 - 16 * (1 - (1 - t) ** 2)
        add(4 if i <= 7 else 5, x, ground_y, ticks=54 if i == 11 else 1)

    OUT.parent.mkdir(exist_ok=True)
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=durations, loop=0, disposal=1)
    with Image.open(OUT) as result:
        elapsed = 0
        for index in range(result.n_frames):
            result.seek(index)
            elapsed += result.info['duration']
        assert elapsed == sum(durations)
    print(f'{OUT.name}  {frames[0].size}  {elapsed} ms')


if __name__ == '__main__':
    main()
