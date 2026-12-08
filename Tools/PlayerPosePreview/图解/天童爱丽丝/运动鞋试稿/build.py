"""在同一站姿上试画运动鞋，导出两张替换层、完整 PNG、ORA 和对照图。"""

from copy import copy
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parent
STAND = OUT.parent
NAME = "天童爱丽丝"
SIZE = (40, 56)
NN = Image.Resampling.NEAREST

# 深袜、浅鞋口、海军蓝鞋舌、灰鞋带、白包头和深灰胶底都沿用现有站姿的色票。
COLORS = {key: ImageColor.getcolor("#" + value, "RGBA") for key, value in {
    "s": "282b38", "n": "344763", "l": "808da0", "c": "a1aabc",
    "t": "c3cdd8", "w": "edf0f3", "d": "303340", "v": "494d5c",
}.items()}

# 第 51–55 行。右鞋的鞋舌向右下方倾斜，白包头外缘与胶底齐平。
SHOES = {
    "04 远腿 · 袜与运动鞋": (24, ["stw", "wnnl", "tclnw", "ctwww", "ddvvv"]),
    "05 近腿 · 袜与运动鞋": (13, ["stw", "wnnt", "tlnw", "twwwc", "ddvvv"]),
}


def rgba(path):
    with Image.open(path) as im:
        return im.convert("RGBA")


def merge(layers):
    full = Image.new("RGBA", SIZE)
    for layer in layers:
        full.alpha_composite(layer)
    return full


def shoe(leg, left, rows):
    revised = leg.copy()
    revised.paste((0, 0, 0, 0), (left, 51, left + 6, 56))
    for y, row in enumerate(rows, 51):
        for x, key in enumerate(row, left):
            revised.putpixel((x, y), COLORS[key])
    return revised


def png(im):
    output = BytesIO()
    im.save(output, format="PNG")
    return output.getvalue()


def export_ora(layers, full):
    with ZipFile(STAND / f"{NAME}.ora") as original:
        nodes = ET.fromstring(original.read("stack.xml")).findall("stack/layer")[::-1]
        assert [node.get("name") for node in nodes] == list(layers)
        replacements = {node.get("src"): png(layers[node.get("name")])
                        for node in nodes if node.get("name") in SHOES}
        replacements["mergedimage.png"] = replacements["Thumbnails/thumbnail.png"] = png(full)
        with ZipFile(OUT / f"{NAME}.ora", "w") as archive:
            for entry in original.infolist():
                data = replacements.get(entry.filename)
                archive.writestr(copy(entry), data if data is not None else original.read(entry))

    with ZipFile(OUT / f"{NAME}.ora") as archive:
        saved = [rgba(BytesIO(archive.read(node.get("src")))) for node in nodes]
        assert all(a.tobytes() == b.tobytes() for a, b in zip(saved, layers.values(), strict=True))
        assert merge(saved).tobytes() == full.tobytes() == rgba(BytesIO(archive.read("mergedimage.png"))).tobytes()


def compare(original, revised):
    board = Image.new("RGB", (720, 369), "#f3f0e8")
    draw = ImageDraw.Draw(board)
    title = ImageFont.truetype("msyhbd.ttc", 18)
    small = ImageFont.truetype("msyh.ttc", 14)
    centers = (120, 360, 600)
    for cx, label in zip(centers, ("爱丽丝 · 常服原设", "修改前", "运动鞋定稿"), strict=True):
        draw.text((cx, 12), label, font=title, anchor="mt", fill="#2c333a")
        draw.rounded_rectangle((cx - 110, 43, cx + 110, 331), 6, fill="#c6cecd")
        draw.line((cx - 94, 220, cx + 94, 220), fill="#aebbb9")

    def paste(im, cx, top):
        board.paste(im, (cx - im.width // 2, top), im)

    ref = rgba(STAND / f"{NAME}_常服原设立绘.webp")
    feet = ref.crop((377, 864, 565, 1035))
    ref.thumbnail((202, 169), Image.Resampling.LANCZOS)
    feet.thumbnail((186, 103), Image.Resampling.LANCZOS)
    paste(ref, centers[0], 47)
    paste(feet, centers[0], 224)
    for im, cx in zip((original, revised), centers[1:], strict=True):
        paste(im.resize((120, 168), NN), cx - 9, 48)
        paste(im, cx + 69, 160)
        paste(im.crop((10, 46, 32, 56)).resize((198, 90), NN), cx, 234)
    draw.text((360, 343), "两稿同脚底线　／　全身 3× 与原尺寸 1×　／　鞋面 9×",
              font=small, anchor="mt", fill="#485356")
    board.save(OUT / "运动鞋对照.png")


def main():
    layers = {p.stem: rgba(p) for p in sorted((STAND / "图层").glob("*.png"))}
    assert merge(layers.values()).tobytes() == rgba(STAND / f"{NAME}.png").tobytes()
    parts = OUT / "替换图层"
    parts.mkdir(exist_ok=True)
    for name, (left, rows) in SHOES.items():
        path = parts / f"{name}.png"
        shoe(layers[name], left, rows).save(path)
        layers[name] = rgba(path)
    full = merge(layers.values())
    full.save(OUT / f"{NAME}.png")
    export_ora(layers, full)
    compare(rgba(OUT / "修改前站姿.png"), full)


if __name__ == "__main__":
    main()
