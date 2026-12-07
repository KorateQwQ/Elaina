"""Build the 40x56 no-hat, empty-handed run study; never writes to game assets."""
import json
from io import BytesIO
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_STORED
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ART = HERE.parent / '图解' / '天童爱丽丝'
SRC = HERE.parents[2] / 'Items/Armors/新版身体'
OUT = HERE / '成品'
MOTION = json.loads((HERE / 'motion.json').read_text(encoding='utf-8-sig'))
SIZE = tuple(MOTION['canvas'])
NN = Image.Resampling.NEAREST
ROWS = range(7, 20)


def blank(): return Image.new('RGBA', SIZE)


def overlay(layers):
    out = blank()
    for layer in layers: out.alpha_composite(layer)
    return out


def frame(sheet, row):
    assert sheet.width == SIZE[0] and 0 <= row < sheet.height // SIZE[1]
    return sheet.crop((0, row*56, 40, row*56+56))


def stack(images):
    out = Image.new('RGBA', (40, 56*len(images)))
    for i, image in enumerate(images): out.paste(image, (0, i*56))
    return out


def ramp(t, a, b): return max(0, min(1, (t-a)/(b-a)))


def warp(image, placement):
    """Place each native scanline once, with nearest-neighbour scaling. No spline blur."""
    out = blank()
    for y in range(56):
        x0, x1, yy = placement(y)
        strip = image.crop((0, y, 40, y+1)).resize((round(x1)-round(x0), 1), NN)
        out.paste(strip, (round(x0), round(yy)))
    return out


def shift(image, dx, dy):
    out = blank(); out.paste(image, (dx, dy)); return out


def load_standing():
    layers = {p.name.split()[0]: Image.open(p).convert('RGBA') for p in sorted((ART/'图层').glob('*.png'))}
    assert all(im.size == SIZE for im in layers.values())
    assert overlay(layers.values()).tobytes() == Image.open(ART/'天童爱丽丝.png').convert('RGBA').tobytes()
    return layers


def reference():
    names = ('Elaina_BackHand_Running','身体部分','Elaina_FrontHand_Running','Elaina2legs','Elaina2head')
    sheets = [Image.open(SRC/(n+'.png')).convert('RGBA') for n in names]
    return [[frame(im, r-7 if k in (0,2) else r) for k, im in enumerate(sheets)] for r in ROWS]


def chain(draw, pts, color, width):
    draw.line([tuple(p) for p in pts], fill=color, width=width, joint='curve')


def mannequin(p, bob):
    im = blank(); d = ImageDraw.Draw(im)
    for k in ('farLeg','farArm'):
        chain(d,p[k], '#536783', 3)
    d.polygon([(18,25+bob),(26,24+bob),(25,30+bob),(24,38+bob),(17,38+bob),(19,30+bob)],fill='#91a5a9')
    chain(d,p['nearLeg'],'#9bc9c1',3); chain(d,p['nearArm'],'#e2a479',3)
    d.ellipse((17,12+bob,29,25+bob),fill='#c5d6cd');d.point((28,19+bob),fill='#485771')
    for name in ('farLeg','farArm','nearLeg','nearArm'):
        for x,y in p[name][1:3]: d.point((x,y),fill='#fdf1c9')
    return im


def shoe(d, anchor, lifted, near):
    # Authored shoe silhouettes; the last nonempty row is the sole, not a crop origin.
    pattern = (['.SSS..','sWWI..','sIaWW.','.sIaWL','..ssLL'] if lifted else
               ['.SSS...','sWWI...','sIaWIL.','sIIaWWL','.ssLLLL'])
    colors = dict(S='#566174',s='#41495b',W='#f6f6f7',I='#d1d7e1',a='#929bad',L='#afb9c9')
    if not near: colors.update(W='#e6e9f1',I='#afb9c9',L='#929bad')
    x,y = anchor
    for j,row in enumerate(pattern):
        for i,k in enumerate(row):
            if k!='.': d.point((x-2+i,y-4+j),fill=colors[k])


def leg(pts, near):
    im = blank(); d = ImageDraw.Draw(im); hip,knee,ankle,sole = pts
    chain(d,[hip,knee,ankle], '#daa38f', 4)
    chain(d,[hip,knee,ankle], '#ffeadf' if near else '#efc4b2', 2)
    # Short socks leave skin visible above the collar; independent of the skirt hem.
    start = tuple(round(a*.33+b*.67) for a,b in zip(knee,ankle))
    chain(d,[start,ankle,sole], '#929bad', 4); chain(d,[start,ankle,sole], '#d1d7e1', 2)
    shoe(d,sole,sole[1] < 54,near); return im


def sleeve(pts, near):
    im = blank(); d = ImageDraw.Draw(im); s,e,w,h = pts
    chain(d,[w,h], '#daa38f',3); chain(d,[w,h],'#ffeadf' if near else '#efc4b2',2)
    chain(d,[s,e,w], '#929bad',5); chain(d,[s,e,w], '#e6e9f1' if near else '#d1d7e1',3)
    chain(d,[s,tuple(round(a*.65+b*.35) for a,b in zip(s,e))], '#afb9c9',2)
    # Dark uniform cuff cut perpendicular to the forearm, not a dark outline around the hand.
    dx,dy = (w[0]-e[0],w[1]-e[1]); extent=max(abs(dx),abs(dy),1)
    nx,ny = round(-1.5*dy/extent), round(1.5*dx/extent)
    d.line([(w[0]-nx,w[1]-ny),(w[0]+nx,w[1]+ny)], fill='#36547d',width=2)
    return im


def alice(p, bob, stand):
    lag = p['hairLag']
    # Root remains at skull; only the loose length is swept behind the neck.
    # Inverse vertical sampling lifts/compresses ends without dropping opaque scanlines.
    hair=blank()
    for y in range(10,55):
        t=ramp(y,14,48); sy=round(y-bob + (4 + lag*.85)*t*t)
        if not 0<=sy<56: continue
        start=round(3-(7+lag)*t); width=round(40-3*t)
        strip=stand['02'].crop((0,sy,40,sy+1)).resize((width,1),NN)
        # Taper the very back edge inside the cell rather than clipping a flat vertical wall.
        start=max(start, 1-(strip.getbbox() or (0,))[0]);hair.paste(strip,(start,y))
    # An independently inked loose lock: the bowed arc opens a slit of background
    # between the flying tip and the heavier curtain. Its root follows the head.
    lock=blank(); d=ImageDraw.Draw(lock); h=lag+bob
    d.polygon([(14,25+bob),(11,34+bob),(8,39+h),(5,42+h),(1,43+h),
               (3,45+h),(7,44+h),(10,41+h),(14,33+bob)],fill='#242735')
    chain(d,[(12,31+bob),(9,38+h),(6,42+h),(3,43+h)],'#41495b',2)
    d.line([(6,42+h),(4,43+h)],fill='#566174'); lock.alpha_composite(hair); hair=lock
    def cloth(key, trail):
        def place(y):
            t=ramp(y,24,44); dx=3-3*t-trail*t*t
            return dx, dx+40+t*trail*.55, y+bob
        return warp(stand[key],place)
    return {'01-halo':shift(stand['01'],3,bob),'02-hair':hair,
            '03-far-arm':sleeve(p['farArm'],False),'04-far-leg':leg(p['farLeg'],False),
            '05-near-leg':leg(p['nearLeg'],True),'06-shirt-skirt':cloth('06',1),
            '07-coat':cloth('07',2+lag*.45),'08-tie':cloth('08',3),
            '09-side-lock':shift(stand['02a'],3,bob),'10-face':shift(stand['09'],3,bob),
            '11-headband':shift(stand['09a'],3,bob),'12-near-arm':sleeve(p['nearArm'],True)}


def board(groups, names, title, filename, scale=2):
    left, top, cell, height = 126,53,42*scale,59*scale
    b=Image.new('RGB',(left+cell*13+12,top+height*len(groups)+10),'#222936'); d=ImageDraw.Draw(b)
    d.text((12,10),title,fill='#dce6ef',font=ImageFont.load_default(size=17))
    for i,r in enumerate(ROWS):
        x=left+i*cell;d.text((x+cell//2-6,32),f'{r:02}',fill='#b9cec9')
        for j,g in enumerate(groups):
            y=top+j*height; bg='#828999' if i%2==0 else '#89919f';d.rectangle((x,y,x+40*scale-1,y+56*scale-1),fill=bg)
            im=g[i].resize((40*scale,56*scale),NN); b.paste(im,(x,y),im)
    for i,n in enumerate(names): d.text((12,top+i*height+height//2-5),n,fill='#e8e5dd')
    b.save(OUT/filename)


def animate(groups, filename):
    cards=[]
    for frames in zip(*groups):
        card=Image.new('RGB',(46*len(groups),58),'#858e9e'); d=ImageDraw.Draw(card)
        d.line((0,56,card.width,56),fill='#aeb8c2')
        for i,f in enumerate(frames): card.paste(f,(3+i*46,0),f)
        cards.append(card.resize((card.width*4,card.height*4),NN))
    cards[0].save(OUT/filename,save_all=True,append_images=cards[1:],duration=100,loop=0,disposal=2,optimize=False)


def save_ora(strips, sheet):
    # ORA stores XML layers front to back; the stand-alone numbered PNGs sort back to front.
    root=ET.Element('image', w=str(sheet.width), h=str(sheet.height), version='0.0.3',name='天童爱丽丝 · 跑步帧条')
    stack_node=ET.SubElement(root,'stack'); path=OUT/'爱丽丝跑步.ora'
    with ZipFile(path,'w',compression=ZIP_STORED) as z:
        z.writestr('mimetype','image/openraster')
        for file in reversed(strips):
            src='data/'+file.name; z.write(file,src)
            ET.SubElement(stack_node,'layer',name=file.stem,src=src,x='0',y='0',opacity='1.0',visibility='visible',**{'composite-op':'svg:src-over'})
        z.writestr('stack.xml',ET.tostring(root,encoding='utf-8',xml_declaration=True))
        z.write(OUT/'爱丽丝跑步.png','mergedimage.png')
        thumb=sheet.copy(); thumb.thumbnail((256,256),NN); buf=BytesIO(); thumb.save(buf,'PNG'); z.writestr('Thumbnails/thumbnail.png',buf.getvalue())
    with ZipFile(path) as z:
        doc=ET.fromstring(z.read('stack.xml')); names=[n.attrib['src'] for n in reversed(doc.findall('stack/layer'))]
        assert len(names)==len(strips)
        for name,file in zip(names,strips): assert z.read(name)==file.read_bytes()
        assert Image.open(BytesIO(z.read('mergedimage.png'))).tobytes()==sheet.tobytes()


def check_landmarks(p, src, row):
    skins = {'fee9dd','ecbca9','d8a08b'}
    for key, layer in [('farLeg',3), ('nearLeg',3), ('farArm',0), ('nearArm',2)]:
        x,y = p[key][-1]; c = src[layer].getpixel((x,y))
        if key == 'farArm' and row in (13,19):
            # Original far sleeve is partial. A complete hand here is a reconstruction.
            assert all(bytes(color[:3]).hex() not in skins for _, color in src[layer].getcolors() if color[3])
        else:
            assert c[3] and ('Leg' in key or bytes(c[:3]).hex() in skins), (row,key,x,y)


def main():
    (OUT/'爱丽丝分层').mkdir(parents=True,exist_ok=True)
    ref=reference(); elaina=[overlay(layers) for layers in ref]; stand=load_standing()
    assert len(MOTION['order']) == len(ROWS)
    rigs=[]; dressed=[]; parts=[]
    for row, key, src in zip(ROWS,MOTION['order'],ref):
        p=MOTION['poses'][key]; bob=src[-1].getbbox()[1]-7
        check_landmarks(p,src,row)
        rigs.append(mannequin(p,bob)); part=alice(p,bob,stand); parts.append(part)
        a=overlay(part.values()); dressed.append(a)
        assert a.getbbox()[3] == src[3].getbbox()[3], f'ground drift: {row}'
    for key in parts[0]: stack([p[key] for p in parts]).save(OUT/'爱丽丝分层'/f'{key}.png')
    stack(dressed).save(OUT/'爱丽丝跑步.png'); stack(rigs).save(OUT/'动作素体.png')
    board([elaina,rigs,dressed],['ELAINA / source','RIG / inferred','ARIS / uniform'],'RUN STUDY    /    right-facing, empty hands    /    40 x 56','逐帧对照.png')
    board(list(zip(*ref)),['Far sleeve','Body and hair','Near sleeve','Legs','Head'],'SOURCE PLATES    /    native atlas rows','伊蕾娜拆层.png')
    animate([elaina,rigs,dressed],'跑步对照.gif'); animate([dressed],'爱丽丝跑步.gif')
    strips=sorted((OUT/'爱丽丝分层').glob('*.png'))
    assert len(strips)==len(parts[0]); save_ora(strips,stack(dressed))
    strips=[Image.open(path).convert('RGBA') for path in strips]
    saved=Image.open(OUT/'爱丽丝跑步.png').convert('RGBA')
    for i in range(len(ROWS)):
        assert overlay([frame(s,i) for s in strips]).tobytes()==frame(saved,i).tobytes()
    assert Image.open(OUT/'跑步对照.gif').n_frames == len(ROWS)
    print('13 source rows; sole alignment, layered RGBA reconstruction and GIF frame count OK')


if __name__ == '__main__': main()
