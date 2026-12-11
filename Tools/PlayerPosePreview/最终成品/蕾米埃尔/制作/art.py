"""蕾米埃尔白衣站姿。人物在项目第 00 帧上起稿，双翼用完整宽画布作画。"""

from pathlib import Path

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
POSE = HERE.parents[2]
ARMOR = POSE.parents[1] / 'Items/Armors/新版身体'
FRAME = (40, 56)
SIZE = (80, 56)
OFFSET = (20, 0)


def palette(**swatches):
    return {key: (*bytes.fromhex(value), 255) for key, value in swatches.items()}


HAIR = palette(U='805770', V='a2637f', v='bc758e', m='da92a4',
               P='f0b2ba', H='ffdade', L='ffe6e3')
SKIN = palette(s='ffebe1', c='f2cabb', t='d69d90', n='b77678',
               e='493846', i='915378', p='d082a0', j='eeb797', w='fffaf1')
CLOTH = palette(K='514d68', k='6b627f', d='837b9c', v='a097b4',
                m='bdb6cc', p='d9d5e2', W='efeef2', L='fcf9f6',
                b='6c5989', a='9a82b4', A='c9b3dc', S='929eaf', I='d5e5e8')
LEG = palette(t='d69d90', s='ffebe1', c='f1cec7', v='baa0b1',
              m='d4bfd1', P='f2e5ec', H='fcf0ee',
              k='565069', d='786d91', b='9989ac', a='bbaacb', I='dad6e8')
METAL = palette(k='6a687f', d='82819a', v='a09fb6', m='bbc0d1',
                p='d4dce4', W='e9eff0', L='fafaf6', a='b6aec7',
                u='77758d', E='665b75', r='a55e79', R='d6899d', G='f9c4c9')
FEATHER = palette(d='83788f', v='a195ac', m='b9abc3', p='d2c5db',
                  W='e7deec', L='f7f1f5')


def blank(size=FRAME):
    return Image.new('RGBA', size)


def rows(image, colors, y, strokes):
    """每一行的 x 单独定位，点表示该笔留空。"""
    for dy, (x, stroke) in enumerate(strokes):
        for dx, key in enumerate(stroke):
            if key != '.':
                image.putpixel((x + dx, y + dy), colors[key])
    return image


def composite(images, size=FRAME):
    result = blank(size)
    for image in images:
        result.alpha_composite(image)
    return result


def on_wide_frame(image):
    plate = blank(SIZE)
    plate.alpha_composite(image, OFFSET)
    return plate


def frame(file, column=0):
    with Image.open(ARMOR / file) as sheet:
        x = column * FRAME[0]
        return sheet.convert('RGBA').crop((x, 0, x + FRAME[0], FRAME[1]))


def template_pixels(image, source, box, swatches):
    lookup = {(*bytes.fromhex(key), 255): value for key, value in swatches.items()}
    left, top, right, bottom = box
    for y in range(top, bottom):
        for x in range(left, right):
            color = source.getpixel((x, y))
            if color in lookup:
                image.putpixel((x, y), lookup[color])


def facets(image, colors, shapes):
    draw = ImageDraw.Draw(image)
    for key, points in shapes:
        draw.polygon(points, fill=colors[key])


def seams(image, colors, lines):
    draw = ImageDraw.Draw(image)
    for key, points in lines:
        draw.line(points, fill=colors[key])


def metal_wings():
    image = blank(SIZE)
    # 两侧肩后的弯折翼根。远翼横向缩短，斜切面比近翼深一级。
    facets(image, METAL, [
        ('d', [(43,27),(48,24),(53,17),(56,14),(59,14),(57,19),(52,25),(47,28)]),
        ('m', [(45,26),(51,22),(54,16),(57,14),(57,18),(52,23),(48,26)]),
        ('v', [(49,24),(53,20),(56,15),(57,16),(55,21),(51,24)]),
        ('d', [(56,15),(58,16),(59,20),(59,25),(57,22),(56,18)]),
        ('v', [(56,16),(58,17),(58,20),(58,23),(57,21)]),
        ('u', [(57,15),(59,16),(61,21),(63,28),(60,25),(58,20)]),
        ('m', [(58,16),(59,17),(61,22),(62,26),(60,23),(59,19)]),
        ('d', [(58,15),(62,17),(65,23),(69,31),(66,30),(62,26),(60,21)]),
        ('v', [(59,16),(62,18),(64,22),(68,29),(65,27),(61,22)]),
        ('m', [(60,17),(63,19),(65,23),(67,28),(64,24),(61,21)]),
        ('d', [(59,14),(62,15),(67,18),(71,23),(77,31),(73,30),(68,27),(65,24),(61,19)]),
        ('v', [(59,15),(63,16),(67,20),(72,25),(76,30),(72,28),(67,25),(63,21)]),
        ('m', [(62,16),(67,18),(71,22),(73,26),(69,24),(66,21)]),
        ('v', [(55,15),(56,12),(59,12),(63,14),(67,17),(70,20),(71,23),(66,20),(62,18),(57,17)]),
        ('m', [(55,15),(56,13),(59,13),(65,16),(69,20),(65,18),(60,17),(57,16)]),
        ('p', [(56,14),(57,13),(59,13),(63,15),(59,15),(58,14)]),
    ])
    rows(image, METAL, 22, [(66,'vRR'), (66,'rEr')])
    rows(image, METAL, 21, [(61,'Rr'), (61,'ur')])
    rows(image, METAL, 19, [(58,'r')])
    # 近翼最长的一片先收尖；三片的切面、翼尖和眼窝位置分别落笔。
    facets(image, METAL, [
        ('d', [(23,14),(26,14),(28,17),(30,21),(34,24),(39,26),(37,29),(31,26),(27,22),(25,18)]),
        ('m', [(25,15),(27,16),(29,21),(33,24),(38,26),(36,27),(31,25),(28,22)]),
        ('p', [(25,15),(26,15),(27,17),(28,20),(26,19)]),
        ('v', [(23,16),(26,16),(26,20),(25,23),(22,25),(22,21)]),
        ('m', [(23,17),(25,17),(25,21),(23,24),(23,20)]),
        ('d', [(21,16),(25,16),(25,20),(23,25),(20,29),(20,25),(20,21)]),
        ('m', [(21,17),(24,17),(24,21),(22,25),(20,28),(21,23)]),
        ('p', [(22,17),(23,17),(23,22),(21,26),(21,22)]),
        ('u', [(17,17),(23,17),(22,21),(21,26),(18,29),(12,33),(14,28),(16,23)]),
        ('m', [(17,18),(22,17),(21,21),(20,26),(17,29),(13,32),(15,27)]),
        ('p', [(19,18),(21,18),(20,23),(18,27),(14,31),(16,27)]),
        ('W', [(17,27),(18,25),(18,27),(14,31)]),
        ('d', [(15,17),(22,16),(21,19),(18,23),(15,27),(10,31),(5,33),(2,33),(5,29),(10,23)]),
        ('m', [(15,18),(21,16),(20,19),(17,23),(14,27),(9,31),(3,33),(7,28),(11,23)]),
        ('p', [(14,20),(18,18),(17,21),(13,25),(10,29),(4,32),(7,28)]),
        ('W', [(10,26),(13,23),(12,26),(8,29),(5,31)]),
        ('v', [(21,15),(26,12),(24,16),(21,19),(17,20),(12,23),(8,26),(10,21),(15,18)]),
        ('p', [(20,15),(25,12),(23,16),(20,18),(16,19),(11,22),(9,24),(11,20),(15,17)]),
        ('W', [(19,15),(24,13),(21,16),(16,17),(12,20),(10,21),(14,18)]),
        ('L', [(19,15),(23,14),(20,15),(16,17)]),
    ])
    rows(image, METAL, 21, [(14,'vdd'), (13,'vGGR'), (13,'uRrEr'), (13,'duRv')])
    rows(image, METAL, 21, [(19,'GR'), (18,'vRr'), (18,'uE')])
    rows(image, METAL, 20, [(22,'Rr'), (22,'E')])
    seams(image, METAL, [('p', [(57,14),(60,15),(63,17)]), ('m', [(72,26),(75,29)])])
    return image


def feather_wings():
    image = blank(SIZE)
    # 远侧羽翼向外舒展；近侧从腕折向下，末端回向身体。
    facets(image, FEATHER, [
        ('v', [(37,32),(38,34),(35,36),(32,36),(30,35),(28,33),(27,38),(26,37),(27,41),(26,40),(29,46),(26,44),(23,40),(23,42),(21,38),(21,39),(20,35),(21,32),(24,29),(26,27),(28,26),(31,30),(33,32)]),
        ('m', [(36,32),(37,34),(34,35),(32,35),(29,33),(27,29),(28,27),(31,30),(33,32)]),
        ('p', [(26,28),(28,26),(29,28),(28,31),(27,34),(26,34),(26,38),(25,37),(26,41),(24,39),(26,43),(28,45),(25,42),(22,38),(23,39),(21,36),(22,33),(24,30)]),
        ('W', [(25,29),(27,27),(28,27),(27,31),(26,32),(26,34),(25,33),(24,36),(24,34),(23,36),(23,34),(21,36),(22,32)]),
        ('L', [(25,29),(27,27),(27,29),(26,31),(25,31),(25,32),(23,33)]),
        ('W', [(23,35),(24,34),(24,36),(25,39),(23,37)]),
        ('W', [(25,38),(26,40),(26,42),(28,45),(25,41)]),
    ])
    rows(image, FEATHER, 27, [
        (50,'mp'),(49,'mWWpm'),(48,'vmWpWpm'),(47,'vmmppWpp'),
        (46,'vmmvmpWppmmm'),(45,'vmmvvmmppWpp'),(44,'dvvmmvvmpppppm'),
        (45,'dvvmvvvmppmpWppm'),(47,'dv.vvvmvvmpppppmmm'),
        (52,'v.vvvmv.mpppmm'),(58,'v..mpppmm'),(63,'vmppmv'),(68,'m'),
    ])
    seams(image, FEATHER, [
        ('p', [(22,34),(21,37)]), ('m', [(22,35),(22,39)]),
        ('W', [(24,36),(24,38),(25,40)]), ('p', [(25,41),(27,44),(29,46)]),
        ('v', [(26,32),(25,34),(25,35)]), ('m', [(22,35),(22,37)]),
    ])
    return image


def streamers():
    image = blank(SIZE)
    facets(image, CLOTH, [
        ('a', [(37,34),(39,35),(37,39),(33,41),(30,42),(28,42),(30,40),(33,40)]),
        ('p', [(37,34),(39,34),(36,38),(33,40),(29,41),(31,39),(33,39)]),
        ('W', [(37,34),(38,35),(35,38),(32,39),(35,37)]),
        ('b', [(29,41),(30,42),(28,44),(29,46),(32,47),(33,47),(32,48),(29,47),(27,45),(27,43)]),
        ('a', [(28,43),(29,42),(28,44),(29,46),(31,47),(29,46),(28,45)]),
        ('d', [(43,35),(45,35),(49,38),(52,39),(55,41),(58,41),(60,40),(58,42),(55,43),(51,41),(47,40),(45,38)]),
        ('p', [(44,35),(46,36),(49,38),(53,39),(56,41),(59,41),(56,42),(52,40),(48,39)]),
        ('a', [(44,36),(46,37),(47,41),(50,44),(52,46),(53,48),(51,50),(52,48),(50,46),(48,44),(46,42)]),
    ])
    return image


def hair_back():
    image = blank()
    rows(image, HAIR, 10, [
        (16,'vvmmmvv'),(14,'vmmmmmmmvvv'),(13,'vmmmPPmmmmvvv'),
        (12,'vmmmPPmmmmmmvv'),(12,'vmmmPPmmmmmmvvV'),(11,'vvmmPPmmmmmmmvvV'),
        (11,'vvmPPmmmmmmmmvvV'),(11,'vvmPPmmmmmmmmvvVV'),(10,'VvmmPmmmmmmmmvvvVV'),
        (10,'VvmmmmmmmmmmmvvvVV'),(10,'VvmmmmmmvvvvvvvvVV'),(10,'VvvmmmmvvvvvvvvVVV'),
        (11,'VvvvmmmmvvvvvvVVV'),(11,'UVvvvvmmmvvvvVVVVv'),(12,'UVVvvmmvvVVVVVvvm'),
        (12,'vVVvvvmmvVVV..Vvm'),(11,'vvVVvvmvVV.....vvmm'),(10,'v..vvvmvV........vv'),
        (13,'Vvmv'),
    ])
    # 靠后的银色菱形发饰在耳后断续露出。
    rows(image, CLOTH, 12, [(12,'d'),(11,'Sp'),(11,'dI'),(10,'dS')])
    rows(image, CLOTH, 17, [(10,'d'),(9,'SI'),(10,'k')])
    return image


def head():
    image = blank()
    rows(image, SKIN, 12, [
        (18,'ccsssc'),(17,'cssssssc'),(16,'cssssssssc'),(16,'csssssssssc'),
        (15,'tcsssssssssc'),(15,'tcsssssssssc'),(15,'tcsssssssssc'),
        (15,'tcsssssssssc'),(15,'tcsssssssssc'),(16,'tcsssssssc'),
        (17,'csssssssc'),(18,'csssssc'),(20,'nnt'),(20,'ttc'),
    ])
    template_pixels(image, frame('Elaina2head.png'), (17, 17, 26, 24), {
        '2d2934':SKIN['e'], '575aad':SKIN['i'], '9296fd':SKIN['p'], 'f7f7f2':SKIN['w'],
        'fee9dd':SKIN['s'], 'ecbca9':SKIN['c'], 'd59e89':SKIN['t'], 'b86969':SKIN['t'],
    })
    image.putpixel((20,21), SKIN['j'])
    # 下巴处的亮肤色成片收口，颈部紧贴下巴压两格暖影。
    rows(image, SKIN, 22, [(18,'sssssss'),(18,'csssssc'),(20,'nnc')])
    rows(image, HAIR, 8, [
        (17,'mPPPPmm'),(15,'mPPPHHHPPPm'),(14,'mPPHHHHHPPPPmv'),
        (13,'mPPHHHHHHPPPPPmv'),(12,'mPPHHHHPPPPPPPPmv'),
        (12,'mPHHHPPPPPPPPPPmv'),(11,'vPPHHPPPPPPPPPPPmv'),
    ])
    rows(image, HAIR, 9, [(19,'mPP'),(18,'PmPPH'),(16,'HPmPPHH'),(15,'HPm')])
    rows(image, HAIR, 10, [(24,'PP'),(24,'PHH'),(25,'PHH'),(26,'PH')])
    # 近侧长弧落到脸颊再往内扣，远侧更窄。中间一束斜落在两眼之间。
    rows(image, HAIR, 13, [
        (12,'mPHHPPm'),(12,'mPHHPPm'),(11,'vPPHHPPm'),(11,'vPPHHPPm'),
        (11,'vPPHPPm'),(11,'vPPPPPm'),(11,'vmPPPPm'),(11,'vmPPPPm'),
        (12,'vmPPPP'),(12,'VvmPPHP'),(13,'VvvmmP'),(14,'Vvmmm'),(15,'Vvm'),
    ])
    rows(image, HAIR, 14, [
        (18,'PPPHHPP'),(18,'mPPHHPP'),(19,'mPPHPPm'),(20,'mPPPPm'),
        (20,'vmPPm'),(21,'vPP'),(22,'m'),
    ])
    rows(image, HAIR, 14, [
        (25,'mPHmv'),(25,'mPPmv'),(25,'vPPmv'),(26,'PPmv'),(26,'PPmv'),
        (26,'PPmv'),(26,'Pmmv'),(26,'Pmv'),(25,'Pmmv'),(24,'mPPm'),(25,'vmm'),
    ])
    # 发箍从鬓发下穿过。远眉上方的四芒发夹只占三行。
    rows(image, CLOTH, 12, [(21,'SI'),(18,'dSI')])
    rows(image, CLOTH, 14, [(24,'S'),(23,'dIS'),(24,'d')])
    return image


def arms():
    def arm(near):
        image = blank()
        if near:
            rows(image, SKIN, 25, [(16,'tcs'),(15,'tcss'),(15,'csss'),(14,'tcss'),(14,'css')])
            rows(image, CLOTH, 28, [
                (14,'daAb'),(13,'bAab'),(13,'kabb'),(13,'bmma'),(12,'dmppa'),
                (12,'vppmd'),(11,'dmpWm'),(11,'vmWpm'),(10,'dmWWma'),(11,'vpWmd'),(12,'pWm'),
            ])
            col = 2
        else:
            rows(image, SKIN, 25, [(24,'tcs'),(24,'tcss'),(24,'tcss'),(24,'tcss'),(25,'css')])
            rows(image, CLOTH, 28, [
                (25,'kvd'),(25,'dab'),(25,'kab'),(25,'dvm'),(25,'dmp'),(25,'dmp'),
                (25,'dvmp'),(25,'vmpm'),(25,'dmpWm'),(25,'vmpWm'),(26,'mpWm'),
            ])
            col = 8
        template_pixels(image, frame('Elaina2body.png', col), (0,37,40,41),
                        {'fee9dd':SKIN['s'], 'd8a08b':SKIN['t']})
        return image
    return arm(False), arm(True)


def legs():
    near, far = blank(), blank()
    rows(near, LEG, 34, [(18,'tss'),(18,'tssc'),(17,'tsssc'),(17,'tsssc'),
                         (17,'tsss'),(17,'tss'),(17,'ccc')])
    rows(far, LEG, 34, [(21,'tss'),(21,'tssc'),(21,'tssc'),(21,'tsssc'),
                        (22,'tssc'),(22,'tss'),(22,'ccc')])
    source = frame('Elaina2legs.png')
    # 原稿腿部 41–49 行的内收、膝与脚踝。双腿同高的袜口压上半格明暗。
    for image, box in [(near,(0,41,21,50)), (far,(21,41,40,50))]:
        template_pixels(image, source, box, {'fee9dd':LEG['P'], 'd8a08b':LEG['P'], 'a16687':LEG['v']})
    rows(near, LEG, 39, [(17,'tss'),(17,'css'),(17,'cvv'),(17,'mHH'),(17,'mPP'),
                         (16,'mPP'),(16,'mPP'),(15,'mmP'),(15,'mmP'),(14,'vmm'),(15,'mP')])
    rows(far, LEG, 39, [(22,'tss'),(22,'css'),(22,'cvv'),(22,'mHH'),(22,'mPP'),
                        (23,'mPP'),(23,'mPP'),(23,'mmP'),(24,'mP'),(24,'vmP'),(24,'mP')])
    # 紫灰浅口鞋，鞋口交叉带收在脚背。右鞋沿踝部斜落，鞋跟与前掌分开。
    rows(near, LEG, 50, [(14,'vmP'),(14,'bmP'),(14,'aPd'),(14,'dbI'),(14,'kbad'),(14,'kdbb')])
    rows(far, LEG, 50, [(24,'mPv'),(24,'mPd'),(24,'dPab'),(24,'bbIa'),(24,'k.dab'),(24,'k.dabb')])
    return far, near


def dress():
    image = blank()
    # 身后层叠裙片与侧褶。鬓发下仍留出肩头与上臂之间的裸肤。
    rows(image, CLOTH, 33, [
        (16,'kvmppppmd'),(16,'dvmpppppmd'),(15,'dvmpppppmmvd'),
        (14,'kvmpppppmmvmd'),(14,'vAmpppppvmpmv'),(13,'bAampmpmvmpmvd'),
        (13,'aAabmvmvvmvmvv'),(13,'ba..dvmdvvmd.v'),(14,'b....dv..vd'),
    ])
    rows(image, SKIN, 25, [(17,'tcsssssc'),(17,'csssssssc'),(16,'tcssssssssc'),(16,'tcsssssssss'),(16,'tcssssssssc')])
    rows(image, CLOTH, 24, [
        (19,'v..d'),(18,'pI..Sp'),(17,'pWmdkSW'),(16,'mp..bAb.p'),(16,'Wp...IS..p'),
    ])
    rows(image, CLOTH, 29, [
        (16,'mpWWpbbpWWp'),(16,'vaAAabkAApp'),(17,'daabbKbvam'),
        (17,'vmpWmbbmm'),(17,'mpWWWdmp'),(17,'mpWWpSpW'),(16,'mpWWpvdWp'),
        (16,'pWWWpSdWpm'),(15,'mpWWpvdWpmv'),(15,'pWWpmdvWpmva'),
        (14,'mWWpmdmWpmmva'),(14,'pWpm.dmWpmva'),(14,'Wp...dmWpm.v'),(14,'p.....mWpv'),(21,'mv'),
    ])
    return image


def plates():
    far_arm, near_arm = arms()
    far_leg, near_leg = legs()
    return {
        '01 翼装 · 银灰翼片与绯色眼纹': metal_wings(),
        '02 羽翼 · 腰后双翼': feather_wings(),
        '03 裙带 · 银白飘带与紫色内衬': streamers(),
        '04 后发 · 玫瑰色短卷与耳后发饰': on_wide_frame(hair_back()),
        '05 远臂 · 离肩袖与手': on_wide_frame(far_arm),
        '06 远腿 · 长袜与系带鞋': on_wide_frame(far_leg),
        '07 近腿 · 长袜与系带鞋': on_wide_frame(near_leg),
        '08 衣裙 · 领花、束腰与羽形裙片': on_wide_frame(dress()),
        '09 近臂 · 离肩袖与手': on_wide_frame(near_arm),
        '10 头部 · 面部、斜刘海与星形发夹': on_wide_frame(head()),
    }
