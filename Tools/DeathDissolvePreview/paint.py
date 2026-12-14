"""绘制 HTML 试片用的两层像素夜景。坐标以平地最后一帧的取景框为准。"""
from math import exp, hypot, sin, cos
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw


OUT = Path(__file__).resolve().parent
W, H = 432, 240
X, Y = 96, 112
LEFT, RIGHT = -X, W + X
rng = Random(67911)
rand = rng.random
pick = rng.choice
integer = rng.randint


def mix(a, b, t):
    return tuple(round(i + (j - i) * min(1, max(0, t))) for i, j in zip(a, b))


def rgb(value):
    return bytes.fromhex(value)


def point(x, y, color):
    draw.point((round(x) + X, round(y) + Y), color)


def line(x, y, x1, y1, color):
    draw.line((round(x) + X, round(y) + Y, round(x1) + X, round(y1) + Y), color)


def poly(coords, color):
    draw.polygon([(round(x) + X, round(y) + Y) for x, y in coords], color)


def ridgeline(knots, amplitude):
    heights = {}

    def branch(x, a, end, b, noise):
        if end <= x + 1:
            heights[x] = round(a)
            return
        mid = (x + end) // 2
        c = (a + b) / 2 + (rand() - .5) * noise
        branch(x, a, mid, c, noise * .69)
        branch(mid, c, end, b, noise * .69)

    for (x, a), (end, b) in zip(knots, knots[1:]):
        branch(x, a, end, b, amplitude)
    return heights


def fir(x, y, h, dark, light):
    top = y - h
    line(x, y, x, top, dark)
    reach = h * (.12 + .10 * rand())
    for side in (-1, 1):
        i = 2
        while i < h * .92:
            length = max(1, round(reach * (i / h) ** .77 * (.6 + .55 * rand())))
            drop = round(length * (.5 + .45 * rand()))
            tip = top + i + drop
            poly([(x, top + i - max(1, length // 2)), (x + side * length, tip),
                  (x, tip - length * .17)], dark)
            for j in range(length):
                py = int(top + i + drop * j / length)
                px = x + side * j
                line(px, py - integer(0, 1), px + side, py + integer(0, min(5, length // 2)), dark)
                if rand() < .34:
                    line(px, py, px - side, py - 1, light)
            i += integer(1, max(2, h // 15))


def sky():
    colors = [(-Y, '070d20'), (-10, '121834'), (41, '272751'), (90, '544479'),
              (121, '986693'), (153, 'e499ad'), (H, '42345e')]
    for (y0, a), (y1, b) in zip(colors, colors[1:]):
        for y in range(y0, y1):
            color = mix(rgb(a), rgb(b), (y - y0) / (y1 - y0))
            for x in range(LEFT, RIGHT):
                light = exp(-((x - 86) ** 2 + (y - 48) ** 2) / 2400)
                haze = exp(-((x - 300) ** 2 / 10000 + (y - 123) ** 2 / 1150))
                point(x, y, mix(mix(color, (116, 140, 206), .64 * light), (245, 157, 167), haze * .38))

    for _ in range(665):
        x, y = integer(LEFT, RIGHT - 1), integer(-Y, 118)
        if hypot(x - 86, y - 48) < 19:
            continue
        c = image.getpixel((x + X, y + Y))
        bright = .09 + .82 * rand() ** 4
        point(x, y, mix(c, (220, 224, 255), bright))
        if bright > .84:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                point(x + dx, y + dy, mix(c, (199, 214, 255), .35))

    for x in range(50, 122):
        for y in range(13, 85):
            r = hypot(x - 86, y - 48)
            bg = image.getpixel((x + X, y + Y))
            lit = mix(bg, (186, 208, 254), .28 * exp(-max(r - 14, 0) / 6))
            if r < 14.5:
                lit = (250, 236, 228) if hypot(x - 92, y - 43) >= 13.5 else mix(bg, (93, 113, 164), .35)
            point(x, y, lit)
    for _ in range(64):
        x, y = integer(LEFT, RIGHT), integer(-42, 124)
        if hypot(x - 86, y - 48) < 41 or (112 < x < 305 and y < 88):
            continue
        size = integer(14, 59)
        for i in range(integer(4, 11)):
            px, py = x + integer(-size // 2, size // 2), y + integer(-3, 3)
            width = integer(3, size // 2)
            depth = integer(1, 4)
            for j in range(depth):
                for k in range(max(LEFT, px - width), min(RIGHT, px + width)):
                    c = image.getpixel((k + X, py + j + Y))
                    point(k, py + j, mix(c, (237, 164, 209), (.05 if j else .095) * (y + 58) / 161))


def valley():
    mountains = ridgeline([(LEFT, 93), (37, 90), (83, 111), (139, 79), (183, 118),
                           (214, 107), (258, 129), (295, 94), (334, 112), (398, 76), (RIGHT, 96)], 15)
    for x, y in mountains.items():
        line(x, y, x, 155, '#66598a')
        rise = max(0, 109 - y)
        if mountains.get(x + 3, y) < y:
            line(x, y, x, y + rise * rand() * .65, '#786897')
        if rise > 8:
            line(x, y, x, y + integer(0, int(rise * .20)), '#a080a6')
    ridge = ridgeline([(LEFT, 113), (39, 121), (91, 131), (129, 112), (192, 136),
                       (227, 127), (279, 137), (332, 111), (382, 120), (RIGHT, 81)], 13)
    for x, y in ridge.items():
        line(x, y, x, 160, '#4c4879')
        if rand() < .38:
            fir(x, y + 3, integer(4, 11), '#4c4879', '#534e80')
    # 远岸灯塔，保留中央给蝶群。
    for x, height, width in [(329, 9, 3), (336, 23, 5), (344, 14, 3)]:
        base = ridge[x] + 1
        y = base - height
        poly([(x - width, base), (x - width + 1, y), (x + width - 1, y), (x + width, base)], '#383867')
        line(x - width + 1, y, x - width + 1, base, '#62577e')
        poly([(x - width, y), (x, y - width * 2 - 1), (x + width, y)], '#302f5d')
        line(x, y - width * 2, x, y - width * 2 - 4, '#302f5d')
        for j in range(y + 2, base - 2, 6):
            line(x - 1, j, x - 1, j + 1, pick(['#ffcd94', '#c59091', '#826591']))
    shore = ridgeline([(LEFT, 122), (34, 120), (99, 147), (139, 135), (180, 154),
                       (252, 146), (289, 153), (339, 132), (384, 129), (RIGHT, 94)], 8)
    for x, y in shore.items():
        line(x, y, x, 155, '#302f5c')
        if rand() < .26:
            fir(x, y + 4, integer(8, 24), '#302f5c', '#383a65')
    for y in range(155, H):
        c = mix((88, 85, 132), (21, 36, 72), (y - 155) / 34)
        line(LEFT, y, RIGHT, y, c)
        for _ in range(22):
            x = integer(LEFT, RIGHT)
            line(x, y, x + integer(1, 17), y, mix(c, (192, 142, 185), .25 * rand()))
        x = 86 + integer(-16, 16)
        line(x, y, x + integer(3, 20), y, mix(c, (217, 201, 223), rand() * .67))
    for i, (a, b) in enumerate([('#22264e', '#2a2d59'), ('#131a38', '#172244')]):
        limit = 100 - 30 * i
        for side in (1, -1):
            for x in range(LEFT, limit + 82, 2):
                xx = x if side == 1 else W - x
                y = 167 + 15 * i - max(0, limit - x) * .22 + 3 * sin(x * .095) + max(0, x - limit) ** 1.45 * .087
                y += rand() * 2
                line(xx, y, xx, H, a)
                line(xx + 1, y, xx + 1, H, a)
                if rand() < .3:
                    fir(xx, y + 6, int((15 + max(0, limit - x) * .8) * (.45 + .6 * rand())), a, b)


def meadow():
    # 平坦的草缘与碰撞地面吻合，最亮的叶片让开身体。
    for x in range(LEFT, RIGHT):
        y = 188
        line(x, y, x, H, '#0e1023')
        line(x, y, x, y + integer(9, 23), '#141632')
        line(x, y, x, y + integer(5, 11), '#1c2242')
    for _ in range(1550):
        x, y = integer(LEFT, RIGHT), integer(193, H)
        size = integer(1, 6)
        c = pick(['#1b1b38', '#0c1126', '#201f40', '#171932']) if y < 213 else pick(['#0d0e20', '#111229'])
        poly([(x, y), (x + size, y - 1), (x + size + 2, y + size / 2), (x + 2, y + size * .8)], c)
    for x in range(LEFT, RIGHT):
        length = integer(2, 6) + int(1.5 * cos(.23 * x))
        line(x, 188, x, 188 + length, '#204059')
        line(x, 188, x, 189 + rand() * 2, pick(['#315873', '#37647b', '#376477']))
        point(x, 188, pick(['#559597', '#427e89', '#468b91']))
        if rand() < .29:
            y = 188 + length
            for i in range(integer(3, 14)):
                point(x, y + i, '#163049')
                if rand() < .42:
                    line(x, y + i, x + pick([-2, 2]), y + i - 1, pick(['#24405a', '#1a3651']))
        edge = min(1, max(0, (abs(x - W / 2) - 54) / 45))
        blade = round(rand() * (1.4 + edge * 7))
        if blade:
            end = x + integer(-2, 2)
            line(x, 188, end, 188 - blade, pick(['#22556a', '#326878', '#30556e']))
            point(end, 188 - blade, pick(['#65a5a9', '#589ca6', '#547f9c']))
        if edge > .5 and rand() < .11:
            top = 188 - integer(5, 13)
            line(x, 188, x + 2, top, '#407683')
            line(x + 1, top + 3, x + 4, top + 1, '#579691')
            line(x + 1, top, x + 3, top - 1, pick(['#a78aca', '#6ab5ce', '#657dd2']))
            point(x + 2, top - 1, '#bdd4ec')
    for _ in range(265):
        x, y = integer(LEFT, RIGHT), integer(178, 207)
        if abs(x - W / 2) < 154:
            continue
        c = pick(['#101a36', '#112842', '#172943', '#1d354e'])
        poly([(x, y + 4), (x + integer(-6, 6), y - integer(2, 12)), (x + 4, y - 1), (x + 4, y + 6)], c)


image = Image.new('RGB', (RIGHT - LEFT, H + Y))
draw = ImageDraw.Draw(image)
sky()
valley()
image.save(OUT / 'dusk.png', optimize=True)
image = Image.new('RGBA', image.size)
draw = ImageDraw.Draw(image)
meadow()
image.crop((0, Y + 160, RIGHT - LEFT, Y + H)).save(OUT / 'moss.png', optimize=True)
