"""从纱路的内八坐姿制作侧躺睡姿单帧。"""
from pathlib import Path
from runpy import run_path

from PIL import Image
from PIL.PngImagePlugin import PngInfo


HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1]
SOURCE = CHARACTER / "坐姿动作/内八"
OUT = CHARACTER / "睡姿动作"
NAME = "桐间纱路_向右侧躺睡姿"
SIZE = (40, 56)
NN = Image.Resampling.NEAREST

portrait = run_path(str(CHARACTER / "制作/build.py"))
INK, native, composite = portrait["RGBA"], portrait["native"], portrait["composite"]
pose_tools = run_path(str(CHARACTER.parents[1] / "跑步研究/桐间纱路/run.py"))
write_ora, read_ora = pose_tools["write_ora"], pose_tools["read_ora"]


def sleeping_face(face):
    result = face.copy()
    eye_colors = {INK["e"], INK["v"], INK["z"], INK["r"]}
    for y in range(19, 22):
        for x in range(18, 26):
            if result.getpixel((x, y)) in eye_colors:
                result.putpixel((x, y), INK["p"])

    for x, y in ((18, 20), (19, 20), (20, 19), (23, 19), (24, 20), (25, 19)):
        result.putpixel((x, y), INK["e"])
    return result


def fit_group(source_layers, layer_ids, rotation, width, position):
    transpose = {
        "none": None,
        "counterclockwise": Image.Transpose.ROTATE_90,
        "clockwise": Image.Transpose.ROTATE_270,
    }[rotation]
    selected = []
    for name, image in source_layers.items():
        if int(name[:2]) not in layer_ids:
            continue
        if "面部" in name:
            image = sleeping_face(image)
        if transpose is not None:
            image = image.transpose(transpose)
        selected.append((name, image))

    transformed_size = (SIZE[1], SIZE[0]) if transpose is not None else SIZE
    merged = Image.new("RGBA", transformed_size)
    for _, image in selected:
        merged.alpha_composite(image)
    bounds = merged.getchannel("A").getbbox()
    left, top, right, bottom = bounds
    source_width, source_height = right - left, bottom - top
    target_height = round(source_height * width / source_width)

    result = {}
    for name, image in selected:
        cropped = image.crop(bounds)
        resized = cropped.resize((width, target_height), NN)
        canvas = Image.new("RGBA", SIZE)
        canvas.alpha_composite(resized, position)
        result[name] = canvas
    return result


def pose_layers(source_layers):
    groups = (
        ((1, 2, 13, 14, 15, 16), "none", 20, (0, 30)),
        ((3, 4), "counterclockwise", 15, (24, 26)),
        ((5, 6, 7), "counterclockwise", 12, (23, 29)),
        ((8,), "clockwise", 10, (10, 34)),
        ((9, 10, 11), "counterclockwise", 17, (12, 34)),
        ((12,), "clockwise", 12, (8, 36)),
    )
    transformed = {}
    for layer_ids, rotation, width, position in groups:
        transformed.update(fit_group(source_layers, layer_ids, rotation, width, position))
    return {name: transformed[name] for name in source_layers}


def verify(layers, full):
    assert full.size == SIZE
    assert all(image.size == SIZE for image in layers.values())
    assert full.getchannel("A").getbbox() is not None
    assert all(set(image.getchannel("A").get_flattened_data()) <= {0, 255} for image in layers.values())
    assert composite(layers.values()).tobytes() == full.tobytes()
    assert native(OUT / f"{NAME}.png").tobytes() == full.tobytes()
    assert native(OUT / f"{NAME}_10倍.png").tobytes() == full.resize((400, 560), NN).tobytes()
    reread = read_ora(OUT / f"{NAME}.ora", OUT / "图层", OUT / f"{NAME}.png")
    assert list(reread) == list(layers)
    assert composite(reread.values()).tobytes() == full.tobytes()


def main():
    source_layers = {
        path.stem: native(path)
        for path in sorted((SOURCE / "图层").glob("*.png"))
    }
    assert source_layers, f"找不到坐姿分层文件：{SOURCE / '图层'}"

    layers = pose_layers(source_layers)
    folder = OUT / "图层"
    folder.mkdir(parents=True, exist_ok=True)
    for name, image in layers.items():
        image.save(folder / f"{name}.png")

    full = composite(layers.values())
    metadata = PngInfo()
    metadata.add_text("Pose", "Side-lying sleep, head to the left")
    metadata.add_text("Source", "Kirima Sharo inward-knee seated pose")
    full.save(OUT / f"{NAME}.png", pnginfo=metadata)
    enlarged = full.resize((400, 560), NN)
    enlarged.save(OUT / f"{NAME}_10倍.png")
    display = Image.new("RGBA", enlarged.size, "#7d8588")
    display.alpha_composite(enlarged)
    display.convert("RGB").save(OUT / f"{NAME}_底色预览.png")
    write_ora(OUT / f"{NAME}.ora", list(layers), list(layers.values()), full)
    verify(layers, full)
    print(f"{full.width} × {full.height}，{len(layers)} 层 PNG、ORA 与合成图逐像素一致。")


if __name__ == "__main__":
    main()
