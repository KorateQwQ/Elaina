"""桐间纱路新作：逐格绘制、同原点分层及交付回读。旧测试目录不参与输入。"""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as ET
import json
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[4]
BASE = PROJECT / 'Tools/PlayerPosePreview'
OUT = HERE / '立绘'
SIZE = (40, 56)
NN = Image.Resampling.NEAREST
P = {
    'h':'FFF0BE', 'g':'F5D996', 'm':'E5B774', 's':'C78E56', 'o':'966545',
    'W':'FAF8F0', 'w':'DEDCE0', 'c':'B5AFBE', 'd':'857D92',
    'B':'302C39', 'b':'46404D', 'v':'5D5665', 'l':'78707E',
    'F':'FEE9DD', 'K':'ECBCA9', 'k':'D8A08B', 'r':'B86969',
    'T':'428F84', 't':'285855', 'G':'E5BF72', 'a':'AE854C',
}

def blank():
    return Image.new('RGBA', SIZE)

def color(key):
    return '#' + P[key]

def ink(rows):
    im = blank()
    for y, x, row in rows:
        for i, ch in enumerate(row):
            if ch != '.':
                im.putpixel((x+i, y), tuple(bytes.fromhex(P[ch])) + (255,))
    return im

def poly(im, points, key):
    ImageDraw.Draw(im).polygon(points, fill=color(key))

def line(im, points, key):
    ImageDraw.Draw(im).line(points, fill=color(key), width=1)

def over(layers):
    im = blank()
    for layer in layers:
        im.alpha_composite(layer)
    return im

def read(path):
    return Image.open(path).convert('RGBA')

def png(im):
    buffer = BytesIO()
    im.save(buffer, format='PNG')
    return buffer.getvalue()

def parts():
    # 短发后侧是独立完整发面；比贴脸金发暗一档。
    back = ink([
        (12,15,'ssssssssss'),(13,14,'smmmmmmmmms'),
        (14,13,'smmmmmmmmmmms'),(15,12,'smmmmmmmmmmmms'),
        (16,12,'smmmmmmmmmmmms'),(17,12,'smmmmmmmmmmmms'),
        (18,12,'smmmmmmmmmmmmms'),(19,12,'smmmmmmmmmmmmms'),
        (20,12,'smmmmmmmmmmmmms'),(21,12,'smmmmmmmmmmmmms'),
        (22,12,'smmmmmmmmmmmmms'),(23,11,'smmmmmmmmmmmmmmms'),
        (24,12,'smmssmmmmmmssmms'),(25,13,'sms.ssssssss.ms'),
        (26,14,'s...sssss....s'),
    ])
    ears = ink([
        (13,12,'cW.............Wc'),(14,12,'cW.............Wc'),
        (15,11,'cWW.............Wc'),(16,11,'cWW.............Wc'),
        (17,10,'cWW..............Wc'),(18,10,'cWW..............WWc'),
        (19,9,'cWW................Wc'),(20,9,'cW.................WWc'),
        (21,10,'c...................Wc'),(22,30,'c'),
    ])
    far = ink([
        (25,24,'dw'),(26,24,'wWc'),(27,24,'wWWc'),(28,24,'wWWc'),
        (29,25,'wWWc'),(30,25,'cwWc'),(31,26,'ccw'),
        (32,26,'kF'),(33,26,'kF'),(34,26,'kF'),(35,27,'kF'),
        (36,27,'cW'),(37,27,'Bb'),(38,28,'k'),
        (39,27,'kF'),(40,27,'FF'),
    ])
    # 腿部使用第 00 帧实际内收轮廓；袜口以下重新画平底系带鞋。
    original_legs = read(PROJECT / 'Items/Armors/新版身体/Elaina2legs.png').crop((0,0,40,56))
    legs = []
    for is_near in (False, True):
        leg = blank()
        for y in range(41,49):
            for x in range(40):
                px = original_legs.getpixel((x,y))
                if not px[3] or ((x < 21) != is_near):
                    continue
                if px[:3] not in ((254,233,221),(216,160,139)):
                    continue
                key = 'k' if y <= 42 else ('c' if x == (15 if is_near else 23) else 'W')
                leg.putpixel((x,y), tuple(bytes.fromhex(P[key]))+(255,))
        if is_near:
            leg.alpha_composite(ink([
                (34,19,'kFF'),(35,19,'kFF'),(36,18,'kFF'),
                (37,18,'kFF'),(38,17,'kFF'),
                (39,17,'kkk'),(40,17,'kkk'),
                (43,17,'cWW'),(44,16,'cWW'),(45,16,'cWW'),
                (46,15,'cWW'),(47,15,'cWW'),(48,15,'cWW'),
                (49,14,'cWW'),(50,14,'cWW'),(51,14,'cWW'),
                (52,14,'BWw'),(53,14,'Bvb'),(54,14,'Bvbb'),(55,14,'BBBBB'),
            ]))
        else:
            leg.alpha_composite(ink([
                (34,22,'kFF'),(35,22,'kFF'),(36,22,'kFF'),
                (37,22,'kFF'),(38,22,'kFF'),
                (39,22,'kkk'),(40,22,'kkk'),
                (43,22,'cWW'),(44,23,'cWW'),(45,23,'cWW'),
                (46,23,'cWW'),(47,24,'cW'),(48,24,'cW'),
                (49,24,'cWW'),(50,24,'cWW'),(51,24,'cWW'),
                (52,24,'BWw'),(53,24,'Bvbb'),(54,24,'Bvvbb'),(55,24,'B.BBB'),
            ]))
        legs.append(leg)
    shirt = blank()
    poly(shirt,[(18,25),(23,25),(26,28),(24,34),(17,34),(16,28)],'w')
    poly(shirt,[(19,26),(23,26),(24,31),(22,34),(18,33),(18,28)],'W')
    shirt.alpha_composite(ink([(24,20,'rr'),(25,20,'kK'),(26,19,'WFWW'),
        (27,18,'wWWwWW'),(28,20,'wW'),(29,20,'Ww'),(30,20,'wW'),(31,20,'Ww')]))
    skirt = ink([
        (32,18,'BbbbbBB'),(33,17,'BbvbbbbbB'),(34,17,'BbvbbvbbB'),
        (35,16,'BbvvbbvvbbB'),(36,15,'BbvBbbvvBbbB'),
        (37,15,'BvvBbbvvBbbvB'),(38,14,'BvvBbbvvBBbvvB'),
        (39,13,'BbvBBbbvvBBbvvBB'),(40,13,'cwWcwWcwWcwWcwwc'),
    ])
    apron = ink([
        (33,18,'cwwwwwc'),(34,17,'cWWWWWWwc'),(35,17,'wWWWWWWwc'),
        (36,16,'cWWWWWWWwwc'),(37,16,'cwWWWWWWwwc'),
        (38,17,'WcwWcwWcwW'),
    ])
    vest = ink([
        (26,17,'Bb.....bB'),(27,17,'Bb.....bB'),(28,17,'Bb.....bB'),
        (29,17,'Bbw...wbB'),(30,17,'BbbwwwbbB'),
        (31,17,'BbGbbbGbB'),(32,17,'BbbbbbbbB'),
        (33,17,'BbGbbbGbB'),(34,16,'BbbbbbbbbbB'),
        (35,16,'BbbvbBbvbbB'),(36,16,'BbbB...BbbB'),(37,17,'B.......B'),
    ])
    bow = ink([(26,19,'B..B'),(27,19,'bGB'),(28,19,'B.B')])
    near = ink([
        (26,16,'cw'),(27,15,'cWW'),(28,14,'cWWW'),(29,13,'cWWWW'),
        (30,12,'cwWWW'),(31,12,'cwWWc'),(32,12,'cwcc'),
        (33,12,'kFF'),(34,12,'kFF'),(35,12,'kFF'),(36,12,'kF'),
        (37,11,'cWw'),(38,11,'Bbb'),(39,12,'FF'),
    ])
    # 掌尖按正式站姿原位保留，袖口与手镯停在掌根上方。
    near.putpixel((12,38),tuple(bytes.fromhex(P['F']))+(255,))
    near.putpixel((13,38),tuple(bytes.fromhex(P['k']))+(255,))
    near.putpixel((12,37),tuple(bytes.fromhex(P['k']))+(255,))
    face = blank()
    head = read(PROJECT/'Items/Armors/新版身体/Elaina2head.png').crop((0,0,40,56))
    keep = {'fee9dd','ecbca9','d59e89','2d2934','b86969','9296fd','575aad','f7f7f2'}
    for y in range(18,24):
        for x in range(17,27):
            px = head.getpixel((x,y)); hexcolor = bytes(px[:3]).hex()
            if px[3] and hexcolor in keep:
                if hexcolor == '9296fd': px = tuple(bytes.fromhex(P['T']))+(255,)
                if hexcolor == '575aad': px = tuple(bytes.fromhex(P['t']))+(255,)
                face.putpixel((x,y),px)
    # 额头补在刘海背后，不改变眼线、眼白和下巴。
    for xy in ((21,18),(22,18),(21,19),(22,19),(21,20)):
        face.putpixel(xy, tuple(bytes.fromhex(P['F']))+(255,))
    hair = ink([
        (10,17,'mmmmmmmm'),(11,15,'mgggggggggm'),
        (12,14,'mghhhhhhhggmm'),(13,13,'mghhhhhhhggggm'),
        (14,13,'ghhhhhhhgggggm'),(15,12,'mghhhhhggggggggm'),
        (16,12,'mggggmgggmgggggm'),(17,12,'mggggmgggmggmggm'),
        (18,12,'sggggs...s..sggm'),(19,12,'sggggm......mggm'),
        (20,12,'smgggm......mggm'),(21,12,'smggm........ggm'),
        (22,12,'smggm........gms'),(23,12,'smggm........gm'),
        (24,11,'smggm.........gms'),(25,12,'smsmg........ms'),
        (26,14,'s...........s'),
    ])
    # 刘海的四条分束止于眉眼之上，最深色只落在发根转折。
    hair.alpha_composite(ink([(17,18,'gg'),(18,18,'sm'),(17,22,'gg'),(18,23,'m')]))
    # 按已确认的脸部像素让开两眼，避免发梢吃掉远眼上眼线。
    for y in range(18,24):
        for x in range(17,27):
            if face.getpixel((x,y))[3]:
                hair.putpixel((x,y),(0,0,0,0))
    band = ink([
        (9,17,'WcWcWcW'),(10,15,'WcbbbbbbbWc'),
        (11,14,'Wb.........bW'),(12,13,'Wb...........bW'),
        (13,13,'b.............b'),(14,12,'Wb.............bW'),
    ])
    return [
        ('01 后发 · 颈后短卷发',back),('02 发饰 · 下垂兔耳',ears),
        ('03 远臂 · 泡袖袖口与手',far),('04 远腿 · 白长袜与黑鞋',legs[0]),
        ('05 近腿 · 白长袜与黑鞋',legs[1]),('06 衬衫 · 颈部与白衬衣',shirt),
        ('07 裙装 · 完整黑裙与白底边',skirt),('08 围裙 · 白色褶边围裙',apron),
        ('09 马甲 · 双排金扣与燕尾下摆',vest),('10 领饰 · 黑色蝴蝶结',bow),
        ('11 近臂 · 泡袖袖口与手',near),('12 头部 · 脸与青绿眼睛',face),
        ('13 头发 · 金色刘海与贴脸卷发',hair),('14 发饰 · 褶边发箍',band),
    ]

def write_ora(layers, merged):
    root = ET.Element('image', w='40', h='56', name='桐间纱路', version='0.0.3')
    stack = ET.SubElement(root,'stack')
    path = OUT/'桐间纱路.ora'
    with ZipFile(path,'w',ZIP_DEFLATED) as z:
        z.writestr('mimetype','image/openraster',compress_type=0)
        for i in reversed(range(len(layers))):
            name, im = layers[i]; src = f'data/layer{i:02}.png'
            ET.SubElement(stack,'layer',name=name,src=src,x='0',y='0',opacity='1.0',visibility='visible',**{'composite-op':'svg:src-over'})
            z.writestr(src,png(im))
        z.writestr('stack.xml',ET.tostring(root,encoding='utf-8',xml_declaration=True))
        z.writestr('mergedimage.png',png(merged))
        z.writestr('Thumbnails/thumbnail.png',png(merged.resize((160,224),NN)))
    with ZipFile(path) as z:
        nodes = ET.fromstring(z.read('stack.xml')).findall('stack/layer')[::-1]
        assert len(nodes) == len(layers)
        reread = []
        for node,(name,im) in zip(nodes,layers):
            stored = Image.open(BytesIO(z.read(node.get('src')))).convert('RGBA')
            assert node.get('name') == name and stored.tobytes() == im.tobytes()
            reread.append(stored)
        assert over(reread).tobytes() == merged.tobytes()
        assert Image.open(BytesIO(z.read('mergedimage.png'))).convert('RGBA').tobytes() == merged.tobytes()

def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)

def label(board,xy,text,size=18,fill='#35323D'):
    ImageDraw.Draw(board).text(xy,text,font=font(size),fill=fill)

def paste_sprite(board,im,xy,scale,bg='#BEC9C7'):
    tile = Image.new('RGBA',SIZE,bg)
    tile.alpha_composite(im)
    board.paste(tile.convert('RGB').resize((40*scale,56*scale),NN),xy)

def boards(layers, merged):
    refs = [
        ('伊蕾娜',read(BASE/'图解/伊蕾娜无帽站姿.png')),
        ('Saber',read(BASE/'图解/画师侧面鞋/画师空手站姿.png')),
        ('爱丽丝',read(BASE/'最终成品/天童爱丽丝/立绘/天童爱丽丝.png')),
        ('艾莉丝',read(BASE/'最终成品/艾莉丝（无斗篷）/立绘/艾莉丝.png')),
        ('纱路',merged),
    ]
    b = Image.new('RGB',(1060,570),'#F5F2EA')
    label(b,(24,16),'同脚底线 · 站姿与面部核对',25)
    for i,(name,im) in enumerate(refs):
        x=24+i*208
        paste_sprite(b,im,(x,72),4)
        label(b,(x,305),name)
        b.paste(im,(x+126,302),im)
        crop=im.crop((11,10,30,27))
        bg=Image.new('RGBA',crop.size,'#BEC9C7');bg.alpha_composite(crop)
        b.paste(bg.convert('RGB').resize((152,136),NN),(x,370))
    label(b,(24,531),'上：4× 与 1× 全身；下：同原点头脸 8×，保留领口。',17)
    b.save(OUT/'站姿与面部核对.png')
    sheet=Image.new('RGB',(1700,1040),'#F5F2EA')
    label(sheet,(24,18),'桐间纱路 · Fleur de Lapin 店员服',30)
    label(sheet,(24,64),'向右自然站姿 / 40 × 56 px / 新作',18)
    paste_sprite(sheet,merged,(24,111),8)
    label(sheet,(24,578),'8× 最近邻',18)
    sheet.paste(merged,(270,571),merged)
    label(sheet,(270,632),'1×',16)
    label(sheet,(374,108),'动画官网 · 完整造型参考',18)
    official=read(HERE/'参考/桐间纱路_动画官网.png')
    official.thumbnail((320,650),Image.Resampling.LANCZOS)
    sheet.paste(official,(370,150),official)
    label(sheet,(374,819),'来源：gochiusa.com/chara/syaro.html',13)
    label(sheet,(744,108),'独立图层 · 从后向前',22)
    short=['后发','下垂兔耳','远臂','远腿与鞋','近腿与鞋','白衬衫与颈部','完整黑裙','白围裙','双排扣马甲','领结','近臂','脸与眼睛','刘海与侧发','褶边发箍']
    for i,(name,im) in enumerate(layers):
        col=i%5; row=i//5; x=744+col*186; y=152+row*277
        paste_sprite(sheet,im,(x,y),4,bg='#DDD8CF')
        label(sheet,(x,y+231),f'{i+1:02} {short[i]}',15)
    label(sheet,(24,911),'短金发以整块明暗分开前后；白围裙、袖口与长袜分别用灰紫暗面收形。',18)
    label(sheet,(24,950),'所有图层同原点 40×56；官方人设仅用于展示，不进入透明成图或 ORA。',18)
    sheet.save(OUT/'桐间纱路分层图.png')
    preview=Image.new('RGB',(440,576),'#BEC9C7')
    paste_sprite(preview,merged,(20,8),10)
    preview.save(OUT/'桐间纱路_10倍预览.png')

def main():
    (OUT/'图层').mkdir(parents=True,exist_ok=True)
    layers=parts(); merged=over([im for _,im in layers])
    for name,im in layers:
        im.save(OUT/'图层'/f'{name}.png')
    merged.save(OUT/'桐间纱路.png')
    write_ora(layers,merged)
    stored=[read(p) for p in sorted((OUT/'图层').glob('*.png'))]
    assert len(stored)==len(layers) and over(stored).tobytes()==read(OUT/'桐间纱路.png').tobytes()
    assert all(im.size==SIZE for im in stored)
    assert {px[3] for px in merged.get_flattened_data()} == {0,255}
    assert merged.getbbox()[3] == 56
    assert merged.getpixel((20,24))[:3] == (184,105,105)
    assert merged.getpixel((21,24))[:3] == (184,105,105)
    source_head=read(PROJECT/'Items/Armors/新版身体/Elaina2head.png')
    eye_colors={(146,150,253),(87,90,173),(247,247,242),(45,41,52)}
    for y in range(19,22):
        for x in range(17,26):
            if source_head.getpixel((x,y))[:3] in eye_colors:
                assert merged.getpixel((x,y)) == layers[11][1].getpixel((x,y)),(x,y,'covered eye')
    for index,points in ((10,[(12,37),(12,38),(13,38),(12,39),(13,39)]),(2,[(28,38),(27,39),(28,39),(27,40),(28,40)])):
        assert all(layers[index][1].getpixel(xy)[:3] in ((254,233,221),(216,160,139)) for xy in points)
    boards(layers,merged)
    report={'canvas':[40,56],'layers':len(layers),'binary_alpha':True,'same_origin':True,'png_and_ora_rgba_equal':True,'floor_y':55,'eyes_uncovered':True,'palms_5_pixels_each':True,'colors':len(set(merged.get_flattened_data()))-1,'inputs':['official syaro_body.png','Elaina2head.png frame 00','Elaina2legs.png frame 00'],'excluded':'测试存档请勿参考'}
    (OUT/'checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':
    main()
