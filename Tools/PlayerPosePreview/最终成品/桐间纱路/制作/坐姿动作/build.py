"""以纱路已定稿的向右站姿分层制作单帧空手坐姿。坐姿骨架由手绘行稿给出。"""
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1]
STAND = CHARACTER / '立绘'
RUN = CHARACTER / '跑步'
OUT = CHARACTER / '坐姿动作'
NAME = '桐间纱路_向右坐姿'
PREVIEW = CHARACTER.parents[1]
portrait = run_path(str(HERE.parent / 'build.py'))
SIZE, INK, native = portrait['SIZE'], portrait['RGBA'], portrait['native']
paint, composite = portrait['paint'], portrait['composite']
run_tools = run_path(str(PREVIEW / '跑步研究/桐间纱路/run.py'))
write_ora, read_ora = run_tools['write_ora'], run_tools['read_ora']
NN = Image.Resampling.NEAREST


def upper_part(image, stop):
    layer = Image.new('RGBA', SIZE)
    layer.paste(image.crop((0, 0, SIZE[0], stop)), (0, 0))
    return layer


def seated_legs():
    # 两个髋分居躯干两侧，大腿向画面右前方折。暗侧小腿比近腿靠右，脚尖略高。
    far = paint(35, [
        (21, 'sssuuu'), (21, 'ssuuupppp'), (21, 'ssuuuupppppn'),
        (22, 'sssssuuuppppon'), (24, 'sssssuuupown'), (28, 'ssuowon'),
        (30, 'nnoon'), (30, 'nnow'), (30, 'nnow'), (30, 'noow'),
        (30, 'now'), (30, 'now'), (30, 'qxq'), (30, 'qowx'),
        (30, 'qxoyyx'), (30, 'k.qxxq'),
    ])
    near = paint(36, [
        (17, 'sssss'), (17, 'sssuuupp'), (17, 'sssuuupppppu'),
        (18, 'ssssuuupppppu'), (20, 'ssssuuuppown'), (25, 'suupwwn'),
        (27, 'owwwn'), (27, 'owww'), (26, 'noww'), (26, 'owww'),
        (25, 'noww'), (25, 'oww'), (25, 'qxq'), (25, 'qow'),
        (25, 'qowx'), (25, 'qxyyyx'), (25, 'kkqqqx'),
    ])
    return far, near


def seated_skirts(original):
    # 腰口的两行直接来自立绘。身后的布落在座面，前片沿抬起的大腿摊开。
    petticoat = paint(34, [
        (16, 'mnooowwwwo'), (15, 'mnoooowwwwwwon'), (14, 'mnoooowwwwwwwwon'),
        (13, 'mnoooowwwwwwwwwwon'), (13, 'nooowwwwwwwwwwwwown'),
        (13, 'noowwnowwownwwwowwn'), (14, 'onowwonwoowwon'),
        (15, 'ooonooon'),
    ], upper_part(original[7], 34))
    skirt = paint(34, [
        (16, 'kqxxxyyxxq'), (15, 'kqxxxyyyxxxqk'),
        (14, 'kqxxxyyyyxxqxyyx'), (13, 'kqxxxyyyxxqxyyyyxq'),
        (13, 'qxyxyyyxxqxyyyxxxxq'), (13, 'qxyyyxxqxxxyxxqxxxq'),
        (14, 'qxxxxqk..qxx'), (17, 'qq'),
    ], upper_part(original[8], 34))
    apron = paint(34, [
        (14, 'no..nwoowwwon'), (13, 'non..nowffwwwown'),
        (13, 'mo...nwwfffwwwwwon'), (13, 'n...nwwffffwwwwowon'),
        (17, 'owwwfffwwwoowon'), (18, 'noowwwwoowo..o'),
        (19, 'on..ono'),
    ], upper_part(original[9], 34))
    return petticoat, skirt, apron


def seated_arms(original):
    # 泡袖的四行连同肩峰原样保留。远腕绕到膝上，由近手压住靠内的一格。
    far = paint(29, [
        (24, 'ssu'), (24, 'uup'), (25, 'sup'), (25, 'upp'),
        (26, 'up'), (26, 'upp'), (26, 'supo'), (27, 'unwx'),
        (27, 'kqxq'), (28, 'sup'), (28, 'sp'),
    ], upper_part(original[3], 29))
    near = paint(29, [
        (14, 'ssu'), (14, 'upp'), (14, 'upp'), (14, 'upp'),
        (14, 'suppp'), (15, 'supppp'), (16, 'suppppnow'),
        (18, 'supponxyq'), (21, 'unqxqpu'), (23, 'kqspp'),
    ], upper_part(original[12], 29))
    return far, near


def pose_layers(standing):
    original = {int(name[:2]): image for name, image in standing.items()}
    plates = dict(original)
    plates[4], plates[5] = seated_legs()
    plates[7], plates[8], plates[9] = seated_skirts(original)
    plates[3], plates[12] = seated_arms(original)
    # 远手落到围裙前面，远肩仍在衬衫与马甲后。其余层维持各自的前后关系。
    order = (1, 2, 4, 5, 7, 8, 9, 3, 6, 10, 11, 12, 13, 14, 15, 16)
    source_names = {int(name[:2]): name[3:] for name in standing}
    return {f'{i:02} {source_names[key]}': plates[key] for i, key in enumerate(order, 1)}


def export():
    standing = read_ora(STAND / '桐间纱路.ora', STAND / '图层', STAND / '桐间纱路.png')
    plates = pose_layers(standing)
    folder = OUT / '图层'
    folder.mkdir(parents=True, exist_ok=True)
    for name, plate in plates.items():
        plate.save(folder / (name + '.png'))
    full = composite(plates.values())
    metadata = PngInfo()
    metadata.add_text('Facing', 'right')
    metadata.add_text('SeatContact', '20,42 (edge coordinates from top left)')
    full.save(OUT / f'{NAME}.png', pnginfo=metadata)
    full.resize((400, 560), NN).save(OUT / f'{NAME}_10倍.png')
    write_ora(OUT / f'{NAME}.ora', list(plates), list(plates.values()), full)
    read_ora(OUT / f'{NAME}.ora', folder, OUT / f'{NAME}.png')
    return standing, plates, full


def check_pose(standing, seated, full):
    # 上半身叠合和各部件独立核对，肩袖或眼位被换成另一视角都会失败。
    def parts(layers):
        return {name.split(' ', 1)[1].split(' · ')[0]: plate for name, plate in layers.items()}

    base, current = parts(standing), parts(seated)
    assert base.keys() == current.keys()
    for part in ('远耳', '后发', '衬衫', '马甲', '领结', '面部', '前发', '发箍', '近耳'):
        assert base[part].tobytes() == current[part].tobytes(), part
    for part in ('近臂', '远臂'):
        assert base[part].crop((0, 0, 40, 29)).tobytes() == current[part].crop((0, 0, 40, 29)).tobytes(), part
    assert full.crop((0, 0, 40, 29)).tobytes() == composite(standing.values()).crop((0, 0, 40, 29)).tobytes()
    assert all(image.size == SIZE and image.getbbox() and set(image.getchannel('A').getextrema()) == {0, 255}
               and len(image.getchannel('A').getcolors()) == 2 for image in seated.values())
    assert all(full.getpixel((x, 41))[3] == 255 and full.getpixel((x, 42))[3] == 0 for x in range(16, 23))
    assert current['近腿'].getbbox()[3] == 53 and current['远腿'].getbbox()[3] == 51
    assert full.getpixel((27, 38)) == current['近臂'].getpixel((27, 38)) == INK['p']
    assert full.getpixel((28, 38)) == current['远臂'].getpixel((28, 38)) == INK['s']
    assert full.resize((400, 560), NN).tobytes() == native(OUT / f'{NAME}_10倍.png').tobytes()


def review(plates, full):
    """立绘、跑步 11 和坐姿共用画布原点。插画只参与审稿图排版。"""
    board = Image.new('RGB', (1060, 800), '#f5f2ec')
    draw = ImageDraw.Draw(board)
    ink, light, well = '#313743', '#58606a', '#c4c9cc'

    def text(x, y, words, size, bold=False, color=ink):
        font = ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc', size)
        draw.text((x, y), words, font=font, fill=color, anchor='lt')

    def stamp(image, x, y, scale):
        pic = image.resize((image.width * scale, image.height * scale), NN)
        board.paste(pic, (x, y), pic)

    text(28, 21, '桐间纱路　向右坐姿', 34, True)
    text(29, 70, '40 × 56 px　／　空手动作', 17, color=light)
    draw.line((28, 103, 1032, 103), fill='#c7beb0')
    ref = native(HERE.parent / '坐姿/参考_用户提供.png')
    ref = ref.crop(ref.getbbox())
    ref.thumbnail((164, 242), Image.Resampling.LANCZOS)
    draw.rectangle((28, 122, 219, 378), fill='#e7dfd2')
    board.paste(ref, (124 - ref.width // 2, 130 + (242 - ref.height) // 2), ref)
    text(35, 390, '用户提供的动作原图', 16)
    frames = (('站姿', native(STAND / '桐间纱路.png')), ('跑步 · 11', native(RUN / '逐帧/11.png')), ('坐姿', full))
    for j, (label, im) in enumerate(frames):
        x = 234 + 270 * j
        draw.rectangle((x, 122, x + 257, 378), fill=well)
        stamp(im, x + 16, 139, 4)
        stamp(im, x + 198, 307, 1)
        text(x + 5, 390, label, 16)
    draw.line((28, 432, 1032, 432), fill='#c7beb0')
    text(28, 450, '动作分层', 23, True)
    for i, (name, im) in enumerate(plates.items()):
        x, y = 28 + 126 * (i % 8), 498 + 142 * (i // 8)
        draw.rectangle((x, y, x + 117, y + 115), fill=well)
        stamp(im, x + 19, y + 2, 2)
        text(x + 2, y + 119, name.split(' · ')[0], 14)
    board.save(OUT / '站跑坐分层对照.png')


if __name__ == '__main__':
    standing_layers, sitting_layers, finished = export()
    check_pose(standing_layers, sitting_layers, finished)
    review(sitting_layers, finished)
    print('40 × 56 向右坐姿通过站姿对位与 ORA、独立 PNG 逐像素复核。')
