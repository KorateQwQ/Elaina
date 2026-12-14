"""从同级 KL、Homura 的原图烘焙碎片轮廓。运行 python bake-flakes.py（Pillow、NumPy）。"""

import base64
from io import BytesIO
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageOps


HERE = Path(__file__).resolve().parent
MODS = HERE.parents[2]
KL = MODS / 'KL/Dusts/Stone'
HOMURA = MODS / 'Homura/Projectiles/反舰导弹/石块'
TILE, COLUMNS = 96, 4


def grid(path, nx, ny):
    alpha = Image.open(path).convert('RGBA').getchannel('A')
    xs = [round(i * alpha.width / nx) for i in range(nx + 1)]
    ys = [round(i * alpha.height / ny) for i in range(ny + 1)]
    return [alpha.crop((xs[x], ys[y], xs[x + 1], ys[y + 1])) for y in range(ny) for x in range(nx)]


def pieces():
    yield from grid(KL / 'sto_0674.png', 4, 2)
    yield from grid(HOMURA / '石块.png', 2, 2)
    yield from grid(KL / 'IceStone.png', 2, 2)
    # 两个工程共用的散点图，取四块较完整的单片，避免整群一起转动。
    group = Image.open(KL / '石块群.png').getchannel('A')
    for box in [(148, 186, 183, 240), (188, 33, 209, 64), (116, 112, 139, 140), (220, 180, 244, 198)]:
        yield group.crop(box)
    small = grid(KL / 'IceStone3.png', 3, 3)
    for index in (0, 2, 6, 7):
        yield small[index]


def distance(mask):
    # 分两轴取到最近像素的欧氏距离；只需要最终像素中心的值。
    coords = np.arange(TILE * 2, dtype=np.float32)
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


def main():
    atlas = Image.new('L', (COLUMNS * TILE, 6 * TILE))
    masks = list(pieces())
    assert len(masks) == 24
    for i, mask in enumerate(masks):
        atlas.paste(bake(mask), (i % COLUMNS * TILE, i // COLUMNS * TILE))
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
    print(f'{len(masks)} 种轮廓，图集 {atlas.size}，内嵌 PNG {stream.tell()} 字节')


if __name__ == '__main__':
    main()
