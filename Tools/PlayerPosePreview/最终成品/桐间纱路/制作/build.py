"""从装备第 00 帧的定位和逐格画稿重建桐间纱路的站姿。"""

from io import BytesIO
from pathlib import Path
from runpy import run_path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo


HERE = Path(__file__).resolve().parent
POSE = HERE.parents[2]
OUT = HERE.parent / "立绘"
ARMOR = POSE.parents[1] / "Items/Armors/新版身体"
OFFICIAL = "https://gochiusa.com/chara/syaro.html"
SOURCE_IMAGE = "https://gochiusa.com/core_sys/images/main/cont/chara/syaro_body.png"
SIZE = (40, 56)
NN = Image.Resampling.NEAREST

# 点号留空。前发以 i 铺亮面，g 画转折，d 收住缝底和卷根，也用作后发的主色。
COLORS = {
    "b": "916953", "c": "ad825e", "d": "cda877", "g": "e8c88e", "i": "ffebad",
    "p": "ffeadc", "u": "efc4ae", "s": "d8a08b", "t": "b66762",
    "e": "343039", "v": "28636a", "z": "48a8a2", "r": "fafaf3",
    "l": "574d5b", "m": "918998", "n": "b9b3bf", "o": "d8d5dc",
    "w": "f2eff1", "f": "fffcf6",
    "k": "292631", "q": "37313c", "x": "49414c", "y": "60535d",
    "G": "e9b85d",
}
RGBA = {key: ImageColor.getcolor("#" + value, "RGBA") for key, value in COLORS.items()}
SKIN = {"fee9dd": "p", "ecbca9": "u", "d59e89": "s",
        "d8a08b": "s", "b86969": "t", "d9a28c": "s"}


def native(path):
    with Image.open(path) as im:
        return im.convert("RGBA")


def first_frame(file, column=0):
    return native(ARMOR / file).crop((40 * column, 0, 40 * column + 40, 56))


def recolor(frame, mapping):
    piece = frame.copy()
    for x in range(piece.width):
        for y in range(piece.height):
            color = frame.getpixel((x, y))
            key = mapping.get(bytes(color[:3]).hex()) if color[3] else None
            piece.putpixel((x, y), RGBA[key] if key else (0, 0, 0, 0))
    return piece


def paint(y, scanlines, onto=None):
    image = onto if onto is not None else Image.new("RGBA", SIZE)
    for offset, (left, line) in enumerate(scanlines):
        for column, key in enumerate(line, left):
            if key != ".":
                image.putpixel((column, y + offset), RGBA[key])
    return image


def head():
    # 沿原帧下巴收口，补全藏在齐刘海下的额头。眼线、眼白与虹膜仍取原帧。
    eyes = {"2d2934": "e", "9296fd": "z", "575aad": "v", "f7f7f2": "r"}
    face = paint(14, [
        (18, "uppppppu"), (17, "uppppppppu"), (17, "uppppppppu"),
        (17, "uppppppppu"), (17, "uppppppppu"), (16, "upppppppppu"),
        (16, "upppppppppu"), (17, "upppppppu"), (17, "upppppppu"),
        (18, "upppppu"),
    ])
    # 分缝的金色止于第 17 行，下一格已经是发尖投在皮肤上的暖影。
    paint(18, [(19, "st...t"), (18, "u..uuu.u"), (21, "uu")], face)
    face.alpha_composite(recolor(first_frame("Elaina2head.png"), eyes))
    bangs = paint(9, [
        (17, "iiiiiii"),
        (15, "giiiiiiiiig"),
        (14, "giiiiiiiiiiig"),
        (13, "giiiiiiiiiiiiig"),
        (13, "giiiiiiiiiiiiiii"),
        (12, "giiiiiiigiiiiiiii"),
        (12, "giiiiiiigiiiiiiii"),
        (12, "giiiiiiigiiigiiii"),
        (12, "giiiiiigdiiidiiig"),
        (12, "ggiiiig..iig.giig"),
        (12, "ggiiii...ig...iig"),
        (12, "dgiiii........iig"),
        (12, "dggiii........iig"),
        (12, "dggiii........iig"),
        (13, "ggiiig......iig"),
        (13, "dgiiig.....iig"),
        (14, "ggiig....iig"),
        (15, "gig.....ig"),
        (14, "gg.......g"),
    ])
    return face, bangs


def legs():
    # 裙底之下先沿用原帧两腿内收的斜率，白袜的厚度和搭扣鞋另外绘制。
    template = recolor(first_frame("Elaina2legs.png"), SKIN)
    near, far = Image.new("RGBA", SIZE), Image.new("RGBA", SIZE)
    near.paste(template.crop((13, 41, 21, 45)), (13, 41))
    far.paste(template.crop((21, 41, 28, 45)), (21, 41))
    paint(36, [(18, "sss"), (18, "sss"), (17, "ssss"), (17, "ssss"),
               (17, "sss")], near)
    paint(36, [(21, "sss"), (21, "sss"), (21, "ssss"), (22, "sss"),
               (22, "sss")], far)
    paint(45, [
        (16, "nww"), (15, "oww"), (15, "oww"),
        (14, "now"), (14, "oww"), (14, "oww"), (14, "qxq"),
        (14, "qow"), (14, "qowx"), (14, "qxyyx"), (14, "kkqqx"),
    ], near)
    paint(45, [
        (23, "nww"), (23, "oww"), (24, "ow"),
        (24, "now"), (24, "oww"), (24, "oww"), (24, "qxx"),
        (24, "qow"), (24, "qowx"), (24, "qxxyy"), (24, "k.kqq"),
    ], far)
    return far, near


def arms():
    near_palm = recolor(first_frame("Elaina2body.png", 2), SKIN)
    far_palm = recolor(first_frame("Elaina2body.png", 8), SKIN)
    # 泡袖的最宽处在肩头下方，下一行束口。裸臂沿肘弯接回原站姿的腕饰和掌面。
    near = paint(25, [
        (16, "ow"), (14, "owww"), (13, "nowww"), (14, "now"),
        (14, "ssu"), (14, "upp"), (13, "upp"), (13, "ppp"),
        (13, "ppp"), (13, "pp"), (12, "pp"),
        (11, "nowx"), (11, "kqxq"), (13, "q"),
    ])
    # 伊蕾娜第 00 帧的远肩贴近躯干，肘下才逐渐向掌面外斜。内侧一格暖肤色收住亮面。
    far = paint(25, [
        (24, "no"), (23, "noow"), (23, "noww"), (24, "now"),
        (24, "ssu"), (24, "uup"), (25, "up"), (25, "up"),
        (25, "up"), (26, "up"), (26, "up"), (27, "up"),
        (26, "noxw"), (26, "kqxq"),
    ])
    near.alpha_composite(near_palm)
    far.alpha_composite(far_palm)
    return far, near


def costume():
    blouse = paint(22, [
        (20, "ss"), (20, "ss"), (20, "tt"), (17, "nowwswnm"),
        (16, "noffwofwom"), (16, "owfwnofwwn"), (16, "owwwnfowwn"),
        (16, "nowwofnwwn"), (17, "owwnfown"), (18, "owfnown"),
        (18, "nowwnon"), (17, "noowwnon"), (17, "noowwoown"),
    ])
    # 白衬裙从腰到裙沿完整铺开。黑裙的下边短一格，露出衬裙的细褶。
    petticoat = paint(32, [
        (18, "noowwwn"), (17, "noowwwon"), (16, "mnoowwwwon"),
        (15, "nooowwwwwon"), (14, "mnooowwwwwwoon"), (12, "mnoooowwwwwwwwoom"),
        (11, "mnooooowwwwwwwwwwon"), (10, "mnooooowwwwwwwwwwoonm"),
        (10, "noowwnowwownowwwonown"), (13, "oonwoonowwownowon"),
    ])
    skirt = paint(32, [
        (18, "kqxxxqk"), (17, "qxxxyxxq"), (16, "kqxxxyxxqk"),
        (15, "kqxxxxyxxqxk"), (14, "kqxxxyyxxqxyxk"),
        (13, "qyxqxyyyxqxyyqxk"), (11, "kqyxqxyyyxqxyyyqxxk"),
        (10, "kqyxqxyyyxqxyyyqxyxqk"), (11, "qyxkqxxyyyqxyyqxyxq"),
        (16, "q...qqxxxq..q"),
    ])
    apron = paint(32, [
        (20, "noonn"), (17, "noowwwon"),
        (13, "nn..noowwwown"), (12, "mnm.nowwwfwwwon"),
        (13, "no.mnwwffwwwwon"), (13, "o..nowwffwwwoon"),
        (13, "n..mowffwwwoow"), (16, "onwoowwwon"),
        (18, "o..ow"),
    ])
    waistcoat = paint(25, [
        (16, "qx.......k"), (16, "qx.......q"), (16, "xx.......q"),
        (16, "xx.......q"), (16, "qxx.....qq"), (17, "qxx...xq"),
        (18, "qxGxxGq"), (18, "qxyxxxq"), (17, "qxxxxxyq"),
        (16, "kqxGxxxGxq"), (16, "qxxq..xxxq"), (17, "qx....xxq"),
        (18, "q.....q"),
    ])
    bow = paint(25, [
        (19, "x..q"), (19, "qyGxq"), (20, "kqqx"), (19, "xq..q"),
    ])
    return blouse, petticoat, skirt, apron, waistcoat, bow


def plates():
    rear_hair = paint(12, [
        (15, "ddddddddddd"), (14, "ddddddddddddd"),
        (13, "ddddddddddddddd"), (12, "dddddddddddddddd"),
        (12, "ddddddddddddddddd"), (12, "ddddddddddddddddd"),
        (12, "ddddddddddddddddd"), (12, "cdddddddddddddddd"),
        (11, "cdddddddddddddddddd"), (11, "cdddddddddddddddddd"),
        (10, "cddddddddddddddddddd"), (10, "cddddddddddddddddddd"),
        (10, "cddddddccccccddddddc"), (9, "cddddddcccbbccddddddc"),
        (10, "ddd..ccccbbcc.dddcc"), (11, "dd...cc.....c..ddc"),
        (10, "cd....c"),
    ])
    # 远侧布耳先往头后收，转向右侧时只露出末段。
    far_ear = paint(14, [
        (25, "qo"), (25, "no"), (26, "on"), (27, "on"),
        (27, "oon"), (28, "oon"), (29, "oon"), (29, "oon"),
        (30, "oon"), (30, "nn"),
    ])
    cap = paint(7, [
        (18, "www"), (16, "wwowww.ww"), (15, "wwwqqqqqww"),
        (14, "owqqww...qqww"), (13, "owqwo.......qwo"),
        (12, "owqwo........qwo"), (12, "wqwo..........qw"),
        (11, "owqo...........qw"), (11, "wqo.............o"),
    ])
    near_ear = paint(15, [
        (11, "qo"), (11, "wo"), (10, "wwo"), (10, "wwo"), (9, "wwo"),
        (8, "wwwo"), (7, "wwwo"), (6, "wwwo"), (6, "wwoo"), (6, "ooo"),
    ])
    far_arm, near_arm = arms()
    far_leg, near_leg = legs()
    blouse, petticoat, skirt, apron, waistcoat, bow = costume()
    face, bangs = head()
    return [
        ("远耳 · 垂耳缎带", far_ear),
        ("后发 · 蜂蜜色外翘短卷", rear_hair),
        ("远臂 · 泡袖与腕饰", far_arm),
        ("远腿 · 白长袜与搭扣鞋", far_leg),
        ("近腿 · 白长袜与搭扣鞋", near_leg),
        ("衬衫 · 颈部与前襟褶饰", blouse),
        ("衬裙 · 白色荷叶边", petticoat),
        ("外裙 · 炭黑褶面", skirt),
        ("围裙 · 系带与褶边", apron),
        ("马甲 · 双排黄铜扣", waistcoat),
        ("领结 · 黑缎与金扣", bow),
        ("近臂 · 泡袖与腕饰", near_arm),
        ("面部 · 青碧色双眼", face),
        ("前发 · 齐刘海与贴脸卷梢", bangs),
        ("发箍 · 黑带与白色褶饰", cap),
        ("近耳 · 垂耳缎带", near_ear),
    ]


def composite(images):
    result = Image.new("RGBA", SIZE)
    for im in images:
        result.alpha_composite(im)
    return result


def put(canvas, im, center, top, scale):
    enlarged = im.resize((im.width * scale, im.height * scale), NN)
    canvas.paste(enlarged, (center - enlarged.width // 2, top), enlarged)


def guide(images, full):
    board = Image.new("RGB", (1460, 980), "#f5f1e9")
    draw = ImageDraw.Draw(board)
    dark, mute, rule = "#292d33", "#585e63", "#c7c4ba"
    well, accent = "#d4d8d7", "#a37840"
    bold, regular = "msyhbd.ttc", "msyh.ttc"

    def label(x, y, words, size=18, color=dark, font=regular):
        draw.text((x, y), words, fill=color, font=ImageFont.truetype(font, size), anchor="lt")

    def centered(x, y, words, size=17):
        draw.text((x, y), words, fill=mute, font=ImageFont.truetype(regular, size), anchor="mt")

    label(38, 26, "桐间纱路", 43, font=bold)
    label(252, 42, "SYARO KIRIMA", 28, accent, "georgia.ttf")
    label(38, 85, "请问您今天要来点兔子吗？　／　Fleur du Lapin 店员制服", 19, mute)
    label(1178, 47, "向右空手站姿   ·   40 × 56 px", 18)
    draw.line((38, 121, 1422, 121), fill=rule, width=2)

    label(38, 143, "动画官方全身设定", 21, font=bold)
    label(318, 143, "像素立绘", 21, font=bold)
    label(626, 143, "站姿与面部核对", 21, font=bold)
    draw.rounded_rectangle((318, 186, 588, 538), 8, fill=well)
    reference = native(HERE / "syaro_body.png")
    reference = reference.crop(reference.getchannel("A").getbbox())
    reference.thumbnail((248, 350), Image.Resampling.LANCZOS)
    board.paste(reference, (168 - reference.width // 2, 361 - reference.height // 2), reference)
    put(board, full, 453, 185, 6)
    put(board, full, 550, 466, 1)
    label(38, 551, "动画官网   gochiusa.com", 15, mute)
    label(318, 551, "6× 合成　／　右下为 1× 原尺寸", 15, mute)

    refs = [
        ("伊蕾娜", native(POSE / "图解/伊蕾娜无帽站姿.png")),
        ("Saber", native(POSE / "图解/画师侧面鞋/画师空手站姿.png")),
        ("天童爱丽丝", native(POSE / "最终成品/天童爱丽丝/立绘/天童爱丽丝.png")),
        ("艾莉丝", native(POSE / "最终成品/艾莉丝（无斗篷）/立绘/艾莉丝.png")),
        ("桐间纱路", full),
    ]
    draw.line((626, 355, 1422, 355), fill=rule)
    for i, (name, im) in enumerate(refs):
        x = 704 + i * 160
        put(board, im, x, 187, 3)
        centered(x, 365, name)
        put(board, im, x - 22, 397, 1)
        crop = im.crop((11, 15, 30, 27))
        put(board, crop, x + 20, 415, 1)
        put(board, crop, x, 462, 6)
    label(626, 551, "同脚底线 3×　／　原尺寸全身与脸部 1×　／　同原点脸部至领口 6×", 15, mute)

    draw.line((38, 595, 1422, 595), fill=rule, width=2)
    label(38, 616, "独立图层", 22, font=bold)
    label(174, 621, "由后向前叠合", 17, mute)
    for i, (name, im) in enumerate(images.items()):
        x = 38 + (i % 8) * 174
        y = 660 + (i // 8) * 155
        draw.rounded_rectangle((x, y, x + 160, y + 115), 6, fill=well)
        put(board, im, x + 80, y + 2, 2)
        centered(x + 80, y + 123, name.partition(" · ")[0])
    info = PngInfo()
    info.add_itxt("Reference", OFFICIAL)
    info.add_itxt("Reference image", SOURCE_IMAGE)
    board.save(OUT / "桐间纱路分层图.png", pnginfo=info)


def verify(illustration, full):
    paths = sorted((OUT / "图层").glob("*.png"))
    disk = {path.stem: native(path) for path in paths}
    assert list(disk) == list(illustration)
    assert composite(disk.values()).tobytes() == full.tobytes() == native(OUT / "桐间纱路.png").tobytes()
    assert full.resize((400, 560), NN).tobytes() == native(OUT / "桐间纱路_10倍预览.png").tobytes()
    with ZipFile(OUT / "桐间纱路.ora") as archive:
        nodes = ET.fromstring(archive.read("stack.xml")).findall("stack/layer")[::-1]
        assert [node.get("name") for node in nodes] == list(disk)
        for node in nodes:
            name = node.get("name")
            plate = disk[name]
            saved = Image.open(BytesIO(archive.read(node.get("src")))).convert("RGBA")
            assert saved.size == plate.size == SIZE and plate.getbbox()
            assert node.get("x") == node.get("y") == "0"
            assert set(plate.getchannel("A").get_flattened_data()) <= {0, 255}
            assert plate.tobytes() == saved.tobytes() == illustration[name].tobytes()
        merged = Image.open(BytesIO(archive.read("mergedimage.png"))).convert("RGBA")
        assert merged.tobytes() == full.tobytes()
    for xy, key in {
        (20, 14): "g", (20, 16): "g", (20, 17): "d", (20, 18): "t",
        (19, 19): "e", (20, 19): "e", (24, 19): "e", (19, 21): "r",
        (20, 21): "z", (24, 21): "z", (21, 23): "p", (20, 24): "t", (21, 24): "t",
        (20, 31): "G", (23, 31): "G", (19, 34): "G", (23, 34): "G",
    }.items():
        assert full.getpixel(xy) == RGBA[key], (xy, key, full.getpixel(xy))
    parts = {name.split(" ", 1)[1].partition(" · ")[0]: im for name, im in disk.items()}
    bodice = composite(parts[name] for name in ("衬衫", "衬裙", "外裙", "围裙", "马甲"))
    for y in (31, 32):
        assert bodice.crop((0, y, 40, y + 1)).getbbox() == (18, 0, 25, 1)
    cloth = {RGBA[key] for key in "now"}
    bare_skin = {RGBA[key] for key in "sup"}
    for plate, slot, wrist_y in [(parts["远臂"], 8, 37), (parts["近臂"], 2, 36)]:
        for y in range(28, wrist_y):
            row = plate.crop((0, y, SIZE[0], y + 1))
            colors = {pixel for pixel in row.get_flattened_data() if pixel[3]}
            assert colors and colors <= (cloth if y == 28 else bare_skin), (slot, y)
        original_arm = first_frame("Elaina2body.png", slot)
        if slot == 8:
            for y in range(29, wrist_y):
                xs = [x for x in range(SIZE[0]) if plate.getpixel((x, y))[3]]
                assert all(original_arm.getpixel((x, y))[3] for x in xs)
                assert len(xs) == (3 if y < 31 else 2)
        hand = recolor(original_arm, SKIN)
        pixels = [(x, y) for y in range(56) for x in range(40) if hand.getpixel((x, y))[3]]
        assert len(pixels) == 5
        assert all(plate.getpixel(xy) == hand.getpixel(xy) for xy in pixels)
    assert parts["远腿"].getbbox()[3] == parts["近腿"].getbbox()[3] == 56
    assert all(full.getpixel((x, 55))[3] == 0 for x in range(19, 24))
    assert all(full.getpixel((x, 42)) == RGBA["s"] for x in (18, 23))


def main():
    layers = {f"{i:02} {name}": im for i, (name, im) in enumerate(plates(), 1)}
    folder = OUT / "图层"
    folder.mkdir(parents=True, exist_ok=True)
    for name, im in layers.items():
        im.save(folder / (name + ".png"))
    full = composite(layers.values())
    full.save(OUT / "桐间纱路.png")
    full.resize((400, 560), NN).save(OUT / "桐间纱路_10倍预览.png")
    # 复用角色预览工具的分层 ORA 写入与回读，站姿同样使用 40 格宽的画布。
    write_ora = run_path(str(POSE / "跑步研究/爱丽丝五帧审稿/build.py"))["ora"]
    write_ora(OUT / "桐间纱路.ora", list(layers), list(layers.values()), full)
    verify(layers, full)
    guide(layers, full)
    print(f"{full.size[0]} × {full.size[1]}，{len(layers)} 层 PNG、ORA 与合成图逐格一致。")


if __name__ == "__main__":
    main()
