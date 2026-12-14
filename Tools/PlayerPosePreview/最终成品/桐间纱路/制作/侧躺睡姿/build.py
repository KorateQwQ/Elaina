"""从侧躺动作的逐格画稿导出对齐图层、透明 PNG、ORA 与审稿图。"""
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont, ImageOps


HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1]
POSES = CHARACTER.parents[1]
OUT = CHARACTER / "侧躺睡姿"
NAME = "桐间纱路_侧躺睡姿"

io = run_path(str(POSES / "跑步研究/桐间纱路/run.py"))
art = io["standing_art"]
FRAME_SIZE, INK = art["SIZE"], art["RGBA"]
SIZE = FRAME_SIZE[::-1]
NN = Image.Resampling.NEAREST
PAPER, WELL, TEXT = "#f5f1e9", "#acbbbe", "#30353b"
TRANSFORMS = {"same": None, "transpose": Image.Transpose.TRANSPOSE, "clockwise": Image.Transpose.ROTATE_270}


def stamp_standing(layer, fields, standing):
    slot, left, top, right, bottom = map(int, fields[:5])
    transform = TRANSFORMS[fields[5]]
    x, y = map(int, fields[6:])
    assert 0 <= left < right <= FRAME_SIZE[0] and 0 <= top < bottom <= FRAME_SIZE[1]
    piece = standing[slot].crop((left, top, right, bottom))
    if transform is not None:
        piece = piece.transpose(transform)
    assert 0 <= x <= SIZE[0] - piece.width and 0 <= y <= SIZE[1] - piece.height
    layer.alpha_composite(piece, (x, y))


def read_drawing(path, standing):
    layers = {}
    image = None
    index = -1
    column = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            name = line[1:-1]
            assert name.startswith(f"{len(layers) + 1:02d} "), (number, name)
            image = layers[name] = Image.new("RGBA", SIZE)
            index = -1
        elif line.startswith(("@", "|")):
            column = line[0] == "|"
            index = int(line[1:])
        elif line.startswith("S "):
            assert image is not None, (number, line)
            stamp_standing(image, line.split()[1:], standing)
        else:
            start, pixels = line.split()
            assert index >= 0 and image is not None, (number, line)
            for point, key in enumerate(pixels, int(start)):
                x, y = (index, point) if column else (point, index)
                assert 0 <= x < SIZE[0] and 0 <= y < SIZE[1], (number, line)
                if key != ".":
                    image.putpixel((x, y), INK[key])
            index += 1
    return layers


def zoom(image, scale):
    return image.resize((image.width * scale, image.height * scale), NN)


def size_comparison(standing, full, length):
    board = Image.new("RGB", (456, 276), "#d4dddd")
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype("msyh.ttc", 16)
    for image, center, label in ((standing, 96, "站姿"), (full, 319, "侧躺")):
        cut = image.crop(image.getbbox())
        enlarged = zoom(cut, 4)
        board.paste(enlarged, (center - enlarged.width // 2, 211 - enlarged.height), enlarged)
        draw.text((center, 227), f"{label}　{length} px", font=font, fill=TEXT, anchor="mt")
    draw.line((22, 211, 434, 211), fill="#b5c2c3")
    note = ImageFont.truetype("msyh.ttc", 12)
    draw.text((20, 254), "同倍率 4×", font=note, fill="#526064", anchor="lt")
    draw.text((268, 15), "原尺寸 1×", font=note, fill="#526064", anchor="lt")
    for image, x in ((standing, 269), (full, 317)):
        cut = image.crop(image.getbbox())
        board.paste(cut, (x, 88 - cut.height), cut)
    return board


def review_sheet(layers, full, standing):
    board = Image.new("RGB", (1408, 752), PAPER)
    draw = ImageDraw.Draw(board)

    def label(x, y, text, size=17, bold=False):
        font = ImageFont.truetype("msyhbd.ttc" if bold else "msyh.ttc", size)
        draw.text((x, y), text, font=font, fill=TEXT, anchor="lt")

    def stamp(image, center_x, center_y):
        xy = (center_x - image.width // 2, center_y - image.height // 2)
        board.paste(image, xy, image)

    label(32, 24, "桐间纱路　侧躺睡姿", 32, True)
    label(1032, 35, "原帧 40 × 56 px　 /　 横向 56 × 40 px", 16)
    draw.line((32, 76, 1376, 76), fill="#cec7bb")

    costume = art["native"](CHARACTER / "制作/syaro_body.png")
    costume = costume.crop(costume.getbbox())
    costume.thumbnail((160, 283), Image.Resampling.LANCZOS)
    stamp(costume, 112, 251)
    label(32, 89, "动画官方全身设定", 16, True)

    reference = ImageOps.mirror(art["native"](HERE / "参考_用户提供.png"))
    pose = reference.crop(reference.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox())
    pose.thumbnail((560, 140), Image.Resampling.LANCZOS)
    label(224, 89, "用户绘制的动作参考　·　水平翻转", 16, True)
    draw.rectangle((224, 113, 844, 260), fill=WELL)
    stamp(pose, 534, 186)
    label(224, 270, "像素成稿　7×", 16, True)
    draw.rectangle((224, 294, 844, 441), fill=WELL)
    stamp(zoom(full.crop(full.getbbox()), 7), 534, 367)

    label(884, 89, "原尺寸　1×", 16, True)
    draw.rectangle((884, 113, 1376, 218), fill="#d5dad8")
    for source, cx in ((standing, 1045), (full, 1194)):
        cut = source.crop(source.getbbox())
        stamp(cut, cx, 196 - cut.height + cut.height // 2)
    refs = [
        ("伊蕾娜", art["native"](POSES / "图解/伊蕾娜无帽站姿.png")),
        ("Saber", art["native"](POSES / "图解/画师侧面鞋/画师空手站姿.png")),
        ("爱丽丝", art["native"](POSES / "最终成品/天童爱丽丝/立绘/天童爱丽丝.png")),
        ("纱路", standing),
    ]
    label(884, 270, "发顶至领口　3×", 16, True)
    for i, (name, portrait) in enumerate(refs):
        x = 921 + i * 100
        stamp(zoom(portrait.crop((9, 7, 31, 29)), 3), x, 352)
        label(x - 17, 399, name, 14)
    stamp(zoom(full.crop((6, 8, 29, 31)), 3), 1321, 352)
    label(1305, 399, "侧躺", 14)

    draw.line((32, 461, 1376, 461), fill="#cec7bb")
    label(32, 477, "独立图层", 21, True)
    label(144, 484, "从后向前叠放", 15)
    for i, (name, layer) in enumerate(layers.items()):
        x, y = 32 + i % 8 * 169, 517 + i // 8 * 117
        draw.rectangle((x, y, x + 162, y + 72), fill="#c7d0d0")
        stamp(zoom(layer.crop((0, 7, SIZE[0], 34)), 2), x + 81, y + 36)
        label(x + 3, y + 80, name.split(" · ")[0], 15)
    board.save(OUT / f"{NAME}_分层对照.png")
def check_native_scale(full, standing_full, layers, standing):
    parts = {int(name[:2]): layer for name, layer in layers.items()}
    left, _, right, _ = full.getbbox()
    _, top, _, bottom = standing_full.getbbox()
    assert (left, right) == (top, bottom), (full.getbbox(), standing_full.getbbox())
    for pose_id, stand_id in ((13, 14), (14, 15)):
        assert parts[pose_id].tobytes() == standing[stand_id].transpose(Image.Transpose.TRANSPOSE).tobytes()
    face = parts[12]
    old_face = standing[13].transpose(Image.Transpose.TRANSPOSE)
    assert face.getchannel("A").tobytes() == old_face.getchannel("A").tobytes()
    for y in range(SIZE[1]):
        for x in range(SIZE[0]):
            if not (19 <= x <= 21 and (18 <= y <= 21 or 24 <= y <= 25)):
                assert face.getpixel((x, y)) == old_face.getpixel((x, y))
    near_leg = parts[4].getbbox()
    original_leg = standing[5].getbbox()
    assert near_leg[2] - near_leg[0] == original_leg[3] - original_leg[1]
    # 直接比较定稿的前景手掌和鞋，连被肤色和白袜围住的扣带也必须能在合成图中找到。
    for slot, box, transform, x, y in (
        (12, (11, 36, 15, 40), Image.Transpose.ROTATE_270, 19, 25),
        (5, (14, 51, 19, 56), Image.Transpose.TRANSPOSE, 51, 25),
    ):
        piece = standing[slot].crop(box).transpose(transform)
        actual = full.crop((x, y, x + piece.width, y + piece.height))
        cutout = Image.new("RGBA", piece.size)
        cutout.paste(actual, mask=piece.getchannel("A"))
        assert cutout.tobytes() == piece.tobytes()
    return right - left


def main():
    folder_stand = CHARACTER / "立绘"
    stand_png = folder_stand / "桐间纱路.png"
    original = io["read_ora"](folder_stand / "桐间纱路.ora", folder_stand / "图层", stand_png)
    standing = {int(name[:2]): layer for name, layer in original.items()}
    stand_image = art["native"](stand_png)
    layers = read_drawing(HERE / "侧躺.pixels", standing)
    full = Image.new("RGBA", SIZE)
    for layer in layers.values():
        full.alpha_composite(layer)
    length = check_native_scale(full, stand_image, layers, standing)
    folder = OUT / "图层"
    folder.mkdir(parents=True, exist_ok=True)
    for name, layer in layers.items():
        layer.save(folder / f"{name}.png")
    flat, ora = OUT / f"{NAME}.png", OUT / f"{NAME}.ora"
    full.save(flat)
    frame_path = OUT / f"{NAME}_40x56原帧.png"
    full.transpose(Image.Transpose.ROTATE_270).save(frame_path)
    io["write_ora"](ora, list(layers), list(layers.values()), full)
    cut = full.crop(full.getbbox())
    matte = Image.new("RGB", cut.size, WELL)
    matte.paste(cut, mask=cut)
    preview = zoom(ImageOps.expand(matte, border=4, fill=WELL), 10)
    preview_path = OUT / f"{NAME}_10倍预览.png"
    preview.save(preview_path)
    size_comparison(stand_image, full, length).save(OUT / f"{NAME}_站姿同倍率.png")
    review_sheet(layers, full, stand_image)

    saved = io["read_ora"](ora, folder, flat)
    assert list(saved) == list(layers) and len(layers) == 16
    for name, layer in saved.items():
        assert layer.size == SIZE and layer.tobytes() == layers[name].tobytes(), name
        assert {value for _, value in layer.getchannel("A").getcolors()} == {0, 255}, name
    assert art["native"](preview_path).tobytes() == preview.convert("RGBA").tobytes()
    frame = art["native"](frame_path)
    assert frame.size == FRAME_SIZE and frame.transpose(Image.Transpose.ROTATE_90).tobytes() == full.tobytes()
    print(f"站姿身高、侧躺全长均为 {length} px。{len(saved)} 层、横向图、40 × 56 原帧和 ORA 回读一致。")


if __name__ == "__main__":
    main()
