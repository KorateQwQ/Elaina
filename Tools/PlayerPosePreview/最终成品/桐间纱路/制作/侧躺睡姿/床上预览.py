"""用原版 Tiles_79.png 拼出普通木床，与已导出的纱路侧躺单帧做同倍率对照。"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parents[2] / "侧躺睡姿"
ATLAS = Path("D:/泰拉原版贴图与代码与其他工具/1.4贴图/Tile/Tiles_79.png")
NAME = "桐间纱路_原版木床"
TILE = 16
FRAME_STEP = 18
# 以木床左上角为原点，给 56 × 40 的横向人物画布定位。
POSE_POSITION = (-2, -15)


def wooden_bed(atlas):
    # 样式 0 的第二组为左枕。TileDrawing 对 79 号物块逐格绘制 16 × 18，
    # 世界格距仍为 16。上排末两行透明，下排的最后两行是床架底边。
    bed = Image.new("RGBA", (4 * TILE, TILE + FRAME_STEP))
    first_x = 4 * FRAME_STEP
    for row in range(2):
        for col in range(4):
            x, y = first_x + col * FRAME_STEP, row * FRAME_STEP
            tile = atlas.crop((x, y, x + TILE, y + FRAME_STEP))
            bed.alpha_composite(tile, (col * TILE, row * TILE))
    return bed


def on_bed(bed, pose):
    bounds = pose.getchannel("A").getbbox()
    actor = pose.crop(bounds)
    x = POSE_POSITION[0] + bounds[0]
    y = POSE_POSITION[1] + bounds[1]
    left, top = min(0, x), min(0, y)
    right, bottom = max(bed.width, x + actor.width), max(bed.height, y + actor.height)
    empty = Image.new("RGBA", (right - left, bottom - top))
    empty.alpha_composite(bed, (-left, -top))
    occupied = empty.copy()
    occupied.alpha_composite(actor, (x - left, y - top))
    return empty, occupied


def comparison(empty, occupied):
    scale, margin, gutter = 5, 20, 32
    width, height = empty.width * scale, empty.height * scale
    board = Image.new("RGB", (2 * margin + 2 * width + gutter, height + 70), "#b6c3c4")
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype("msyh.ttc", 16)
    for label, image, x in (("纱路侧躺", occupied, margin), ("空床", empty, margin + width + gutter)):
        enlarged = image.resize((width, height), Image.Resampling.NEAREST)
        board.paste(enlarged, (x, 19), enlarged)
        draw.text((x + width // 2, height + 33), label, fill="#344348", font=font, anchor="mt")
    return board


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("atlas", type=Path, default=ATLAS, nargs="?", help="原版床物块图集 Tiles_79.png")
    args = parser.parse_args()
    with Image.open(args.atlas) as source:
        bed = wooden_bed(source.convert("RGBA"))
    with Image.open(OUT / "桐间纱路_侧躺睡姿.png") as source:
        pose = source.convert("RGBA")
    empty, occupied = on_bed(bed, pose)
    occupied.save(OUT / f"{NAME}.png")
    comparison(empty, occupied).save(OUT / f"{NAME}_5倍对照.png")


if __name__ == "__main__":
    main()
