"""从普通站姿第 00 帧的骨架和逐像素画稿导出芙丽莲的常服立绘。"""

from io import BytesIO
from pathlib import Path
from runpy import run_path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo


HERE = Path(__file__).resolve().parent
POSE = HERE.parents[2]
OUT = HERE.parent / '立绘'
ARMOR = POSE.parents[1] / 'Items/Armors/新版身体'
REFERENCE = HERE / '动画官方常服设定.png'
SOURCE = 'https://frieren-anime.jp/character/chara_group1/1-1/'
SOURCE_IMAGE = 'https://frieren-anime.jp/wp-content/uploads/2023/08/chara1_full2.png'
SIZE = (40, 56)
NN = Image.Resampling.NEAREST

# 同一只马尾里让色块顺着弧线相接。发色偏紫灰，披肩的白面则带暖色。
COLORS = {
    'h': '868297', 'v': 'a29db3', 'm': 'c1bcd1', 'a': 'd8d4e3',
    'H': 'edeaf3',
    's': 'ffede1', 'q': 'f3d1bf', 'u': 'edc7b1', 'n': 'd39e89', 't': 'b4776e',
    'e': '3c3945', 'i': '336c65', 'j': '619b8b', 'w': 'fffaf1',
    'K': '353441', 'k': '4e4f60',
    'c': 'aaa9b8', 'B': 'c5c6d0', 'A': 'e3e3e8',
    'W': 'f8f7f4',
    'b': '8d7351', 'g': 'c5a468', 'G': 'e4c681', 'L': 'f4dda0',
    'E': '514450', 'D': '655448', 'l': '866d59', 'p': 'ac8b6d',
    'R': '9b3c48', 'r': 'd35f60',
}
INK = {key: (*bytes.fromhex(value), 255) for key, value in COLORS.items()}


def native(path):
    with Image.open(path) as im:
        return im.convert('RGBA')


def blank():
    return Image.new('RGBA', SIZE)


def paint(image, x, y, text):
    for dy, row in enumerate(text.strip('\n').splitlines()):
        for dx, key in enumerate(row.strip()):
            if key != '.':
                image.putpixel((x + dx, y + dy), INK[key])
    return image


def piece(x, y, text):
    return paint(blank(), x, y, text)


def frame(file, column=0):
    return native(ARMOR / file).crop((40 * column, 0, 40 * column + 40, 56))


def select(frame_image, replacements):
    image = blank()
    for y in range(56):
        for x in range(40):
            color = frame_image.getpixel((x, y))
            if color[3] and (key := replacements.get(bytes(color[:3]).hex())):
                image.putpixel((x, y), INK[key])
    return image


def composite(images):
    result = blank()
    for image in images:
        result.alpha_composite(image)
    return result


def hair():
    # 远束从冠后扎起，贴近远肩。近束本体经过披肩前，根部藏在头发与耳朵下。
    far_tail = piece(24, 9, """
      .vm
      .mam
      .mHam
      .maHm
      ..maam
      ..maam
      ..vaam
      ..vmam
      ...mam
      ...mam
      ...mam
      ...mam
      ...maa
      ...maam
      ...maam
      ...maam
      ...maam
      ...maam
      ...maam
      ..vmaam
      ..vmaam
      ..vmam
      ..vma
      ..vm
      ..m
    """)
    nape = piece(12, 12, '''
      ....mmaaaam
      ..vmaaaaaaam
      .vmaaaaaaaaam
      .vmaaaaaaaaam
      vmmmaaaaaaaam
      vmmmaaaaaaaam
      vmmmaaaaaaaam
      vmmmmaaaaaaam
      vmmmmaaaaaaam
      vmmmvmmmmmmvmmm
      .vmmvmmmmmmvmmm
      .vvmmmvvvvvhhmm
      ..vmmvv...vvvhm
      .............vm
    ''')
    near_tail = piece(8, 8, """
      .....ma
      ....aHHm
      ....aHHam
      ...maHamm
      ...maHam
      ...mHHam
      ...mHHam
      ...mHHam
      ..mHHHam
      ..mHHHam
      ..mHHam
      ..mHHam
      ..mHHam
      ..mHHam
      ..aHHam
      ..maHam
      ..maHHam
      ...aHHam
      ...maHam
      ...maHHam
      ....maHHam
      ....maHHam
      .....maHam
      .....maHam
      ......maHam
      .......maa
      ........ma
      .........m
    """)
    # 两束鬓发叠在中分刘海前。贴着鬓发在下层银发落影，近侧稍长。
    fringe = piece(12, 9, """
      ......aHHHH
      ....aHHHHHHHm
      ...aHHHHHHHHHam
      ..aHHHaHHHaHaHam
      .maHHaHHHmHaHaHam
      .maHHmHHam..HmHHm
      .maHmHHam....amHm
      .maHmHam.....mvHm
      .maHvam.......mHam
      .maHmm.........Ham
      .maHa.........maHm
      ..mHa.........maHm
      ..mHa.........maHm
      ...mHa.........am
      ...mHa........am
      ....ma........m
    """)
    return composite([far_tail, nape]), near_tail, fringe


def head(near_tail, fringe):
    source = frame('Elaina2head.png')
    # 亮肤色从额部贯通到下巴。q 只沿中分发际和两侧脸缘，眼位取自第 00 帧。
    face = piece(15, 12, """
      .....sssss
      ....sssssss
      ...ssssqssss
      ..ssssqsssss
      ..sssqssssss
      .sssqsssssss
      .ssqsssssssqs
      .sqssssssssq
      .sqssssssssq
      .sqssssssssq
      ..ssssssssq
      ...qsssssq
    """)
    eye_ink = {'2d2934':'e', '9296fd':'j', '575aad':'i', 'f7f7f2':'w'}
    face.alpha_composite(select(source, eye_ink))
    face.putpixel((18, 19), INK['e'])
    face.putpixel((18, 20), INK['s'])
    # 远耳被远侧发束掩住根，只在头后露出短尖。近耳向外挑，耳窝集中在根部。
    far_ear = piece(26, 16, """
      ......us
      ...uusn
      .unuss
      .untn
      .nn
    """)
    near_ear = piece(5, 16, '''
      ns
      .nusu
      ..tusssuuu
      ....tnnnuus
      ......ntnus
      ........nuu
    ''')
    earring = piece(13, 21, '''
      G
      b
      R
      r
      R
    ''')
    neck = piece(19, 22, '''
      .unn
      .unn
      .ttn
      .nnu
      .nus
    ''')
    collar = piece(18, 24, '''
      .b..kbg
      .gkkkGL
      .gGGLGg
    ''')
    return composite([far_ear, neck, collar, near_tail, face, near_ear, fringe, earring])


def arms():
    near = piece(11, 25, '''
      ....cAW
      ...BAWW
      ...BAWW
      ...BAWW
      ...BAWW
      ..cBAWW
      ..BAWW
      ..BAWW
      ..BAWW
      .gGAWW
      .BgGG
      bgAWG
      bgGGL
    ''')
    far = piece(23, 25, '''
      .cA
      cBAA
      cBAA
      cBAA
      .cBA
      .cBA
      .cBAA
      .cBAA
      ..cBA
      ..cBAA
      ..cBAA
      ...gGA
      ...BAgG
      ...bgGL
    ''')
    for arm, col in [(near, 2), (far, 8)]:
        arm.alpha_composite(select(frame('Elaina2body.png', col), {'fee9dd':'s', 'd8a08b':'n'}))
    return far, near


def legs():
    tights = frame('Elaina2legs.png')
    near = piece(16, 35, '''
      ..Kkk
      ..Kkk
      ..Kkk
      .Kkkk
      .Kkk
      .Kkk
    ''')
    far = piece(21, 35, '''
      Kkk
      Kkk
      Kkkk
      .Kkk
      .Kkk
      .Kkk
    ''')
    # 把原帧露在裙下的大腿与小腿染成裤袜，保留内收和错开的膝踝。
    for leg, box in [(near, (0, 41, 21, 49)), (far, (21, 41, 40, 49))]:
        cut = select(tights, {'fee9dd':'k', 'd8a08b':'K', 'a16687':'K'}).crop(box)
        leg.alpha_composite(cut, box[:2])
    # 常服裙边低于模板短裙。沿新的裙边给两腿相同的两行投影。
    paint(near, 14, 44, """
      ..KKK
      ..KKK
      .K
      .K
      K
    """)
    paint(far, 23, 44, """
      KKK
      KKK
      K
      .K
      .K
    """)
    paint(near, 13, 49, """
      ..Dllp
      .Dlppl
      .Dllll
      .Dlll
      .Dplp
      .Dllpp
      .EDDlp
    """)
    paint(far, 23, 49, """
      Dllp
      Dlppp
      .Dlll
      .Dlll
      .Dllp
      .Dllpp
      .E.Dlll
    """)
    return far, near


def clothes():
    dress = piece(12, 25, """
      .....cAAWWWWB
      ....cAAWWWWWWB
      ....cAAWWWWWWB
      ....cAAWWWWWWB
      ....cAAWWWWWWB
      .....BAAWWWWWc
      .....BAAWWWWWc
      .....cAAWWWWWc
      .....cAAWWWWWc
      ....cBAAWWWWWA
      ....BBAAWWWWWAB
      ...cBBAAWWWWWAB
      ...cBBAAWWWWWAB
      ..cBBAAWWWWWWAAB
      ..cBBAAWWWWWWAAB
      .cBBAAAWWWWWWAAB
      .BBAAAAWWWWWWAAAg
      bgAAAAWWWWWWWAGGg
      ..gGGGGGGGGGGGg
    """)
    # 开口内露出胸前横纹。关闭披肩时，从领下到腰侧的条纹仍是一整件。
    bib = piece(16, 26, '''
      .cAAAAAAAc
      .kkKKkkkkk
      .BBAAAAWWA
      .kkkKKkkkk
      ..BAAAAWWA
      ..KkkKKkkk
      ..BAAAWWA
    ''')
    mantle = piece(11, 25, """
      ......cAWWGbGgG
      ....cBAWWWG..gWB
      ...cBAWWWWG..gWWB
      ...BAAWWWWG..gWAB
      ..cBAAWWWWG..gWABc
      ..BAAAWWWWG..gWWAB
      .cBAAAWWWG...gWWABc
      gBAAAAWWWG...gWWWAB
      .gGGAAAWWG...gWWWGg
      ....bgGGGg...gGGg
    """)
    shoulder = piece(14, 25, """
      ...bg
      ..gG
      ..gG
      .bgG
      .bgG
      .bRG
      .bg
    """)
    return composite([dress, bib]), composite([mantle, shoulder])


def plates():
    rear_hair, near_tail, fringe = hair()
    far_arm, near_arm = arms()
    far_leg, near_leg = legs()
    tunic, cape = clothes()
    order = [
        ('后发 · 远侧马尾', rear_hair), ('远臂 · 宽袖与手', far_arm),
        ('远腿 · 裤袜与皮靴', far_leg), ('近腿 · 裤袜与皮靴', near_leg),
        ('连衣裙 · 胸襟与裙摆', tunic), ('近臂 · 宽袖与手', near_arm),
        ('披肩 · 金边与肩饰', cape), ('头部 · 前发、脸、耳与颈', head(near_tail, fringe)),
    ]
    return {f'{i:02} {name}': im for i, (name, im) in enumerate(order, 1)}


def put(canvas, image, center, top, scale=1):
    magnified = image.resize((image.width * scale, image.height * scale), NN)
    canvas.paste(magnified, (center - magnified.width // 2, top), magnified)


def layer_sheet(layers, full):
    board = Image.new('RGB', (1440, 1155), '#f6f3ed')
    draw = ImageDraw.Draw(board)
    dark, soft, line = '#353b39', '#52615b', '#c9cec3'
    well, rule, charcoal = '#c4c9c6', '#8c957e', '#616b6b'
    chinese = 'msyh.ttc'

    def text(x, y, string, size, color=dark, font=chinese, anchor='lt'):
        draw.text((x, y), string, font=ImageFont.truetype(font, size),
                  fill=color, anchor=anchor)

    text(36, 23, '芙丽莲', 44, font='msyhbd.ttc')
    text(198, 42, 'Frieren', 34, soft, 'georgia.ttf')
    text(36, 88, '旅行常服　·　向右空手站姿', 19, soft)
    text(1404, 52, '40 × 56 px', 21, soft, 'georgia.ttf', 'rt')
    draw.line((36, 123, 1404, 123), fill=line, width=2)

    text(36, 142, '动画官方常服设定', 22, font='msyhbd.ttc')
    text(354, 142, '像素立绘', 22, font='msyhbd.ttc')
    text(668, 142, '站姿与面部对照', 22, font='msyhbd.ttc')
    draw.rounded_rectangle((36, 184, 330, 541), 8, fill='#e6e5de')
    original = native(REFERENCE)
    ref = original.crop(original.getchannel('A').getbbox())
    ref.thumbnail((272, 336), Image.Resampling.LANCZOS)
    board.paste(ref, (183 - ref.width // 2, 363 - ref.height // 2), ref)
    text(36, 551, '《葬送のフリーレン》动画官网', 16, soft)

    draw.rounded_rectangle((354, 184, 644, 541), 8, fill=well)
    put(board, full, 491, 180, 6)
    put(board, full, 611, 460)
    text(354, 551, '6× 合成　／　右下为 1× 原尺寸', 16, soft)

    root = POSE / '最终成品'
    models = [
        ('伊蕾娜', native(POSE / '图解/伊蕾娜无帽站姿.png')),
        ('Saber', native(POSE / '图解/画师侧面鞋/画师空手站姿.png')),
        ('天童爱丽丝', native(root / '天童爱丽丝/立绘/天童爱丽丝.png')),
        ('桐间纱路', native(root / '桐间纱路/立绘/桐间纱路.png')),
        ('芙丽莲', full),
    ]
    draw.rounded_rectangle((668, 184, 1404, 364), 8, fill=well)
    draw.line((677, 358, 1396, 358), fill=rule)
    draw.rounded_rectangle((668, 406, 1404, 535), 8, fill=well)
    for position, (name, sprite) in enumerate(models):
        center = 740 + 147 * position
        put(board, sprite, center - 15, 190, 3)
        put(board, sprite, center + 39, 302)
        text(center, 376, name, 16, soft, anchor='mt')
        head_crop = sprite.crop((4, 3, 34, 28))
        put(board, head_crop, center - 9, 420, 4)
        put(board, head_crop, center + 52, 490)
    text(668, 551, '同脚底线 3× 与 1×　／　同原点头顶至领口 4× 与 1×', 16, soft)

    draw.line((36, 591, 1404, 591), fill=line, width=2)
    text(36, 611, '独立图层', 22, font='msyhbd.ttc')
    text(154, 618, '按编号从后向前叠合', 16, soft)
    for index, (name, plate) in enumerate(layers.items()):
        x = 36 + index % 4 * 346
        y = 657 + index // 4 * 238
        draw.rounded_rectangle((x, y, x + 327, y + 222), 7, fill='#eeede7')
        draw.rounded_rectangle((x + 1, y + 1, x + 326, y + 182), 7, fill=well)
        put(board, plate, x + 164, y + 7, 3)
        text(x + 164, y + 193, name, 17, charcoal, anchor='mt')
    metadata = PngInfo()
    metadata.add_itxt('Reference', SOURCE)
    metadata.add_itxt('Reference image', SOURCE_IMAGE)
    metadata.add_itxt('Reference credit', 'TVアニメ「葬送のフリーレン」公式サイト　キャラクター設定')
    board.save(OUT / '芙丽莲分层图.png', pnginfo=metadata)


def verify(layers, full):
    zeros = (0, 0, 0, 0)
    paths = sorted((OUT / '图层').glob('*.png'))
    assert [p.stem for p in paths] == list(layers)
    loose = {p.stem: native(p) for p in paths}
    sprite = native(OUT / '芙丽莲.png')
    assert full.size == sprite.size == SIZE
    assert full.tobytes() == sprite.tobytes() == composite(loose.values()).tobytes()
    assert full.resize((400, 560), NN).tobytes() == native(OUT / '芙丽莲_10倍预览.png').tobytes()

    with ZipFile(OUT / '芙丽莲.ora') as archive:
        assert archive.read('mimetype') == b'image/openraster'
        tree = ET.fromstring(archive.read('stack.xml'))
        assert (int(tree.get('w')), int(tree.get('h'))) == SIZE
        nodes = list(reversed(tree.findall('stack/layer')))
        assert [node.get('name') for node in nodes] == list(layers)
        recovered = []
        for node in nodes:
            name = node.attrib['name']
            assert (node.get('x'), node.get('y'), node.get('visibility')) == ('0', '0', 'visible')
            assert float(node.get('opacity')) == 1.0 and node.get('composite-op') == 'svg:src-over'
            inside = native(BytesIO(archive.read(node.attrib['src'])))
            assert inside.size == loose[name].size == SIZE and inside.getbbox(), name
            assert set(inside.getchannel('A').get_flattened_data()) <= {0, 255}, name
            assert inside.tobytes() == loose[name].tobytes() == layers[name].tobytes(), name
            recovered.append(inside)
        assert native(BytesIO(archive.read('mergedimage.png'))).tobytes() == full.tobytes()
        assert composite(recovered).tobytes() == full.tobytes()

    parts = {name.partition(' · ')[0].split(' ', 1)[1]: image for name, image in loose.items()}
    for slot, part in [(8, '远臂'), (2, '近臂')]:
        palm = select(frame('Elaina2body.png', slot), {'fee9dd':'s', 'd8a08b':'n'})
        pixels = [(x, y) for y in range(56) for x in range(40) if palm.getpixel((x, y))[3]]
        assert len(pixels) == 5
        assert all(parts[part].getpixel(pos) == palm.getpixel(pos) for pos in pixels)
    far_leg, near_leg = parts['远腿'], parts['近腿']
    assert far_leg.getbbox()[3] == near_leg.getbbox()[3] == 56
    assert all(sprite.getpixel((x, 55)) == zeros for x in range(19, 24))
    assert far_leg.getpixel((25, 55)) == zeros and far_leg.getpixel((29, 55))[3] == 255
    for y in (44, 45):
        for leg in [far_leg, near_leg]:
            row = {leg.getpixel((x, y)) for x in range(40)}
            assert row == {INK['K'], zeros}
    for (x, y), key in {
        (18,19):'e', (19,19):'e', (20,19):'e', (19,21):'w', (20,21):'j',
        (21,23):'s', (20,24):'t', (21,24):'t',
        (21,21):'s', (22,20):'s', (18,20):'s',
        (22,14):'q', (23,14):'s', (21,15):'q', (20,16):'q', (19,17):'q',
        (24,18):'s', (25,22):'q',
        (15,17):'H', (16,17):'v', (26,16):'v', (27,16):'H',
        (13,21):'G', (13,23):'R', (13,24):'r', (13,25):'R',
        (22,27):'k', (22,28):'A', (22,29):'k',
    }.items():
        assert sprite.getpixel((x, y)) == INK[key], (x, y)
    # 芙丽莲右眼的三行从外眼缘到鬓发，依次为眼睛、一格肤色、银发。
    for y, eye_tone in enumerate(('e', 'i', 'j'), start=19):
        row = [sprite.getpixel((x, y)) for x in (24, 25, 26)]
        assert row == [INK[eye_tone], INK['s'], INK['m']], (y, row)
    # 领口到金边的连衣裙为完整实心布面。披肩内的横纹保留到两侧衣片下。
    dress = parts['连衣裙']
    for y in range(25, 44):
        xs = [x for x in range(40) if dress.getpixel((x, y))[3]]
        assert xs == list(range(xs[0], xs[-1] + 1))
    assert all(dress.getpixel((x, 29)) in {INK['k'], INK['K']} for x in range(17, 26))
    assembled_head = parts['头部']
    for pos in [(5, 16), (33, 16), (13, 24), (19, 21), (20, 24), (20, 26), (17, 35)]:
        assert assembled_head.getpixel(pos)[3] and assembled_head.getpixel(pos) == sprite.getpixel(pos), pos
    with Image.open(OUT / '芙丽莲分层图.png') as sheet:
        assert sheet.info['Reference image'] == SOURCE_IMAGE


def main():
    layers = plates()
    folder = OUT / '图层'
    folder.mkdir(parents=True, exist_ok=True)
    for name, plate in layers.items():
        plate.save(folder / (name + '.png'))
    full = composite(layers.values())
    full.save(OUT / '芙丽莲.png')
    full.resize((400, 560), NN).save(OUT / '芙丽莲_10倍预览.png')
    writer = run_path(str(POSE / '跑步研究/爱丽丝五帧审稿/build.py'))['ora']
    writer(OUT / '芙丽莲.ora', list(layers), list(layers.values()), full)
    layer_sheet(layers, full)
    verify(layers, full)
    print(f'芙丽莲 {full.size[0]} × {full.size[1]}；{len(layers)} 层、透明稿、ORA 内嵌合成与 10× 预览全部匹配。')


if __name__ == '__main__':
    main()
