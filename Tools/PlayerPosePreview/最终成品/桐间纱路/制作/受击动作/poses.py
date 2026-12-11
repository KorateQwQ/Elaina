"""纱路受击的三张逐格画稿。坐标从站姿画布左上角起算，近侧在观者一侧。"""
from pathlib import Path
from runpy import run_path

from PIL import Image


STAND = run_path(str(Path(__file__).resolve().parents[1] / 'build.py'))
SIZE, INK, paint = STAND['SIZE'], STAND['RGBA'], STAND['paint']


def remap(image, project):
    """按整行、整列移动像素。保留头、马甲、衣褶原有的色块面积。"""
    result = Image.new('RGBA', SIZE)
    for y in range(SIZE[1]):
        for x in range(SIZE[0]):
            color = image.getpixel((x, y))
            if color[3]:
                dest = project(x, y)
                assert 0 <= dest[0] < SIZE[0] and 0 <= dest[1] < SIZE[1], dest
                assert not result.getpixel(dest)[3], dest
                result.putpixel(dest, color)
    return result


def turn(image, pivot, offset, slope, drop):
    def project(x, y):
        px = x - round(slope * (y - pivot[1]))
        py = y + round(drop * (px - pivot[0]))
        return px + offset[0], py + offset[1]
    return remap(image, project)


def hem(image, phase):
    # 下摆沿水平方向向后错开。折回的裙角升得最多，腰口和前片仍随髋部走。
    dx, dy, spread, swing = {
        '缩肩': (0, 0, 0.04, 0.16),
        '收势': (-1, 1, 0.10, 0.27),
    }[phase]

    def project(x, y):
        px = x - round(max(0, y - 33) * spread)
        py = y - round(max(0, 18 - px) * swing) + round(max(0, min(px - 20, 5)) * swing / 3)
        return px + dx, py + dy
    return remap(image, project)


def posed_face(base, phase):
    if phase == '收势':
        return turn(base, (21, 23), *HEAD[phase])
    face = base.copy()
    # 先用本来的颊色收净虹膜。下巴沿用定稿，脸颊的整片亮面一直留到下缘。
    paint(19, [(18, 'uppppppu'), (18, 'pppppppp'), (18, 'pppppppu')], face)
    if phase == '失衡':
        paint(24, [(20, 'uppu')], face)
    face = turn(face, (21, 23), *HEAD[phase])
    # 在转过的头上落眼线，以便折角在最终像素栅格中清楚可见。
    if phase == '缩肩':
        paint(18, [(19, 'e.....e'), (20, 'ee..e'), (19, 'l.....e')], face)
    else:
        paint(22, [(23, 'e'), (24, 'e....ep'), (23, 'e....e'), (29, 'ep')], face)
    return face


def ribbons(phase):
    if phase == '失衡':
        # 近耳在发箍外向后翻，宽端下垂。远耳向上弹起，暗面贴着发顶。
        near = paint(11, [(10, 'oow'), (9, 'owwwwo'), (8, 'owwwwwo'),
                          (8, 'wwwonowo'), (7, 'wwwoo..own'), (7, 'wwwo....onq'),
                          (7, 'wwo'), (7, 'oo')])
        far = paint(7, [(35, 'oo'), (35, 'oww'), (34, 'noww'), (34, 'owwo'),
                        (33, 'nowwo'), (33, 'noww'), (33, 'own'), (32, 'non'),
                        (31, 'noo'), (31, 'qn'), (30, 'q')])
    elif phase == '缩肩':
        near = paint(14, [(11, 'nq'), (9, 'owwo'), (8, 'owwwo'), (6, 'owwwo'),
                          (5, 'owwwn'), (5, 'wwwo'), (5, 'wwo'), (6, 'o')])
        far = paint(13, [(26, 'qn'), (27, 'oon'), (28, 'nooo'),
                         (29, 'noowwo'), (30, 'ooown'), (31, 'noo')])
    else:
        near = paint(14, [(12, 'oo'), (11, 'owoq'), (9, 'owwwo'), (8, 'owwwo'),
                          (7, 'wwwwo'), (7, 'wwwo'), (7, 'wwwo'), (7, 'wwo'), (8, 'o')])
        far = paint(14, [(27, 'qo'), (28, 'on'), (29, 'oon'), (30, 'oon'),
                         (30, 'ooon'), (31, 'owon'), (31, 'oon'), (32, 'nn')])
    return far, near


def arms(phase):
    if phase == '失衡':
        # 腕饰横过细腕。近手掌朝下，指面并拢；远手略翻腕，拇指只留一格转折。
        near = paint(27, [(17, 'ow'), (16, 'owww'), (15, 'nowww'), (16, 'now'),
                          (17, 'suu'), (18, 'upp'), (18, 'uppp'), (19, 'suppp'),
                          (20, 'supppo'), (22, 'uppowx'), (24, 'uoqxup'),
                          (26, 'kquppp'), (29, 'upp'), (30, 'up')])
        far = paint(27, [(26, 'ow'), (25, 'noow'), (25, 'nowwo'), (26, 'now'),
                         (27, 'ssu'), (27, 'uup'), (28, 'supp'), (29, 'uupno..up'),
                         (31, 'uoqxupp'), (32, 'kqxppu')])
    elif phase == '缩肩':
        near = paint(23, [(16, 'ow'), (15, 'owww'), (14, 'nowww'), (14, 'now'),
                          (14, 'suu'), (13, 'upp'), (13, 'upp'), (13, 'upp...up'),
                          (13, 'upp..oqpp'), (13, 'upppoqqp'), (13, 'uppponq'),
                          (14, 'suuo')])
        far = paint(24, [(24, 'no'), (24, 'noow'), (24, 'noww'), (25, 'now'),
                         (25, 'ssu'), (26, 'uup.uu'), (26, 'uuponqp'),
                         (26, 'uupoqx'), (27, 'supu'), (28, 'uu')])
    else:
        near = paint(26, [(16, 'ow'), (15, 'owww'), (14, 'nowww'), (15, 'now'),
                          (15, 'ssu'), (15, 'upp'), (15, 'upp'), (15, 'upp'),
                          (15, 'upp'), (16, 'uppp'), (17, 'suppp'), (18, 'upono'),
                          (20, 'oqxq'), (21, 'kqpp'), (22, 'upp'), (23, 'up')])
        far = paint(26, [(24, 'ow'), (24, 'noow'), (24, 'noww'), (25, 'now'),
                         (25, 'ssu'), (26, 'uup'), (26, 'uup'), (27, 'uup'),
                         (27, 'suup'), (28, 'upon'), (29, 'nqx'), (30, 'qpu'),
                         (31, 'upp'), (32, 'u')])
    return far, near


def legs(original, phase):
    if phase == '失衡':
        # 髋向左让开，双膝向右折。近脚跟在原地承重，远脚抬起脚尖，露出搭扣与浅袜面。
        near = paint(35, [(15, 'ssss'), (15, 'sssss'), (15, 'sssss'), (16, 'ssssu'),
                          (16, 'sssup'), (17, 'ssupp'), (18, 'ssupp'), (19, 'suppp'),
                          (20, 'uppp'), (20, 'uppp'), (19, 'noww'), (18, 'noww'),
                          (17, 'noww'), (16, 'noww'), (15, 'noww'), (14, 'noww'),
                          (14, 'qxq'), (14, 'qow'), (14, 'qowx'), (14, 'qxyyx'), (14, 'kkqqx')])
        far = paint(35, [(20, 'ssss'), (20, 'sssss'), (21, 'sssss'), (21, 'sssss'),
                         (22, 'sssss'), (22, 'ssssu'), (23, 'sssuu'), (24, 'ssuup'),
                         (25, 'suup'), (25, 'noow'), (26, 'noow'), (27, 'noww'),
                         (28, 'now'), (28, 'onw'), (29, 'qxx'), (29, 'qow.xy'),
                         (29, 'qowyyx'), (29, 'kqxxq'), (30, 'kq')])
    elif phase == '缩肩':
        # 两只鞋继续使用站姿的落点，膝盖先松开一格。
        def knees(x, y):
            return x + int(40 <= y <= 47), y
        far = remap(original[4], knees)
        near = remap(original[5], knees)
    else:
        near = paint(36, [(17, 'ssss'), (17, 'ssss'), (17, 'sssss'), (17, 'sssss'),
                          (17, 'sssup'), (17, 'ssupp'), (18, 'sspp'), (18, 'uppp'),
                          (18, 'upp'), (17, 'noww'), (17, 'oww'), (16, 'oww'),
                          (15, 'noww'), (15, 'oww'), (14, 'oww'), (14, 'qxq'),
                          (14, 'qow'), (14, 'qowx'), (14, 'qxyyx'), (14, 'kkqqx')])
        far = paint(36, [(21, 'sss'), (21, 'sss'), (21, 'ssss'), (22, 'ssss'),
                         (22, 'ssss'), (23, 'ssss'), (23, 'sss'), (23, 'suuu'),
                         (24, 'uup'), (24, 'noow'), (25, 'now'), (25, 'now'),
                         (25, 'oww'), (25, 'oww'), (25, 'qxx'), (25, 'qow'),
                         (25, 'qowxx'), (25, 'qxxyyx'), (25, 'k.kqq')])
    return far, near


def flying_skirt():
    # 后裙随髋部向左翻起。露在围裙外的整幅黑布用宽折面转向下缘。
    petticoat = paint(31, [(16, 'noowwn'), (11, 'noooowwwwwwon'), (8, 'nooowwwwwwwwwoon'),
                           (6, 'nooowwwwwwwwwwwwon'), (5, 'nooowwwwwwwwwwwwwwon'),
                           (5, 'nooowwwwwwwwwwwwwwwon'), (6, 'nooowwwwwwwwwwwwwwwon'),
                           (7, 'nooowwwwwwwwwwwwwwwwon'), (9, 'oowwwwwwwwwwwwwwwon'),
                           (12, 'oowwwwwwwwwwwwwon'), (14, 'ooowwwwwwwwwwon'),
                           (17, 'oowwwwwwwon'), (20, 'ooon')])
    skirt = paint(31, [(16, 'qxxxxq'), (11, 'qqxxxxyxxxxq'), (8, 'qxxxxyyyyxxxxxxq'),
                       (6, 'qxxxxyyyyxxqqxxxxq'), (5, 'qxxxyyyyyxqqxxxxxyxq'),
                       (5, 'qxxyyyyyxxqqxxxxyyyxq'), (6, 'qxyyyyyxxqqxxxxyyyyxq'),
                       (8, 'qxxyyyxxqqxxxxyyyxxq'), (10, 'qxxxxyxqxxxxxyyxxq'),
                       (13, 'qqxxqqxxxxyyyxq'), (15, 'qqxxxyyyyxxq'), (18, 'qqxxxxxq')])
    apron = paint(32, [(16, 'nooww'), (15, 'noowwwo'), (14, 'oonowwwwo'),
                       (16, 'nowwwwwwo'), (16, 'owwwfwwwwo'), (16, 'owwfffwwwwo'),
                       (17, 'noowwwwwwo'), (18, 'nooowwwwo'), (19, 'owwwwwon'), (20, 'owwwon')])
    return petticoat, skirt, apron


def apron_in_motion(standing):
    # 腰结的尾端收在裙腰附近，折回时只露出一小片浅布。
    apron = standing.copy()
    apron.paste((0, 0, 0, 0), (12, 34, 15, 39))
    paint(34, [(14, 'no'), (13, 'oo'), (13, 'o')], apron)
    return apron


def loose_curl(hair):
    # 受击时后发末端仍然外翘，手修轮廓让两束金发从同一块暗面转出。
    hair.paste((0, 0, 0, 0), (0, 20, 18, 29))
    paint(20, [(15, 'ddd'), (14, 'cddd'), (12, 'cddddd'), (11, 'ddddddd'),
               (10, 'cddddddd'), (10, 'ccdddccd'), (12, 'cd.cdd'), (14, 'cdd')], hair)


# 头围绕下巴，胸身围绕腰口。身体先缩，脸与前伸的手在第二拍才到最远。
HEAD = {'缩肩': ((1, -1), .06, .08), '失衡': ((4, 3), .27, .24), '收势': ((1, 1), .10, .08)}
BODY = {'缩肩': ((0, -1), .10, .06), '失衡': ((-2, 2), .48, .20), '收势': ((-1, 1), .18, .08)}


def draw_pose(standing, phase):
    original = {int(name[:2]): layer for name, layer in standing.items()}
    result = dict(original)
    for i in (2, 14, 15):
        result[i] = turn(original[i], (21, 23), *HEAD[phase])
    result[13] = posed_face(original[13], phase)
    for i in (6, 10, 11):
        result[i] = turn(original[i], (21, 33), *BODY[phase])
    if phase == '失衡':
        loose_curl(result[2])
        result[7], result[8], result[9] = flying_skirt()
    else:
        for i in (7, 8):
            result[i] = hem(original[i], phase)
        result[9] = hem(apron_in_motion(original[9]), phase)
    result[1], result[16] = ribbons(phase)
    result[3], result[12] = arms(phase)
    result[4], result[5] = legs(original, phase)
    return {name: result[int(name[:2])] for name in standing}
