"""从纱路的分层定稿与伊蕾娜同相位的四肢，制作 07–19 向右空手跑步。"""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from runpy import run_path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
PREVIEW = HERE.parents[1]
CHARACTER = PREVIEW / "最终成品/桐间纱路"
STANDING = CHARACTER / "立绘"
OUT = CHARACTER / "跑步"
SIZE = (40, 56)
SLOTS = (7, 8, 9, 10, 11, 12, 13, 14, 9, 10, 11, 12, 13)
FRAME_MS = 90
NEAREST = Image.Resampling.NEAREST

# 复用同尺寸角色的裁帧、逐行形变和 ORA 写入。色表取自纱路的站姿制作稿。
study = run_path(str(HERE.parent / "爱丽丝五帧审稿/build.py"))
frame, composite, atlas = study["frame"], study["over"], study["atlas"]
bend, write_ora = study["bend"], study["ora"]
ARMOR, ARMS = study["SRC"], study["ARM"]
standing_art = run_path(str(CHARACTER / "制作/build.py"))
RGBA, paint = standing_art["RGBA"], standing_art["paint"]
PALM = {key: RGBA[value] for key, value in standing_art["SKIN"].items()}
IRIS = {"575aad", "9296fd"}
SYARO_IRIS = {"28636a", "48a8a2"}


def read_rgba(path):
    with Image.open(path) as image:
        return image.convert("RGBA")


def read_ora(path, directory, merged_path):
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("stack.xml"))
        size = int(root.get("w")), int(root.get("h"))
        merged = Image.new("RGBA", size)
        layers = {}
        for node in reversed(root.findall("stack/layer")):
            name = node.get("name")
            layer = read_rgba(BytesIO(archive.read(node.get("src"))))
            assert node.get("x") == node.get("y") == "0" and layer.size == size, name
            assert node.get("visibility") == "visible" and node.get("opacity") == "1.0", name
            assert layer.tobytes() == read_rgba(directory / (name + ".png")).tobytes(), name
            layers[name] = layer
            merged.alpha_composite(layer)
        assert list(layers) == [p.stem for p in sorted(directory.glob("*.png"))]
        assert read_rgba(BytesIO(archive.read("mergedimage.png"))).tobytes() == merged.tobytes()
        assert read_rgba(merged_path).tobytes() == merged.tobytes()
    return layers


def colour_points(image, colours):
    return {(x, y) for y in range(image.height) for x in range(image.width)
            if image.getpixel((x, y))[3] and bytes(image.getpixel((x, y))[:3]).hex() in colours}


def shifted(image, dx, dy):
    result = Image.new("RGBA", SIZE)
    result.paste(image, (dx, dy))
    return result


def head_offset(face, reference):
    eyes = colour_points(face, SYARO_IRIS)
    target = colour_points(reference, IRIS)
    dx = min(x for x, y in target) - min(x for x, y in eyes)
    dy = min(y for x, y in target) - min(y for x, y in eyes)
    assert {(x + dx, y + dy) for x, y in eyes} == target
    return dx, dy


# 裸臂逐行按同相位的肩、肘、腕绘制。最后两格黑缎和浅色褶边在腕上，
# 掌面用原动作的全部可见肤色格另行落笔。偏移仅用于源图中一致的部件。
NEAR_FOREARMS = {
    7: (30, ((17, "ssu"), (17, "upp"), (16, "upp"), (16, "upp"),
             (16, "upp..oq"), (16, "upppowk"), (17, "uuppq"))),
    8: (30, ((17, "ssu"), (17, "upp"), (16, "upp"), (16, "upp..oq"),
             (16, "upppowk"), (17, "uppowq"))),
    9: (30, ((17, "ssu"), (16, "upp"), (16, "upp"), (15, "upp"),
             (15, "upp"), (15, "uppp"), (16, "upow"), (17, "nwxq"), (18, "kq"))),
    10: (29, ((17, "ssu"), (16, "upp"), (16, "upp"), (15, "upp"),
              (14, "upp"), (14, "upp"), (14, "nww"), (14, "kqx"), (15, ".q"))),
    11: (30, ((15, "suu"), (14, "upp"), (14, "upp"), (13, "upp"),
              (13, "upp"), (12, "noww"), (12, "kqxq"), (13, ".q"))),
    13: (29, ((17, "ssu"), (17, "upp"), (16, "upp"), (16, "upp"),
              (16, "upp"), (16, "upp..ox"), (16, "upppowk"), (17, "uupoq"))),
}
FAR_FOREARMS = {
    7: (28, ((24, "ssu"), (24, "uup"), (24, "uup"), (24, "up"),
             (24, "up"), (24, "up"), (24, "uup"), (24, "up"),
             (24, "now"), (24, "kqx"), (25, "q"))),
    9: (28, ((24, "ssu"), (24, "uup"), (24, "uup"), (25, "up"),
             (25, "up"), (25, "up"), (25, "upp"), (26, "upp"),
             (26, "now"), (26, "kq"), (27, "q"))),
    10: (28, ((23, "ssu"), (23, "uup"), (23, "uup"), (24, "up"),
              (24, "uup"), (25, "up.oq"), (25, "uppowq"),
              (25, "uuppqx"), (26, "uup"))),
    11: (29, ((23, "ssu"), (23, "uup"), (24, "uup"), (24, "upp..oq"),
              (25, "upp.owq"), (25, "upppwx"), (25, "upppq"), (26, "uup"))),
    13: (27, ((24, "ssu"), (24, "uup"), (24, "uu"), (25, "uu"))),
}
NEAR_ARM_POSE = {12: 9, 14: 8}
FAR_ARM_POSE = {8: 7, 12: 10, 14: 7}


def running_arm(row, near, standing_arm):
    side = "近" if near else "远"
    original = frame(ARMS / (side + "臂_补全.png"), row - 7)
    pose = (NEAR_ARM_POSE if near else FAR_ARM_POSE).get(row, row)
    start, strokes = (NEAR_FOREARMS if near else FAR_FOREARMS)[pose]
    dx, dy = (-1, 2) if not near and row == 12 else (0, 0)
    arm = Image.new("RGBA", SIZE)
    sleeve_y = start - 4 + dy
    # 袖峰至束口仍是定稿的四行白布。近手后摆的第 11 行朝肘部略斜。
    shoulder_x = 3 if near else {7: 0, 9: 0, 10: -1, 11: -1, 13: 0}[pose]
    for i in range(4):
        shift = shoulder_x + dx - int(near and row == 11 and i >= 2)
        arm.paste(standing_arm.crop((0, 25 + i, 40, 26 + i)), (shift, sleeve_y + i))
    paint(start + dy, [(x + dx, pixels) for x, pixels in strokes], arm)
    for (x, y) in colour_points(original, PALM):
        arm.putpixel((x, y), PALM[bytes(original.getpixel((x, y))[:3]).hex()])
    return arm


@dataclass(frozen=True)
class Leg:
    top: int
    thigh_and_sock: tuple
    strap_x: int
    shoe: str


# 从脚背的搭扣到鞋底，每行给出相对搭扣的横向位置。露出的白色是袜子。
# 抬趾时鞋头与踝在同一高度，推地时鞋跟高于前掌，交步鞋口随小腿转向。
SHOES = {
    "迈出": ((0, "qxx"), (0, "qow"), (0, "qowxy"), (0, "qxyyx"), (1, "kkq")),
    "抬趾": ((0, "qxx"), (0, "qoww.x"), (0, "qooxyy"), (1, "qxyx"), (2, "kq")),
    "平踏": ((0, "qxx"), (0, "qow"), (0, "qow"), (0, "qxyyx"), (0, "k.kqq")),
    "承重": ((0, "qxq"), (0, "qow"), (0, "qowx"), (0, "qxyyx"), (0, "kkqqx")),
    "后摆": ((0, "qxq"), (-2, "qnowx"), (-1, "qox"), (-1, "qxyx"), (0, "kq")),
    "交步抬脚": ((0, "qxq"), (-1, "qnowxy"), (-2, "qnoox"), (-2, "qxyx"),
                (-1, "kqxx"), (0, "kq")),
    "离地": ((0, "qxx"), (-2, "qoww"), (-3, "qnowx"), (-2, "qxxyy"),
            (-1, "kqxx"), (0, "kkq")),
    "屈膝": ((0, "qxx"), (-1, "qnowx"), (0, "qoxx"), (0, "qxy"), (1, "kq")),
}

# 左右先后随相位交换，表内始终先远腿、后近腿。膝盖内外缘和脚踝
# 取自各自的原帧。第 09、10、11、12 行衣后或交叠处续画在独立腿层上。
LEGS = {
    7: (Leg(42, ((26, "upp"), (26, "upp"), (27, "ppp"), (27, "nww"),
                 (27, "oww"), (28, "ow"), (28, "ow"), (28, "ow")), 28, "迈出"),
        Leg(42, ((20, "uuu"), (19, "uuuu"), (18, "uuuo"), (18, "noo"),
                 (17, "oow"), (16, "oow"), (15, "oow")), 14, "后摆")),
    8: (Leg(42, ((26, "upp"), (26, "upp"), (27, "ppp"), (27, "nww"),
                 (28, "ow"), (28, "oww"), (29, "ow"), (29, "wwo"), (29, "oww")), 30, "抬趾"),
        Leg(42, ((21, "uuu"), (20, "uuuu"), (19, "uuuo"), (19, "noo"),
                 (18, "oow"), (17, "oow"), (16, "oow")), 15, "后摆")),
    9: (Leg(42, ((25, "uup"), (25, "upp"), (24, "uuu"), (24, "nww"),
                 (24, "oww"), (24, "ow"), (24, "ow"), (24, "ow"), (23, "oww")), 23, "平踏"),
        Leg(42, ((21, "uuu"), (22, "ppu"), (21, "uoo"), (20, "noo"),
                 (19, "oow"), (18, "oow")), 17, "后摆")),
    10: (Leg(41, ((25, "uuu"), (25, "uuu"), (25, "uuu"), (24, "uoo"),
                  (24, "noo"), (23, "oow"), (23, "oow"), (22, "oow"), (22, "oow")), 21, "离地"),
         Leg(41, ((22, "upp"), (23, "ppu"), (22, "uup"), (21, "noo"), (21, "oow")), 20, "交步抬脚")),
    11: (Leg(42, ((24, "uut"), (24, "uut"), (23, "uuu"), (22, "uno"),
                  (21, "noo"), (20, "oow"), (19, "oow")), 18, "后摆"),
         Leg(42, ((22, "upp"), (22, "upp"), (23, "ppp"), (23, "nww"),
                  (24, "ow"), (24, "oww"), (25, "ow"), (25, "wwo"), (25, "oww")), 26, "抬趾")),
    12: (Leg(42, ((24, "uup"), (25, "upp"), (25, "uoo"), (24, "noo"), (23, "oow")), 22, "屈膝"),
         Leg(42, ((21, "upp"), (21, "upp"), (20, "upp"), (20, "nww"),
                  (20, "oww"), (20, "ow"), (20, "ow"), (20, "ow"), (19, "oww")), 19, "承重")),
    13: (Leg(41, ((25, "uup"), (26, "upp"), (26, "uup"), (25, "noo"),
                  (25, "oow"), (24, "oow")), 24, "后摆"),
         Leg(41, ((21, "upp"), (21, "upp"), (21, "ppp"), (20, "nww"),
                  (20, "oww"), (19, "oww"), (19, "oow"), (18, "oow"), (17, "oow")), 17, "离地")),
}
LEGS[14] = LEGS[8][0], LEGS[7][1]


def running_leg(design, waist, hip_y, skirt):
    top = design.top
    first_x, first_row = design.thigh_and_sock[0]
    leg = Image.new("RGBA", SIZE)
    # 从纱路自己的马甲腰线下接大腿。褶边抬起时，藏在衣服后的部分会露出。
    for y in range(hip_y, top):
        progress = (y - hip_y) / (top - hip_y)
        left = round(waist - 1 + (first_x - waist + 1) * progress)
        right = round(waist + 1 + (first_x + len(first_row) - waist - 2) * progress)
        paint(y, [(left, "u" + "p" * (right - left))], leg)
    paint(top, design.thigh_and_sock, leg)
    strap_y = top + len(design.thigh_and_sock)
    paint(strap_y, [(design.strap_x + dx, pixels) for dx, pixels in SHOES[design.shoe]], leg)

    skin = {RGBA[key] for key in "pu"}
    for y in range(hip_y, strap_y):
        for x in range(40):
            if leg.getpixel((x, y)) not in skin or skirt.getpixel((x, y))[3]:
                continue
            if skirt.getpixel((x, y - 1))[3]:
                leg.putpixel((x, y), RGBA["s"])
            elif skirt.getpixel((x, y - 2))[3]:
                leg.putpixel((x, y), RGBA["u"])
    return leg


@dataclass(frozen=True)
class Sway:
    cheek: int
    curl: int
    rear_curl: int
    ear_x: int
    ear_y: int
    far_ear_x: int
    hem_back: tuple
    hem_front: tuple
    apron: tuple


# 以发箍、腰线为固定点，数值只作用于发束、布耳和衣片自由端。
# 第 10 行身体抬起，贴脸卷先回摆，第 12 行近耳与衬裙后沿才扬到最高。
SWAY = {
    7:  Sway(0, -2, -2, -2, -1, -2, (-3, -1), (0, 0), (-1, 0)),
    8:  Sway(0, -1, -1, -1,  0, -1, (-2, -1), (1, 0), ( 0, 0)),
    9:  Sway(0,  0, -1, -1,  0, -1, (-1,  0), (1, 1), ( 1, 1)),
    10: Sway(-1,-1, -1, -2,  0, -1, (-2,  0), (0, 1), ( 0, 1)),
    11: Sway(-1,-2, -2, -3, -1, -2, (-3, -1), (-1,0), (-1, 0)),
    12: Sway(-1,-3, -3, -4, -2, -3, (-4, -2), (-1,0), (-2,-1)),
    13: Sway(0, -2, -3, -3, -2, -3, (-3, -2), (0, 0), (-2,-1)),
    14: Sway(0, -1, -2, -2, -1, -2, (-2, -1), (1, 0), (-1, 0)),
}


def move_hair(layer, dx, dy, anchors):
    return bend(layer, [(y, dx + x, dy + lift) for y, x, lift in anchors])


def front_locks(layer, dx, dy, sway):
    left, right = layer.copy(), layer.copy()
    left.paste((0, 0, 0, 0), (21, 19, 40, 56))
    right.paste((0, 0, 0, 0), (0, 0, 40, 19))
    right.paste((0, 0, 0, 0), (0, 19, 21, 56))
    # 卷梢最后两行一起转向，留住定稿发尖的回钩。
    near = move_hair(left, dx, dy, [(0, 0, 0), (19, 0, 0), (23, sway.cheek, 0),
                                     (26, sway.curl, 0), (27, sway.curl, 0)])
    far_tip = round(sway.curl / 2)
    far = move_hair(right, dx, dy, [(18, 0, 0), (23, 0, 0),
                                    (26, far_tip, 0), (27, far_tip, 0)])
    return composite([near, far])


def moving_ear(layer, dx, dy, sway):
    ear = move_hair(layer, dx, dy, [(0, 0, 0), (16, 0, 0), (20, sway.cheek, 0),
                                    (24, sway.ear_x, sway.ear_y)])
    if sway.ear_y == -2:
        # 最平的两格逐行重画翻起的布面，保留缎带端头的宽度和背光面。
        tail_x = 6 + sway.ear_x
        ear.paste((0, 0, 0, 0), (0, 20 + dy, 40, 56))
        paint(20 + dy, [(dx + tail_x + 4, "wwwwo"), (dx + tail_x + 1, "wwwwoo"),
                        (dx + tail_x, "wooo")], ear)
    return ear


def lerp(a, b, t):
    return a + (b - a) * t


def skirt_panel(layer, waist_x, bob, back, front):
    result = Image.new("RGBA", SIZE)
    # 逆向取样同一裁片。后裙角和前裙角各自抬落，白衬裙与黑裙共用折线。
    # 腰口上不施加剪切，因而围裙系带始终与马甲相接。
    for y in range(32 + bob, 44 + bob):
        for x in range(3, 37):
            across = max(0, min(1, (x - waist_x - 10) / 20))
            drift = lerp(back[0], front[0], across)
            lift = lerp(back[1], front[1], across)
            t = (y - bob - 32) / (9 + lift)
            sy = round(32 + 9 * t)
            sx = round(x - waist_x - drift * min(t, 1))
            result.putpixel((x, y), layer.getpixel((sx, sy)))
    return result


def moving_waistcoat(layer, torso, sway):
    fitted = bend(layer, torso)
    tip_y = fitted.getbbox()[3] - 1
    tip_row = fitted.crop((0, tip_y, 40, tip_y + 1)).getbbox()
    split = (tip_row[0] + tip_row[2]) // 2
    root_y = tip_y - 2  # 最下一排金扣以下，尖摆只有三行。
    result = fitted.copy()
    result.paste((0, 0, 0, 0), (0, root_y, 40, tip_y + 1))
    swings = (
        (0, split, round(sway.hem_back[0] * 0.4), round(-sway.hem_back[1] * 0.4)),
        (split, 40, round(sway.apron[0] * 0.6), 0),
    )
    for left, right, drift, lift in swings:
        strips = []
        for y in range(root_y, tip_y + 1):
            strip = fitted.crop((left, y, right, y + 1))
            bounds = strip.getbbox()
            strips.append((left + bounds[0], strip.crop(bounds)))
        (root_x, root), (mid_x, middle), (tip_x, tip) = strips
        if lift:
            # 后片翻起一格，根部略收窄，末端仍保留原稿的一格深色。
            root = root.resize((root.width - 1, 1), NEAREST)
        else:
            # 中段在根部宽度内偏转，向前摆时不会在三角形外缘挤出凸点。
            mid_x = max(root_x, min(mid_x + round(drift * 2 / 3), root_x + root.width - middle.width))
            result.paste(middle, (mid_x, root_y + 1))
        result.paste(root, (root_x, root_y))
        result.paste(tip, (tip_x + drift, tip_y - lift))
    return result


def pose_layers(row, standing):
    far_ear, rear_hair, far_arm, _, _, blouse, slip, skirt, apron, vest, bow, near_arm, face, fringe, cap, near_ear = standing
    head = frame(ARMOR / "Elaina2head.png", row)
    dx, dy = head_offset(face, head)
    sway = SWAY[row]
    waist = 1
    torso = [(0, dx, dy), (24, dx, dy), (27, 2, dy), (32, waist, dy), (55, waist, dy)]
    petticoat = skirt_panel(slip, waist, dy, sway.hem_back, sway.hem_front)
    overskirt = skirt_panel(skirt, waist, dy, sway.hem_back, sway.hem_front)
    bib = skirt_panel(apron, waist, dy, sway.hem_back, sway.apron)
    cloth = composite([petticoat, overskirt, bib])
    far_leg, near_leg = [running_leg(leg, x + waist, 33 + dy, cloth)
                         for leg, x in zip(LEGS[row], (22, 19), strict=True)]
    ear = moving_ear(near_ear, dx, dy, sway)
    other_ear = move_hair(far_ear, dx, dy, [(0, 0, 0), (15, 0, 0), (19, 0, 0),
                                            (23, sway.far_ear_x, min(0, sway.ear_y + 1))])
    curl_lift = min(0, sway.ear_y + 1)
    hair = move_hair(rear_hair, dx, dy, [(0, 0, 0), (18, 0, 0), (23, sway.cheek, 0),
                                         (26, sway.rear_curl, curl_lift), (28, sway.rear_curl, curl_lift)])
    return [
        other_ear, hair, running_arm(row, False, far_arm), far_leg, near_leg,
        bend(blouse, torso), petticoat, overskirt, bib, moving_waistcoat(vest, torso, sway), bend(bow, torso),
        running_arm(row, True, near_arm), shifted(face, dx, dy), front_locks(fringe, dx, dy, sway),
        shifted(cap, dx, dy), ear,
    ]


def source_plates(row):
    return [frame(ARMOR / name, row) for name in ("身体部分_Orig.png", "Elaina2legs.png", "Elaina2head.png")]


def check_connected(image, label):
    alpha = image.getchannel("A")
    y = alpha.getbbox()[1]
    x = next(x for x in range(image.width) if alpha.getpixel((x, y)))
    ImageDraw.floodfill(alpha, (x, y), 127)
    assert alpha.histogram()[255] == 0, label


def verify_pose(row, pose, parts, standing, sprite, reference):
    _, legs, head = reference
    dx, dy = head_offset(standing[12], head)
    assert colour_points(sprite, SYARO_IRIS) == colour_points(head, IRIS), row
    for index in (12, 14):
        assert parts[index].tobytes() == shifted(standing[index], dx, dy).tobytes(), (row, index)
    for index in (0, 2, 3, 4, 11, 13, 15):
        check_connected(parts[index], (row, index))
    check_connected(sprite, row)

    gold = {"e9b85d"}
    assert colour_points(parts[9], gold) == {(x + 1, y + dy) for x, y in colour_points(standing[9], gold)}
    tips = []
    for left, right in ((0, 22), (22, 40)):
        panel = parts[9].crop((left, 35 + dy, right, 56))
        bottom = panel.getbbox()[3] - 1
        x, _, end, _ = panel.crop((0, bottom, panel.width, bottom + 1)).getbbox()
        assert end == x + 1, (row, "马甲尖摆")
        tips.append((left + x, 35 + bottom))
    if pose == 9:
        assert tips == [(19, 37), (26, 37)], (row, tips)
    if pose == 12:
        assert tips == [(17, 36), (24, 37)], (row, tips)

    for index, side in ((2, "远"), (11, "近")):
        arm = parts[index]
        original = frame(ARMS / (side + "臂_补全.png"), row - 7)
        palm = colour_points(original, PALM)
        for xy in palm:
            assert arm.getpixel(xy) == PALM[bytes(original.getpixel(xy)[:3]).hex()], (row, side, xy)
        # 单层仍有四行短泡袖。远掌隐在围裙后时仍保留掌稿。
        top = arm.getbbox()[1]
        for y in range(top, top + 4):
            colours = {arm.getpixel((x, y)) for x in range(40) if arm.getpixel((x, y))[3]}
            assert colours and colours <= {RGBA[c] for c in "now"}, (row, side, y)
        assert bool(palm) == (side == "近" or pose != 13)
        if side == "远" and pose == 13:
            assert arm.getbbox()[3] == original.getbbox()[3] == 31
        without = composite([layer for i, layer in enumerate(parts) if i != index])
        visible = {xy for xy in palm if sprite.getpixel(xy) != without.getpixel(xy)}
        assert visible == (palm if side == "近" or pose in (10, 11, 12) else set()), (row, side)

    floor = legs.getbbox()[3] - 1
    assert sprite.getbbox()[3] == floor + 1, row
    old = {x for x in range(40) if legs.getpixel((x, floor))[3]}
    new = {x for x in range(40) if sprite.getpixel((x, floor))[3]}
    # 09 的低帮鞋侧面沿用立绘的后跟缺口，前掌和后跟仍落在原脚的两端。
    assert new == old - ({24} if pose == 9 else set()), (row, old, new)
    for index, design in zip((3, 4), LEGS[pose], strict=True):
        strap_y = design.top + len(design.thigh_and_sock)
        ankle = (design.strap_x + 1, strap_y)
        assert legs.getpixel(ankle)[3] and parts[index].getpixel(ankle) == RGBA["x"], (row, ankle)
        hip = (23 if index == 3 else 20, 33 + dy)
        assert parts[index].getpixel(hip)[3] and parts[7].getpixel(hip)[3], (row, hip)
    if pose == 13:
        assert parts[3].getbbox()[3] == 52


def put_sprite(board, sprite, x, y, zoom):
    enlarged = sprite.resize((sprite.width * zoom, sprite.height * zoom), NEAREST)
    board.paste(enlarged, (x, y), enlarged)


def comparison(standing, references, sprites):
    board = Image.new("RGB", (1276, 938), "#f4f0e8")
    draw = ImageDraw.Draw(board)
    ink, muted, line, well = "#353231", "#59635f", "#d4cdc1", "#9eafa7"
    font = ImageFont.truetype("msyh.ttc", 17)
    title = ImageFont.truetype("msyhbd.ttc", 32)
    draw.text((28, 16), "桐间纱路　空手跑步", font=title, fill=ink)
    draw.text((1248, 38), "向右　／　每帧 40 × 56 px", font=font, fill=muted, anchor="rm")
    draw.line((28, 70, 1248, 70), fill=line)
    draw.text((112, 99), "动画官方全身立绘", font=font, fill=ink, anchor="mt")
    official = read_rgba(CHARACTER / "制作/syaro_body.png")
    official = official.crop(official.getchannel("A").getbbox())
    official.thumbnail((180, 275), Image.Resampling.LANCZOS)
    board.paste(official, (112 - official.width // 2, 135), official)
    draw.text((112, 460), "站姿定稿", font=font, fill=ink, anchor="mt")
    draw.rounded_rectangle((26, 493, 199, 731), radius=6, fill=well)
    put_sprite(board, standing, 32, 500, 4)
    draw.line((222, 89, 222, 841), fill=line)

    for block, first in enumerate((0, 7)):
        top = 87 + block * 390
        count = min(7, len(sprites) - first)
        for index, (label, images) in enumerate((("伊蕾娜", references), ("纱路", sprites))):
            y = top + 28 + 175 * index
            draw.text((258, y + 82), label, font=font, fill=muted, anchor="mm")
            draw.rectangle((295, y, 295 + count * 136 - 8, y + 168), fill=well)
            for column in range(count):
                x = 299 + column * 136
                if index == 0:
                    draw.text((x + 60, top), f"{first + column + 7:02}", font=font, fill=muted, anchor="mt")
                put_sprite(board, images[first + column], x, y, 3)
                draw.line((x + 4, y + 168, x + 115, y + 168), fill="#82978b")
    draw.line((28, 858, 1248, 858), fill=line)
    draw.text((28, 895), "完整循环　1×", font=font, fill=muted, anchor="lm")
    for i, sprite in enumerate(sprites):
        x = 190 + 82 * i
        put_sprite(board, sprite, x, 868, 1)
    board.save(HERE / "逐帧对照.png")


def main():
    portrait = read_ora(STANDING / "桐间纱路.ora", STANDING / "图层", STANDING / "桐间纱路.png")
    names, standing = list(portrait), list(portrait.values())
    assert len(standing) == 16 and all(layer.size == SIZE for layer in standing)
    poses = {pose: pose_layers(pose, standing) for pose in sorted(set(SLOTS))}
    plates = [poses[pose] for pose in SLOTS]
    sprites = [composite(layers) for layers in plates]
    assert len({sprite.tobytes() for sprite in sprites}) == 8
    reference_frames = []
    for row, (pose, layers, sprite) in enumerate(zip(SLOTS, plates, sprites, strict=True), 7):
        reference = source_plates(row)
        if row != pose:
            for source, unique in zip(reference, source_plates(pose), strict=True):
                assert source.tobytes() == unique.tobytes(), (row, pose)
            for side in ("近", "远"):
                strip = ARMS / (side + "臂_补全.png")
                assert frame(strip, row - 7).tobytes() == frame(strip, pose - 7).tobytes()
        verify_pose(row, pose, layers, standing, sprite, reference)
        reference_frames.append(composite(reference))

    by_layer, by_frame = OUT / "图层", OUT / "逐帧"
    by_layer.mkdir(parents=True, exist_ok=True)
    by_frame.mkdir(exist_ok=True)
    merged = atlas(sprites)
    sheets = [atlas(group) for group in zip(*plates, strict=True)]
    stem = OUT / "桐间纱路_07-19"
    for name, sheet in zip(names, sheets, strict=True):
        sheet.save(by_layer / (name + ".png"))
    merged.save(stem.with_suffix(".png"))
    write_ora(stem.with_suffix(".ora"), names, sheets, merged)
    saved = read_ora(stem.with_suffix(".ora"), by_layer, stem.with_suffix(".png"))
    for name, expected in zip(names, sheets, strict=True):
        sheet = saved[name]
        assert sheet.size == (40, 728) and sheet.tobytes() == expected.tobytes()
        assert set(sheet.getchannel("A").getextrema()) == {0, 255}
        assert sum(sheet.getchannel("A").histogram()[1:255]) == 0
    for index, sprite in enumerate(sprites):
        path = by_frame / f"{7 + index:02}.png"
        sprite.save(path)
        assert read_rgba(path).tobytes() == frame(stem.with_suffix(".png"), index).tobytes() == sprite.tobytes()

    cards = [study["card"](sprite, "#92a79e", "#798f84") for sprite in sprites]
    gif_path = OUT / "桐间纱路跑步.gif"
    cards[0].save(gif_path, save_all=True, append_images=cards[1:], duration=FRAME_MS,
                  loop=0, disposal=2, optimize=False)
    with Image.open(gif_path) as gif:
        assert gif.n_frames == 13 and gif.info["loop"] == 0
        for i, expected in enumerate(cards):
            gif.seek(i)
            assert gif.info["duration"] == FRAME_MS and gif.convert("RGB").tobytes() == expected.tobytes(), i
    comparison(composite(standing), reference_frames, sprites)
    print("07–19 共 13 格、8 个姿势。16 层 ORA、透明帧条、逐帧 PNG 与 90 ms 循环 GIF 已回读核对。")


if __name__ == "__main__":
    main()
