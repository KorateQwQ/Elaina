"""按《伊蕾娜_坠落2.png》手修稿重建分层。用 --from-layers 将独立图层导出为 ORA 和分层合成 PNG。"""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


CHARACTER = Path(__file__).resolve().parents[2]
POSE = CHARACTER.parents[1]
HEAD = POSE.parents[1] / 'Items/Armors/新版身体/Elaina2head.png'
OUT = CHARACTER / '坠落动作'
LAYERS = OUT / '图层'
NAME = '伊蕾娜_坠落'
SIZE = (56, 40)
ORA = run_path(str(POSE / '跑步研究/桐间纱路/run.py'))

# 取色自无帽常服。H 用于大片银发转面，p 用于膝盖到脚踝的过渡。
SWATCHES = {
    'W': 'edf0f3', 'H': 'dce2e8', 'h': 'c2c8cf', 'm': 'a1a9b2', 'n': '808b97',
    'P': 'fee9dd', 'p': 'f5d3c3', 's': 'ecbca9', 't': 'd8a08b', 'b': 'b86969',
    'K': '2d2934', 'D': '3e3847', 'V': '4e4659', 'F': '62586c',
    'l': '7c6c80', 'L': '978b9a', 'c': 'b0a5b3', 'C': 'c9c0cc',
    'I': 'f7f7f2', 'i': 'd0d0d0', 'j': 'b2b2b2', 'w': 'ffffff',
    'G': 'edc982', 'g': 'd8b97d', 'a': 'ab8f56', 'o': '8e723a',
    'R': 'cb8eb1', 'r': 'a16687', 'k': '804967',
}
INK = {key: (*bytes.fromhex(rgb), 255) for key, rgb in SWATCHES.items()}


def empty():
    return Image.new('RGBA', SIZE)


def facets(*shapes):
    """同一块布或同一束发的外形、转面，从下往上铺色。坐标为原帧像素。"""
    image = empty()
    draw = ImageDraw.Draw(image)
    for key, points in shapes:
        draw.polygon(points, fill=INK[key])
    return image


def rows(top, spans, image=None):
    if image is None:
        image = empty()
    for y, (left, span) in enumerate(spans, top):
        assert 0 <= y < SIZE[1] and 0 <= left <= SIZE[0] - len(span)
        for x, key in enumerate(span, left):
            if key != '.':
                image.putpixel((x, y), INK[key])
    return image


def windswept_hair():
    # 风从右下托住发腹。最高一绺反卷，较宽的第二绺接住它的暗面，外沿散出一根细丝。
    hair = rows(1, [
        (39,'hWH'), (38,'h...H'), (42,'WH'), (42,'WWH'), (42,'WWHh'),
        (41,'WWWHh'),(40,'WWWWHh'),(39,'WWWWHHh'),(38,'WWWWHHh'),
        (36,'WWWWWHHh'),(34,'WWWWWWHHh'),(32,'WWWWWWHHh'),(31,'WWWWWHHhh'),
        (31,'HHHHHHHhh'),(31,'HHHHHHhhh'),(32,'HHHHHhhhh'),
    ])
    rows(3, [
        (48,'hH'),(47,'H..h'),(46,'WH'),(46,'WHh'),(45,'WWHh'),(44,'WWWHh'),
        (43,'WWWWHh'),(42,'HWWWWH'),(41,'HWWWWHh'),(40,'HHWWWWHh'),(39,'HHWWWWWHh'),
        (37,'hHHWWWWWHhh'),(35,'hhHHWWWWWHhh'),(34,'hhhHHWWWHHhh'),
        (33,'hhhhhHHHHhhhm'),(33,'hhmmmmhhhhhmm'),(34,'hhhmmmmmhhhmm'),(35,'hhmmmnnmmm'),
    ], hair)
    rows(9, [
        (50,'hH'),(52,'h'),(52,'H'),(52,'H'),(51,'H'),(50,'WH'),(48,'HWH'),
        (46,'HWHh'),(44,'HHWHhh'),(41,'hHWHHhh'),(39,'hhHHHHhh'),
        (37,'mhhHHhhh'),(36,'nmmhhhh'),(35,'nnmmm'),
    ], hair)
    # 耳侧露出的后发从鬓发的背光面接入向右上翻起的发束。
    rows(10, [(36,'hH'),(37,'hhH'),(39,'hhH'),(40,'hhH'),(41,'mhH'),(42,'mhH'),
              (41,'mhH'),(40,'mhhH'),(40,'mhhH'),(39,'nmmhH'),(39,'nmmhh'),
              (38,'nmmhh'),(37,'nnmmh'),(37,'nmmh')], hair)
    return hair


def robe_tails():
    return facets(
        # 腿后的远衣角露出灰紫内衬。
        ('D', [(29,26),(23,24),(20,19),(16,16),(15,16),(16,20),(17,22),
               (16,24),(15,26),(12,28),(11,29),(14,29),(18,27),(20,27),(22,31),(28,32)]),
        ('L', [(24,26),(21,23),(19,20),(16,17),(17,20),(17,23),(16,25),
               (14,27),(17,26),(19,25),(21,27)]),
        ('c', [(16,16),(18,17),(20,20),(19,22),(17,20)]),
        # 近侧后摆从腰背垂下，外端又被气流兜回去，折返的尖角显露里布。
        ('K', [(23,29),(28,25),(34,23),(39,24),(41,26),(43,27),(45,26),
               (47,23),(49,22),(51,22),(53,20),(54,22),(54,25),(52,24),
               (50,24),(49,25),(48,27),(47,31),(45,34),(42,36),(39,38),(35,38),(31,36),(27,35),(24,33)]),
        ('D', [(25,29),(31,25),(36,24),(39,25),(41,27),(44,28),(46,26),
               (48,23),(50,22),(53,21),(54,24),(51,23),(49,24),(47,28),
               (46,31),(44,34),(40,36),(38,37),(35,37),(30,35),(26,33)]),
        ('V', [(27,29),(32,26),(36,25),(39,26),(42,28),(45,28),(48,24),
               (50,23),(48,26),(46,29),(43,31),(40,31),(36,30),(32,31),(29,32)]),
        ('V', [(31,33),(35,34),(40,34),(45,31),(43,34),(39,36),(36,36)]),
        ('L', [(51,22),(53,20),(54,22),(54,24),(52,23)]),
        ('C', [(52,21),(53,20),(54,22),(53,22)]),
    )


def far_arm():
    # 沿用常服原帧的五格小手。掌心向上，袖口从下方接到掌根。
    return rows(11, [
        (25,'PP'),(24,'sPP'),(24,'ts'),(24,'cCt'),(24,'LCCc'),
        (24,'lcCcL'),(25,'lLVVD'),(26,'VVDK'),(26,'VVDD'),(27,'VVDK'),
        (27,'VVDK'),(27,'VVDD'),(27,'VVDKK'),(28,'VDDK'),(29,'DDK'),
    ])


def far_leg():
    # 从抬高的靴口斜向右下到远膝，再向髋部收回。远膝落在近侧小腿的上方。
    return rows(10, [
        (7,'sp'),(8,'sppp'),(8,'tsppPP'),(9,'tssppPPp'),(11,'tssppPp'),
        (13,'tssppp'),(14,'tsppp'),(14,'tsspp'),(14,'tsspp'),(14,'ttssp'),
        (14,'ttssp'),(15,'ttssp'),(15,'ttsss'),(16,'ttssp'),(16,'ttsspp'),
        (17,'ttsspp'),(17,'ttsspp'),(18,'ttsspp'),(18,'tttssp'),(19,'tttss'),(20,'ttts'),
    ])


def far_boot():
    return rows(5, [
        (3,'rR'),(2,'rV'),(2,'RVD'),(2,'rVVDD'),(2,'rDVVVVD.g'),
        (3,'kKDVVDoGR'),(4,'rkDDDKgRR'),(5,'R.KDKrR'),(5,'kr.DR'),
    ])


def near_leg():
    # 大腿从前膝斜回裙口，迎光面顺着裙边延伸。
    thigh = rows(16, [
        (22,'pp'),(21,'pPPP'),(21,'pPPPp'),(21,'pPPPp'),(21,'pPPPp'),(20,'spPPPp'),
        (20,'spPPPp'),(19,'spPPPp'),(19,'spPPPp'),(18,'spPPPp'),(17,'spPPPp'),
        (17,'sPPPP'),(16,'sPPPP'),(16,'sPPPp'),(15,'tsPPp'),(15,'tsPP'),(15,'tsp'),
    ])
    # 横过远腿的小腿在内膝压出短短一道折影，外膝保持连贯的亮面。
    return rows(18, [
        (22,'PP'),(19,'ppPPPP'),(16,'pPPPPPPPPp'),(12,'ppPPPPPPPPst'),
        (11,'spPPPPPPsstp'),(12,'sspppsss'),(15,'tss'),
    ], thigh)


def near_boot():
    return rows(18, [
        (7,'rR'),(6,'rD'),(5,'rVD...g'),(5,'RVVVDDgGR'),(5,'rDVVVVDgRR'),
        (6,'kKDDVDKrRR'),(7,'rkKKDKrR'),(9,'r.DKR'),(10,'kKR'),
    ])


def petticoat():
    return rows(24, [
        (24,'ji'),(23,'jiI'),(21,'iIIij'),(20,'iIijiIj'),(19,'IiIIIij'),
        (17,'iIIIiIjjj'),(17,'IIjiIiijji'),(15,'iIIjiIijji'),(13,'iIIjiijjiIj'),
        (14,'IjijiIjjiIj'),(15,'jjiIIjiiIj'),(17,'ij.jijj'),
    ])


def pleated_skirt():
    return facets(
        ('K', [(15,32),(17,31),(19,31),(20,29),(22,28),(23,26),(25,24),
               (28,26),(29,30),(27,35),(25,37),(21,37),(18,36),(15,34)]),
        ('D', [(15,32),(18,32),(20,30),(22,29),(24,26),(25,25),(28,27),
               (27,32),(25,36),(22,36),(18,35)]),
        ('V', [(16,32),(18,32),(21,30),(23,28),(24,28),(23,31),(20,33),(18,34)]),
        ('V', [(21,35),(23,33),(25,28),(26,28),(25,32),(24,35),(23,36)]),
        ('F', [(16,32),(19,31),(19,32),(18,33)]),
    )


def blouse():
    return rows(23, [
        (31,'bss'),(30,'tpssp'),(29,'jIipPp'),(28,'iiIIij'),(27,'iIIiIIj'),
        (26,'iIIiIIIj'),(25,'iIIiIIIIj'),(25,'IiiIiIIij'),(24,'iIiiIIIij'),
        (24,'iIIiIIIij'),(23,'jIIiIIij'),(23,'iIIIIij'),(22,'jiIIIij'),(22,'jiIIij'),
        (23,'jii'),
    ])


def robe_front():
    return facets(
        ('K', [(31,25),(33,23),(36,23),(38,25),(38,29),(36,32),(34,33),
               (31,33),(29,36),(26,37),(27,34),(29,30)]),
        ('D', [(31,25),(34,24),(36,24),(37,26),(36,29),(34,31),(31,32),
               (29,35),(27,36),(29,32)]),
        ('V', [(31,26),(33,25),(36,24),(35,26),(32,29),(30,32),(29,33)]),
        ('L', [(30,25),(32,23),(35,22),(38,22),(39,23),(38,25),(35,26),(32,27)]),
        ('c', [(31,25),(33,23),(36,22),(38,22),(37,24),(35,25),(32,26)]),
    )


def near_arm():
    # 近手侧放，短腕从宽袖的斜口伸出，掌形在袍片前留出轮廓。
    return rows(24, [
        (43,'wP'),(35,'VV.....PPs'),(34,'VVD....ps'),
        (33,'VVDD...Cp'),(33,'VDDK..Cwwc'),(33,'VDDDKlCCCL'),(34,'VDDDlLCCcL'),
        (35,'DDDlcCccLL'),(35,'KDDlCcclL'),(36,'KKlcLLl'),(37,'KlLl'),
    ])


def brooch_and_bow():
    bow = rows(25, [
        (28,'g'),(27,'gG..g'),(27,'aGGagG'),(26,'gaGao'),(25,'gG..g'),
        (24,'ag...g'),(24,'g'),
    ])
    return rows(27, [(35,'g'),(34,'aVg'),(35,'G'),(35,'m')], bow)


def head_and_fringe():
    # 取画师无帽头第 00 格的头冠，用整数错位保留后仰头势。
    with Image.open(HEAD) as strip:
        original = strip.convert('RGBA').crop((12,7,31,33)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    hair = empty()
    for v in range(3,17):
        for u in range(3,19):
            color = original.getpixel((u,v))
            if color not in (INK['W'], INK['h'], INK['m']):
                continue
            tilted_x = u + round((v - 10) / 7)
            x = 24 + tilted_x
            y = 8 + v - round((tilted_x - 9) / 7)
            if y < 14:
                hair.putpixel((x,y), color)

    # 两边眼尾随头势错开一格，近侧多一格睫毛。暖色颊线收向短下巴。
    face = rows(14, [
        (32,'ppppp'),(30,'pPPPPPpp'),(29,'pPPPPPPPPp'),(29,'pPPPPPPPppp'),
        (29,'ppppppbpppp'),(29,'bpPPPpPpppp'),(28,'pPPppPPPKpp'),(28,'pKPPPPKKPpp'),
        (29,'PKPPPPspps'),(29,'spPPPPppp'),(29,'sPPPPpPps'),(30,'ssstPp'),(31,'pPp'),
    ])

    # 发尖之间留透空，叠在脸上即露出眼线和脸颊。
    rows(14, [(26,'hWWWWWWWWWWWWWWh'),(27,'WWWWWWhWWWWWWWh'),
              (27,'WWWWWhWWWhWWWWh'),(27,'WWWhWhWWhWWWWh'),
              (27,'WWmWWhWh.hWWWh'),(27,'Wh.hWhh..hWWHh'),(27,'Wh..hh....WWhm'),
              (27,'Wh........WWh'),(27,'hh.......hWWh'),(28,'h......hWWWh'),
              (35,'HWhh'),(34,'hWhh'),(30,'HWhh'),(30,'h')], hair)
    # 头顶的呆毛反向内钩，与被风托起的大绺之间留一格空隙。
    rows(7, [(30,'hW'),(29,'W'),(29,'H'),(30,'h'),(30,'Wh')], hair)
    return face, hair


def tied_lock():
    return rows(9, [
        (22,'Wh'),(21,'W'),(21,'h'),(21,'Wh'),(22,'hW'),(23,'g'),(23,'aG'),
        (24,'hW'),(25,'hh'),(26,'hW'),(26,'hWh'),(27,'hh'),
    ])


def artwork():
    face, fringe = head_and_fringe()
    return {
        '01 后发 · 上扬的银发': windswept_hair(),
        '02 外袍 · 迎风翻起的后摆': robe_tails(),
        '03 远臂 · 翻袖与手掌': far_arm(),
        '04 远腿 · 斜抬的小腿': far_leg(),
        '05 远靴 · 侧面的短跟': far_boot(),
        '06 近腿 · 收起的膝盖': near_leg(),
        '07 近靴 · 翘尖与靴扣': near_boot(),
        '08 衬裙 · 翻起的白边': petticoat(),
        '09 短裙 · 深紫裙褶': pleated_skirt(),
        '10 衬衫 · 白色前襟': blouse(),
        '11 外袍 · 翻领与前身': robe_front(),
        '12 近臂 · 袖口与手掌': near_arm(),
        '13 饰物 · 金领结与胸针': brooch_and_bow(),
        '14 面部 · 合眼与脸颊': face,
        '15 前发 · 刘海与回卷的鬓发': fringe,
        '16 侧发 · 金环束发': tied_lock(),
    }


def export(from_layers):
    if from_layers:
        layers = {p.stem: ORA['read_rgba'](p) for p in sorted(LAYERS.glob('*.png'))}
    else:
        layers = artwork()
    assert len(layers) == 16
    LAYERS.mkdir(parents=True, exist_ok=True)
    merged = empty()
    for name, layer in layers.items():
        assert layer.size == SIZE and layer.getbbox(), name
        assert not any(layer.getchannel('A').histogram()[1:255]), name
        if not from_layers:
            layer.save(LAYERS / f'{name}.png')
        merged.alpha_composite(layer)
    png = OUT / f'{NAME}_分层合成.png'
    ora = OUT / f'{NAME}.ora'
    merged.save(png)
    ORA['write_ora'](ora, list(layers), list(layers.values()), merged)
    ORA['read_ora'](ora, LAYERS, png)
    preview = Image.new('RGB', (SIZE[0] + 8, SIZE[1] + 8), '#99a9b6')
    preview.paste(merged, (4, 4), merged)
    preview.resize((preview.width * 8, preview.height * 8), Image.Resampling.NEAREST).save(OUT / f'{NAME}_8倍预览.png')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--from-layers', action='store_true', help='从独立图层重组')
    export(parser.parse_args().from_layers)
