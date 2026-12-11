"""重建透明 PNG、OpenRaster 与含全身参考的分层图。"""

from io import BytesIO
from runpy import run_path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

from art import FRAME, HAIR, HERE, OFFSET, POSE, SIZE, SKIN, composite, plates


NAME = '蕾米埃尔'
OUT = HERE.parent / '立绘'
NN = Image.Resampling.NEAREST
REFERENCE = HERE / '白衣全身参考.webp'
DOSSIER = 'https://www.hoyolab.com/article/45530757'
GALLERY = 'https://www.zzzlore.com/agents/remielle/gallery'
ART_URL = 'https://www.zzzlore.com/assets/portraits/remielle.webp'


def rgba(source):
    with Image.open(source) as image:
        return image.convert('RGBA')


def zoom(image, scale):
    return image.resize((image.width * scale, image.height * scale), NN)


def put(canvas, image, center, top, scale=1):
    patch = zoom(image, scale)
    canvas.paste(patch, (center - patch.width // 2, top), patch)


def comparison(full):
    finished = POSE / '最终成品'
    return [
        ('伊蕾娜', rgba(POSE / '图解/伊蕾娜无帽站姿.png'), 0),
        ('Saber', rgba(POSE / '图解/画师侧面鞋/画师空手站姿.png'), 0),
        ('天童爱丽丝', rgba(finished / '天童爱丽丝/立绘/天童爱丽丝.png'), 0),
        ('桐间纱路', rgba(finished / '桐间纱路/立绘/桐间纱路.png'), 0),
        (NAME, full, OFFSET[0]),
    ]


def layer_sheet(layers, sprite):
    board = Image.new('RGB', (1504, 1104), '#f7f4f1')
    draw = ImageDraw.Draw(board)
    ink, muted, accent = '#363141', '#615967', '#94536f'
    rule, well, dark = '#d5cbd0', '#c4c0c9', '#35333f'
    regular, bold = 'msyh.ttc', 'msyhbd.ttc'

    def label(x, y, text, size, color=ink, font=regular, anchor='lt'):
        draw.text((x, y), text, font=ImageFont.truetype(font, size), fill=color, anchor=anchor)

    label(40, 24, NAME, 49, font=bold)
    label(263, 38, 'Remielle Dan', 36, accent, 'georgiai.ttf')
    label(40, 87, '《绝区零》　白衣造型 · 向右空手站姿', 19, muted)
    label(1464, 32, '80 × 56 px', 33, ink, 'georgia.ttf', 'rt')
    label(1464, 85, '人物基准 40 × 56 px', 18, muted, anchor='rt')
    draw.line((40, 122, 1464, 122), fill=rule, width=2)

    label(40, 144, '全身造型参考', 22, font=bold)
    label(484, 144, '像素立绘', 22, font=bold)
    label(1004, 147, '6×', 19, muted, 'georgia.ttf', 'rt')
    label(1024, 144, '同脚底线站姿', 22, font=bold)
    label(1464, 147, '1×', 19, muted, 'georgia.ttf', 'rt')
    draw.rounded_rectangle((40,181,464,528), radius=8, fill='#e4dfe1')
    draw.rounded_rectangle((484,181,1004,528), radius=8, fill=dark)
    draw.rounded_rectangle((1024,181,1464,296), radius=8, fill=well)
    original = rgba(REFERENCE)
    original.thumbnail((407, 300), Image.Resampling.LANCZOS)
    board.paste(original, (252 - original.width // 2, 351 - original.height // 2), original)
    draw.line((501, 513, 987, 513), fill='#575260')
    put(board, sprite, 744, 177, 6)
    label(40, 544, '游戏立绘 © HoYoverse · ZZZLore 图库收录', 16, muted)
    label(484, 544, '两侧各扩 20 px，脚底位于 y = 55', 16, muted)

    label(1024, 316, '发顶至领口', 22, font=bold)
    label(1464, 319, '3× / 1×', 19, muted, 'georgia.ttf', 'rt')
    draw.rounded_rectangle((1024,354,1464,528), radius=8, fill=well)
    draw.line((1033,252,1455,252), fill='#aaa4b0')
    for i, (name, image, dx) in enumerate(comparison(sprite)):
        center = 1069 + i * 87
        put(board, image, center, 196)
        label(center, 265, name, 15, ink, anchor='mt')
        head = image.crop((dx + 6, 4, dx + 34, 28))
        put(board, head, center, 369, 3)
        put(board, head, center, 449)
        label(center, 489, name, 15, ink, anchor='mt')

    draw.line((40,585,1464,585), fill=rule, width=2)
    label(40, 603, '独立图层', 24, font=bold)
    label(166, 612, '按编号由后向前叠合', 16, muted)
    label(1464, 612, '3×', 18, muted, 'georgia.ttf', 'rt')
    for i, (name, image) in enumerate(layers.items()):
        x = 40 + i % 5 * 288
        y = 645 + i // 5 * 216
        draw.rounded_rectangle((x, y, x + 272, y + 199), radius=7, fill='#e7e1e3')
        draw.rounded_rectangle((x, y, x + 272, y + 159), radius=7, fill=well)
        # 图层均保留站姿原点，脚底落在展示框中同一行。
        put(board, image, x + 136, y - 11, 3)
        index, caption = name.split(' ', 1)
        label(x + 11, y + 173, index, 18, accent, 'georgia.ttf')
        label(x + 40, y + 171, caption, 15)

    meta = PngInfo()
    meta.add_itxt('Reference', GALLERY)
    meta.add_itxt('Reference image', ART_URL)
    meta.add_itxt('Reference credit', '游戏立绘 © HoYoverse，ZZZLore 社区图鉴收录')
    meta.add_itxt('Agent record', DOSSIER)
    board.save(OUT / f'{NAME}分层图.png', pnginfo=meta)


def verify(layers, full):
    paths = sorted((OUT / '图层').glob('*.png'))
    assert [p.stem for p in paths] == list(layers), '独立 PNG 名称或顺序有误'
    saved = [rgba(p) for p in paths]
    merged = rgba(OUT / f'{NAME}.png')
    assert merged.size == SIZE and merged.tobytes() == full.tobytes()
    for path, plate, drawn in zip(paths, saved, layers.values(), strict=True):
        assert plate.size == SIZE and plate.getbbox(), path
        assert set(plate.getchannel('A').tobytes()) == {0, 255}, path
        assert plate.tobytes() == drawn.tobytes(), path
    assert composite(saved, SIZE).tobytes() == merged.tobytes()
    with ZipFile(OUT / f'{NAME}.ora') as archive:
        assert archive.read('mimetype') == b'image/openraster'
        root = ET.fromstring(archive.read('stack.xml'))
        assert (int(root.get('w')), int(root.get('h'))) == SIZE
        nodes = root.findall('stack/layer')[::-1]
        for node, path, plate in zip(nodes, paths, saved, strict=True):
            assert node.get('name') == path.stem and node.get('x') == node.get('y') == '0'
            stored = rgba(BytesIO(archive.read(node.attrib['src'])))
            assert stored.size == SIZE and stored.tobytes() == plate.tobytes(), path
        ora_full = rgba(BytesIO(archive.read('mergedimage.png')))
        assert ora_full.size == SIZE and ora_full.tobytes() == merged.tobytes()
    preview = rgba(OUT / f'{NAME}_10倍预览.png')
    enlarged = zoom(merged, 10)
    assert preview.size == enlarged.size and preview.tobytes() == enlarged.tobytes()
    with Image.open(OUT / f'{NAME}分层图.png') as sheet:
        assert sheet.info['Reference image'] == ART_URL

    # 同一模板坐标核对眼、下巴、完整双手及脚底。翼尖与画布边缘之间仍有留白。
    left, top, right, bottom = merged.getbbox()
    assert 0 < left < OFFSET[0] and right < SIZE[0] and right > OFFSET[0] + FRAME[0]
    assert top > 0 and bottom == FRAME[1]
    def pixel(image, x, y):
        return image.getpixel((x + OFFSET[0], y))
    for x, y, key in [(19,19,'e'),(20,19,'e'),(19,21,'w'),(20,21,'j'),
                      (21,22,'s'),(21,23,'s'),(20,24,'n'),(21,24,'n')]:
        assert pixel(merged, x, y) == SKIN[key], (x, y)
    for y, key in [(19,'e'),(20,'i'),(21,'p')]:
        assert pixel(merged, 24, y) == SKIN[key]
        assert any(pixel(merged, x, y) in HAIR.values() for x in (25,26)), y
    by_part = {name.split(' ',1)[1].split(' · ')[0]: layer for name, layer in zip(layers, saved, strict=True)}
    for x, y in [(12,37),(12,38),(13,38),(12,39),(13,39)]:
        assert pixel(by_part['近臂'], x, y) in (SKIN['t'],SKIN['s'])
    for x, y in [(28,38),(27,39),(28,39),(27,40),(28,40)]:
        assert pixel(by_part['远臂'], x, y) in (SKIN['t'],SKIN['s'])
    assert pixel(by_part['远腿'], 24, 55)[3] and not pixel(by_part['远腿'], 25, 55)[3]
    assert pixel(by_part['远腿'], 28, 55)[3] and pixel(by_part['近腿'], 16, 55)[3]


def main():
    layers = plates()
    folder = OUT / '图层'
    folder.mkdir(parents=True, exist_ok=True)
    for name, image in layers.items():
        image.save(folder / f'{name}.png')
    full = composite(layers.values(), SIZE)
    full.save(OUT / f'{NAME}.png')
    zoom(full, 10).save(OUT / f'{NAME}_10倍预览.png')
    write_ora = run_path(str(POSE / '跑步研究/爱丽丝五帧审稿/build.py'))['ora']
    write_ora(OUT / f'{NAME}.ora', list(layers), list(layers.values()), full)
    layer_sheet(layers, full)
    verify(layers, full)
    print(f'{NAME} {SIZE[0]} × {SIZE[1]}，{len(layers)} 层。独立图层、ORA、合成图及 10× 预览 RGBA 核对通过。')


if __name__ == '__main__':
    main()
