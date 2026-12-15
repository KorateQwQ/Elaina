"""从同级 KL、Homura 的原图烘焙碎片轮廓。运行 python bake-flakes.py（Pillow、NumPy）。"""

import base64
from io import BytesIO
from pathlib import Path
from random import Random
import re

import numpy as np
from PIL import Image, ImageOps


HERE = Path(__file__).resolve().parent
MODS = HERE.parents[2]
KL = MODS / 'KL/Dusts/Stone'
HOMURA = MODS / 'Homura/Projectiles/反舰导弹/石块'
TILE, COLUMNS = 96, 4
GROUP_TILE = 2 * TILE


def grid(path, nx, ny):
    alpha = Image.open(path).convert('RGBA').getchannel('A')
    xs = [round(i * alpha.width / nx) for i in range(nx + 1)]
    ys = [round(i * alpha.height / ny) for i in range(ny + 1)]
    return [alpha.crop((xs[x], ys[y], xs[x + 1], ys[y + 1])) for y in range(ny) for x in range(nx)]


def pieces():
    yield from grid(KL / 'sto_0674.png', 4, 2)
    yield from grid(HOMURA / '石块.png', 2, 2)
    yield from grid(KL / 'IceStone.png', 2, 2)
    # 取四块较完整的单片，单片和九片组共用这些轮廓。
    group = Image.open(KL / '石块群.png').getchannel('A')
    for box in [(148, 186, 183, 240), (188, 33, 209, 64), (116, 112, 139, 140), (220, 180, 244, 198)]:
        yield group.crop(box)
    small = grid(KL / 'IceStone3.png', 3, 3)
    for index in (0, 2, 6, 7):
        yield small[index]


def distance(mask):
    # 分两轴取到最近像素的欧氏距离；只需要最终像素中心的值。
    coords = np.arange(mask.shape[0], dtype=np.float32)
    square = (coords[:, None] - (coords[None, ::2] + .5)) ** 2
    field = np.where(mask, np.float32(0), np.float32(1e6))
    for _ in range(2):
        field = (field[:, :, None] + square).min(axis=1).T
    return np.sqrt(field)


def bake(alpha):
    box = alpha.point(lambda a: 255 if a >= 128 else 0).getbbox()
    if not box:
        raise ValueError('原图分帧为空')
    piece = alpha.crop(box)
    if piece.width > piece.height:
        piece = piece.transpose(Image.Transpose.ROTATE_90)
    # 运行时每片使用固定长宽比。将长边放在格子中间的 2/3，两端留给失焦采样。
    height = TILE * 4 // 3
    width = round(height * (piece.width / piece.height) ** .5)
    scaled = ImageOps.expand(piece, 1).resize((width + 2, height + 2), Image.Resampling.BICUBIC)
    cell = Image.new('L', (TILE * 2, TILE * 2))
    cell.paste(scaled, (TILE - scaled.width // 2, TILE - scaled.height // 2))
    inside = np.asarray(cell) >= 128
    signed = (distance(~inside) - distance(inside)) / (height / 2)
    return Image.fromarray(np.rint(np.clip(.5 + signed, 0, 1) * 255).astype('uint8'))


def bake_group(tiles, rng):
    # 每格一片，长短错开。留出采样边距，整组投影时不露出规则行列。
    side = GROUP_TILE // 3
    group = Image.new('L', (GROUP_TILE, GROUP_TILE))
    lengths = [21, 23, 25, 27, 29, 32, 36, 40, 46]
    rng.shuffle(lengths)
    for i, tile in enumerate(rng.sample(tiles, 9)):
        length = lengths[i] * 2
        width = round(length * rng.uniform(.32, .78))
        pad = TILE // 6
        piece = tile.crop((pad, pad, TILE - pad, TILE - pad)).resize((width, length), Image.Resampling.BICUBIC)
        piece = piece.rotate(rng.uniform(0, 360), Image.Resampling.BICUBIC, expand=True)
        piece = piece.crop(piece.point(lambda a: 255 if a >= 128 else 0).getbbox())
        cell = Image.new('L', (side * 2, side * 2))
        x = rng.randint(12, cell.width - piece.width - 12)
        y = rng.randint(12, cell.height - piece.height - 12)
        cell.paste(piece, (x, y))
        inside = np.asarray(cell) >= 128
        signed = (distance(~inside) - distance(inside)) / length
        if not (signed > 0).any() or max(signed[[0, -1], :].max(), signed[:, [0, -1]].max()) >= -.12:
            raise ValueError(f'九片组第 {i + 1} 格轮廓缺失或抗锯齿边距不足')
        field = Image.fromarray(np.rint(np.clip(.5 + signed, 0, 1) * 255).astype('uint8'))
        group.paste(field, (i % 3 * side, i // 3 * side))
    return group


def main():
    atlas = Image.new('L', (COLUMNS * TILE, 6 * TILE + 3 * GROUP_TILE))
    masks = list(pieces())
    assert len(masks) == 24
    tiles = [bake(mask) for mask in masks]
    for i, tile in enumerate(tiles):
        atlas.paste(tile, (i % COLUMNS * TILE, i // COLUMNS * TILE))
    rng = Random(36917)
    for i in range(6):
        atlas.paste(bake_group(tiles, rng), (i % 2 * GROUP_TILE, 6 * TILE + i // 2 * GROUP_TILE))
    stream = BytesIO()
    atlas.save(stream, format='PNG', optimize=True)
    payload = base64.b64encode(stream.getvalue()).decode('ascii')
    # 内嵌 PNG，保持 HTML 可直接双击，避免 file:// 下 WebGL 跨源纹理被拦截。
    page = HERE / 'index.html'
    source = page.read_bytes().decode('utf-8')
    output, changes = re.subn(r'(<img hidden id="flakeAtlas" alt="" src="data:image/png;base64,)[^"]*',
                              lambda match: match[1] + payload, source)
    if changes != 1:
        raise ValueError('预览页需要唯一的 flakeAtlas')
    if source != output:
        page.write_bytes(output.encode('utf-8'))
    print(f'{len(masks)} 种轮廓、6 组九片碎冰，图集 {atlas.size}，内嵌 PNG {stream.tell()} 字节')


if __name__ == '__main__':
    main()
