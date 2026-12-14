"""重新解码导出物，逐像素核对，不打开窗口。"""
from io import BytesIO
from pathlib import Path
from sys import argv
from xml.etree import ElementTree
from zipfile import ZipFile

from PIL import Image

root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[1]
name = '芙宁娜_双人侧身'
w, h, count, columns = 56, 56, 24, 6
sheet_size = w * columns, h * (count // columns)


def decode(path, size):
    with Image.open(path) as image:
        assert image.size == size and image.mode == 'RGBA', path
        data = image.tobytes()
    assert set(data[3::4]) <= {0, 255}
    assert all(data[p:p+4] == bytes(4) for p in range(0, len(data), 4) if not data[p+3])
    return data


def tile(sheet, index):
    row, column = divmod(index, columns)
    start = 4 * (row * h * sheet_size[0] + column * w)
    stride = 4 * sheet_size[0]
    return b''.join(sheet[p:p+4*w] for p in range(start, start+h*stride, stride))


sheet = decode(root / f'{name}_24帧.png', sheet_size)
frames = [tile(sheet, i) for i in range(count)]
assert len(set(frames)) == count
files = sorted((root / '逐帧').glob('*.png'))
assert len(files) == count
for i, path in enumerate(files):
    assert path.name == f'{i:02}.png' and decode(path, (w, h)) == frames[i], i

with ZipFile(root / f'{name}_24帧.ora') as ora:
    assert ora.testzip() is None and ora.namelist()[0] == 'mimetype'
    assert ora.getinfo('mimetype').compress_type == 0 and ora.read('mimetype') == b'image/openraster'
    assert decode(BytesIO(ora.read('mergedimage.png')), sheet_size) == sheet
    assert decode(BytesIO(ora.read('Thumbnails/thumbnail.png')), (w, h)) == frames[0]
    stack = ElementTree.fromstring(ora.read('stack.xml'))
    assert (int(stack.get('w')), int(stack.get('h'))) == sheet_size
    layers = stack.findall('stack/layer')[::-1]
    assert len(layers) == 21 and '飞溅' in layers[-1].get('name')
    merged = bytearray(len(sheet))
    for i, layer in enumerate(layers, 1):
        assert layer.get('src') == f'data/layer{i:02}.png' and layer.get('name').startswith(f'{i:02} ')
        assert layer.get('x') == layer.get('y') == '0' and layer.get('visibility') == 'visible'
        assert layer.get('composite-op') == 'svg:src-over' and float(layer.get('opacity')) == 1
        data = decode(BytesIO(ora.read(layer.get('src'))), sheet_size)
        if i == 21:
            # 关闭最上层只应去掉飞溅。前后留白段、主体原点和脚底不变。
            active = [f for f in range(count) if any(tile(data, f))]
            assert active == list(range(8, 16))
            assert all(tile(merged, f) != frames[f] for f in active)
        for p in range(0, len(data), 4):
            if data[p+3]:
                merged[p:p+4] = data[p:p+4]
    assert merged == sheet


def verify_zoom(data, frame):
    sky, floor = bytes.fromhex('2b3752ff'), bytes.fromhex('202b40ff')
    for y in range(h):
        row = bytearray()
        for x in range(w):
            p = 4 * (w*y + x)
            bg = floor if y == h-1 and 3 < x < 43 else sky
            row.extend((frame[p:p+4] if frame[p+3] else bg) * 10)
        start = y * len(row) * 10
        assert data[start:start + len(row)*10] == row*10, y


for suffix, scale in [('透明', 1), ('10倍预览', 10)]:
    with Image.open(root / f'{name}_{suffix}.gif') as gif:
        assert gif.size == (scale*w, scale*h) and gif.n_frames == count and gif.info['loop'] == 0
        for i, frame in enumerate(frames):
            gif.seek(i)
            assert gif.info['duration'] == 40 and gif.disposal_method == (2 if scale == 1 else 1)
            actual = gif.convert('RGBA').tobytes()
            if scale == 1:
                assert actual == frame, i
            else:
                verify_zoom(actual, frame)
print('回读通过，24 张 PNG、21 层 ORA、透明帧表与两份 GIF 的像素和时间均一致。')
