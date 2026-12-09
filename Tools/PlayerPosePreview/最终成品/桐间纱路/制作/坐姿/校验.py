"""只读回验：同原点图层、ORA 的顺序与内容、角色独立图、整数倍预览。"""
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile
from xml.etree.ElementTree import fromstring
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[1] / '坐姿'
NAME = '桐间纱路坐姿'
SIZE = (40, 56)


def rgba(file):
    with Image.open(file) as src:
        return src.convert('RGBA')


def same(a, b, msg):
    assert a.size == b.size and a.tobytes() == b.tobytes(), msg


layers = sorted((OUT / '图层').glob('*.png'))
assert [p.stem[:2] for p in layers] == [f'{i:02}' for i in range(1, 20)], '19 个图层编号不完整'
full, solo = (Image.new('RGBA', SIZE) for _ in range(2))
with ZipFile(OUT / f'{NAME}.ora') as ora:
    assert ora.testzip() is None and ora.infolist()[0].filename == 'mimetype'
    assert ora.infolist()[0].compress_type == ZIP_STORED and ora.read('mimetype') == b'image/openraster'
    root = fromstring(ora.read('stack.xml'))
    assert (root.get('w'), root.get('h')) == ('40', '56')
    groups = root.findall('stack/stack')
    assert [(g.get('name'), len(g)) for g in groups] == [('桐间纱路', 16), ('椅子', 3)]
    nodes = [layer for group in reversed(groups) for layer in reversed(list(group))]
    for i, (node, path) in enumerate(zip(nodes, layers, strict=True)):
        assert node.tag == 'layer' and node.get('name') == path.stem
        assert (node.get('x'), node.get('y')) == ('0', '0')
        plate = rgba(path)
        assert plate.size == SIZE and plate.getbbox() is not None, path.name
        assert {value for _, value in plate.getchannel('A').getcolors()} == {0, 255}, path.name
        same(plate, rgba(BytesIO(ora.read(node.attrib['src']))), path.name)
        full.alpha_composite(plate)
        if i >= 3:
            solo.alpha_composite(plate)
    same(full, rgba(BytesIO(ora.read('mergedimage.png'))), 'ORA 合成稿')
same(full, rgba(OUT / f'{NAME}.png'), '透明合成稿')
same(solo, rgba(OUT / f'{NAME}_无椅.png'), '独立人物图')
same(full.resize((400, 560), Image.Resampling.NEAREST), rgba(OUT / f'{NAME}_10倍预览.png'), '10× 最近邻预览')
print('通过：40×56，19 个同原点二值透明层；ORA 内嵌层和合成稿、无椅稿、10× 预览逐像素一致。')
