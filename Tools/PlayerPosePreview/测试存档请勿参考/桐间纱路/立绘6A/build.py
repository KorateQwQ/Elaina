"""按同一原点导出桐间纱路 00 站姿的 PNG、ORA 和审稿板。"""
import argparse
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from PIL import Image, ImageColor, ImageDraw, ImageFont
from pixels import LAYERS, PALETTE

DIR = Path(__file__).resolve().parent
POSE = DIR.parents[2]
NAME = '桐间纱路'
SIZE = (40, 56)


def pixel_layer(rows):
    image = Image.new('RGBA', SIZE)
    for row in rows.strip().splitlines():
        y, x0, marks = row.split()
        y, x0 = int(y), int(x0)
        assert 0 <= y < SIZE[1] and 0 <= x0 <= SIZE[0] - len(marks), row
        for x, mark in enumerate(marks, x0):
            if mark != '.':
                assert image.getpixel((x, y))[3] == 0, (x, y)
                image.putpixel((x, y), (*ImageColor.getrgb(PALETTE[mark]), 255))
    assert image.getbbox()
    return image


def png(image):
    stream = BytesIO()
    image.save(stream, 'PNG')
    return stream.getvalue()


def rgba(data):
    return Image.open(BytesIO(data)).convert('RGBA')


def same(a, b):
    assert a.mode == b.mode == 'RGBA' and a.size == b.size
    assert a.tobytes() == b.tobytes()


def write_ora(out, layers, merged):
    image = ET.Element('image', w='40', h='56', name=NAME, version='0.0.3')
    stack = ET.SubElement(image, 'stack')
    with ZipFile(out, 'w', compression=ZIP_DEFLATED) as archive:
        def write(member, data, compression=ZIP_DEFLATED):
            archive.writestr(ZipInfo(member), data, compress_type=compression)

        write('mimetype', 'image/openraster', ZIP_STORED)
        for index, (name, tile) in reversed(list(enumerate(layers, 1))):
            member = f'data/layer{index:02}.png'
            ET.SubElement(stack, 'layer', name=name, src=member, x='0', y='0',
                          visibility='visible', opacity='1.0', **{'composite-op': 'svg:src-over'})
            write(member, png(tile))
        write('stack.xml', ET.tostring(image, encoding='utf-8', xml_declaration=True))
        write('mergedimage.png', png(merged))
        write('Thumbnails/thumbnail.png', png(merged))


def verify(out, layers, merged):
    layer_dir = out / '图层'
    disk_names = sorted(p.stem for p in layer_dir.glob('*.png'))
    assert disk_names == [name for name, _ in layers]
    remerged = Image.new('RGBA', SIZE)
    for name in disk_names:
        part = rgba((layer_dir / f'{name}.png').read_bytes())
        assert part.size == SIZE and set(part.getchannel('A').tobytes()) <= {0, 255}, name
        remerged.alpha_composite(part)
    same(remerged, merged)
    same(rgba((out / f'{NAME}.png').read_bytes()), merged)
    with ZipFile(out / f'{NAME}.ora') as archive:
        assert archive.testzip() is None
        first = archive.infolist()[0]
        assert first.filename == 'mimetype' and first.compress_type == ZIP_STORED
        assert archive.read('mimetype') == b'image/openraster'
        same(rgba(archive.read('mergedimage.png')), merged)
        stack = ET.fromstring(archive.read('stack.xml')).find('stack')
        assert len(stack) == len(layers)
        ora_merged = Image.new('RGBA', SIZE)
        for node, name in zip(reversed(stack), disk_names, strict=True):
            assert node.get('name') == name and node.get('x') == node.get('y') == '0'
            assert node.get('visibility') == 'visible' and node.get('opacity') == '1.0'
            assert node.get('composite-op') == 'svg:src-over'
            part = rgba(archive.read(node.get('src')))
            same(part, rgba((layer_dir / f'{name}.png').read_bytes()))
            ora_merged.alpha_composite(part)
        same(ora_merged, merged)
    assert merged.getbbox()[-1] == 56
    # 保留原帧的眼位、眼白、下巴、手掌与裙下双腿；服饰另行设计。
    for x, y, key in [(19, 20, 'i'), (20, 20, 'j'), (24, 20, 'j'),
                      (19, 21, 'w'), (20, 24, 's'), (21, 24, 's'),
                      (15, 55, '1'), (26, 55, '1')]:
        assert merged.getpixel((x, y)) == (*ImageColor.getrgb(PALETTE[key]), 255), (x, y)
    face = reference_face()
    for y in range(18, 24):
        for x in range(40):
            if face.getpixel((x, y))[3]:
                assert face.getpixel((x, y)) == merged.getpixel((x, y)), ('face', x, y)
    parts = dict(layers)
    palms = [
        ('11 近臂 · 短袖与腕饰', {(12,37):'t',(12,38):'v',(13,38):'t',(12,39):'v',(13,39):'v'}),
        ('03 远臂 · 短袖与腕饰', {(28,38):'t',(27,39):'t',(28,39):'v',(27,40):'v',(28,40):'v'}),
    ]
    for name, points in palms:
        for point, key in points.items():
            assert parts[name].getpixel(point) == (*ImageColor.getrgb(PALETTE[key]),255), (name,point)
    original = Image.open(POSE.parents[1] / 'Items/Armors/新版身体/Elaina2legs.png').convert('RGBA')
    for y in range(41,48):
        expected = {x for x in range(40) if original.getpixel((x,y))[3]}
        actual = {x for x in range(40) if any(im.getpixel((x,y))[3] for _,im in layers[3:5])}
        assert expected == actual, ('leg silhouette',y)


def reference_face():
    source = Image.open(POSE.parents[1] / 'Items/Armors/新版身体/Elaina2head.png').convert('RGBA')
    face = Image.new('RGBA', SIZE)
    identity = {'2d2934','575aad','9296fd','b86969','d59e89','ecbca9','f7f7f2','fee9dd'}
    replacements = {'575aad': PALETTE['j'], '9296fd': PALETTE['i']}
    for y in range(18,24):
        for x in range(40):
            color = source.getpixel((x,y))
            hx = bytes(color[:3]).hex()
            if color[3] and hx in identity:
                face.putpixel((x,y), (*ImageColor.getrgb(replacements[hx]),255) if hx in replacements else color)
    return face


def build_board(out, layers, merged, reference, font_dir):
    paper = '#f4efe5'
    ink = '#2b3231'
    secondary = '#555f59'
    border = '#d8cebb'
    gold = '#8a6235'
    tile = '#e8e8de'
    board = Image.new('RGB', (1280, 1148), paper)
    d = ImageDraw.Draw(board)

    def text(x, y, value, size, color=ink, bold=False, anchor='lt'):
        face = ImageFont.truetype(str(font_dir / ('msyhbd.ttc' if bold else 'msyh.ttc')), size)
        d.text((x, y), value, font=face, fill=color, anchor=anchor)

    def surface(box, color=tile):
        d.rounded_rectangle(box, 10, fill=color, outline=border)

    def paste(im, x, y, size=None):
        if size is not None:
            im = im.resize(size, Image.Resampling.NEAREST)
        board.paste(im, (x, y), im.getchannel('A'))

    def stamp(index, x, y):
        d.rounded_rectangle((x, y, x + 34, y + 23), 5, fill='#e7dac4')
        text(x + 17, y + 5, index, 13, gold, True, 'mt')

    d.rectangle((0, 0, 1280, 6), fill='#bb8f51')
    text(36, 27, '桐间纱路', 44, bold=True)
    text(232, 49, 'SYARO  /  FLEUR DE LAPIN', 18, gold, True)
    text(1244, 51, '00  /  向右空手站姿  /  40 × 56 px', 18, secondary, anchor='rt')
    d.line((36, 101, 1244, 101), fill=border, width=2)

    text(36, 123, '01   造型参考', 22, bold=True)
    surface((36, 159, 260, 570), '#f1e7d6')
    ref = Image.open(reference).convert('RGBA')
    ref = ref.crop(ref.getbbox())
    ref.thumbnail((206, 369), Image.Resampling.LANCZOS)
    paste(ref, 148 - ref.width // 2, 364 - ref.height // 2)
    text(36, 590, '动画官网 · gochiusa.com', 15, secondary)

    text(280, 123, '02   像素合成', 22, bold=True)
    surface((280, 159, 636, 570), '#e0e4d9')
    d.line((305, 534, 611, 534), fill='#c6c8b8')
    paste(merged, 304, 198, (240, 336))
    paste(merged, 565, 478)
    text(585, 545, '1×', 14, secondary, anchor='mt')
    text(280, 590, '6× 最近邻  /  右下为 1× 原尺寸', 15, secondary)

    text(656, 123, '03   站姿与面部对照', 22, bold=True)
    surface((656, 159, 1244, 570))
    baseline = 394
    d.line((676, baseline, 1224, baseline), fill='#c6c4b5')
    examples = [
        ('伊蕾娜', POSE / '图解/伊蕾娜无帽站姿.png'),
        ('Saber', POSE / '图解/画师侧面鞋/画师空手站姿.png'),
        ('天童爱丽丝', POSE / '最终成品/天童爱丽丝/立绘/天童爱丽丝.png'),
        ('艾莉丝', POSE / '最终成品/艾莉丝（无斗篷）/立绘/艾莉丝.png'),
        (NAME, None),
    ]
    for column, (label, path) in enumerate(examples):
        x = 718 + 116 * column
        im = Image.open(path).convert('RGBA') if path else merged
        assert im.size == SIZE
        paste(im, x - 60, baseline - 168, (120, 168))
        text(x, 410, label, 15, gold if path is None else ink, path is None, 'mt')
        paste(im, x - 20, 436)
        face = im.crop((13, 16, 28, 29))
        d.rectangle((x - 46, 502, x + 45, 557), fill='#d7d8ca')
        paste(face, x - 30, 504, (60, 52))
    text(656, 590, '同脚底线 3×  /  1× 原尺寸  /  同原点面部 4×', 15, secondary)

    d.line((36, 628, 1244, 628), fill=border, width=2)
    text(36, 650, '04   独立图层', 22, bold=True)
    text(1244, 656, '按编号从后往前叠合  /  每张均为同原点 40 × 56 px', 16, secondary, anchor='rt')
    subtitles = ('短卷后发', '后置垂耳', '远臂与掌', '远腿与鞋', '近腿与鞋', '完整褶裙',
                 '立领衬衫', '完整围裙', '双排扣马甲', '黑缎领结', '近臂与掌', '面部与眼睛', '刘海与卷梢', '黑白发箍')
    for index, ((_, im), subtitle) in enumerate(zip(layers, subtitles, strict=True), 1):
        row, col = divmod(index - 1, 7)
        x, y = 36 + col * 174, 685 + row * 217
        surface((x, y, x + 164, y + 201))
        stamp(f'{index:02}', x + 10, y + 10)
        paste(im, x + 22, y + 8, (120, 168))
        text(x + 82, y + 177, subtitle, 15, anchor='mt')
    board.save(out / f'{NAME}分层图.png')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference', type=Path, default=DIR / '参考/桐间纱路_动画官网.png',
                   help='动画官网 syaro_body.png 的本地路径')
    p.add_argument('--out', type=Path, default=DIR)
    p.add_argument('--font-dir', type=Path, default=Path('C:/Windows/Fonts'))
    args = p.parse_args()
    assert args.reference.is_file(), args.reference
    out = args.out
    folder = out / '图层'
    folder.mkdir(parents=True, exist_ok=True)
    layers = [(name, pixel_layer(rows)) for name, rows in LAYERS]
    layers.insert(11, ('12 面部 · 原眼位与青碧瞳', reference_face()))
    merged = Image.new('RGBA', SIZE)
    for name, tile in layers:
        tile.save(folder / f'{name}.png')
        merged.alpha_composite(tile)
    merged.save(out / f'{NAME}.png')
    merged.resize((320, 448), Image.Resampling.NEAREST).save(out / f'{NAME}_8倍预览.png')
    write_ora(out / f'{NAME}.ora', layers, merged)
    verify(out, layers, merged)
    build_board(out, layers, merged, args.reference, args.font_dir)
    print(f'{len(layers)} layers + ORA + PNG match in RGBA; bbox={merged.getbbox()}; board exported')


if __name__ == '__main__':
    main()
