"""Reconstruct isolated arm plates from native pixels; write only to this study's output."""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
import csv
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ART = HERE.parents[3] / 'Items/Armors/新版身体'
OUT = HERE / '输出'
SIZE = (40, 56)
FRAMES = range(7, 20)
HIDDEN_FAR_HAND = {13, 19}
NN = Image.Resampling.NEAREST
PALETTE = dict(A='#2d2934', B='#3e3847', C='#4e4659', e='#b0a5b3')
SKIN = {bytes.fromhex(c) for c in ('d8a08b','ecbca9','fee9dd')}


def require(ok, message):
    if not ok: raise ValueError(message)


def blank(): return Image.new('RGBA', SIZE)


def frame(sheet, row): return sheet.crop((0, row*56, 40, (row+1)*56))


def stack(images):
    out = Image.new('RGBA', (40, len(images)*56))
    for i, im in enumerate(images): out.paste(im, (0, i*56))
    return out


def over(*layers):
    out = blank()
    for layer in layers: out.alpha_composite(layer)
    return out


def pixels(im):
    return {(x,y): im.getpixel((x,y)) for y in range(56) for x in range(40) if im.getpixel((x,y))[3]}


def same(a,b): return pixels(a)==pixels(b)


def components(coords):
    remaining=set(coords); count=0
    while remaining:
        todo=[remaining.pop()]; count+=1
        while todo:
            x,y=todo.pop()
            for v in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if v in remaining: remaining.remove(v); todo.append(v)
    return count


# Local ink strokes. Coordinates are native (x right, y down).
# Only transparent pixels may be inked. The four ambiguous edge pixels in the
# backward-swinging near sleeve are separated, not destroyed or silently repainted.
FAR_BRIDGE = [(24,31,'A'),(24,32,'AB'),(24,33,'ABC'),(23,34,'ABBC'),(23,35,'A'),(26,35,'e')]
FAR_THIN = [(25,32,'A'),(25,33,'A'),(25,34,'A')]
NEAR_SWING = [(18,27,'A'),(20,27,'B'),(17,28,'A'),(16,29,'AB'),(17,31,'C')]
NEAR_CROOK = [(17,32,'BCCC')]
SEPARATE = [(21,30),(20,31),(21,31),(20,32)]


def ink(im, strokes):
    d=ImageDraw.Draw(im)
    for x,y,row in strokes:
        for k,letter in enumerate(row):
            at=x+k,y; require(im.getpixel(at)[3]==0, f'stroke crosses source ink at {at}')
            d.point(at, fill=PALETTE[letter])


def repair(r, near, far):
    n,b=near.copy(),far.copy()
    if r in (7,8,14): ink(b,FAR_BRIDGE)
    if r in (9,15): ink(b,FAR_THIN)
    if r in (11,17):
        for at in SEPARATE:
            require(n.getpixel(at)==(45,41,52,255),'ambiguous edge/source changed')
            n.putpixel(at,(0,0,0,0))
        ink(n,NEAR_SWING)
    if r in (13,19):
        ink(n,NEAR_CROOK)
        # Far hand is behind the torso in this pose. Keep only the original upper sleeve.
    return n,b


def delta(old,new):
    a,b=pixels(old),pixels(new); plus=blank(); minus=blank()
    for at in a.keys() & b.keys(): require(a[at]==b[at],'recolored source pixel')
    for at in b.keys()-a.keys(): plus.putpixel(at,b[at])
    for at in a.keys()-b.keys(): minus.putpixel(at,a[at])
    return plus,minus


def restore_clothed(r, before, after, body, above, near_add, near_removed):
    # Explicit front-facing collar/coat priority for newly exposed underdrawing.
    # A corrected far arm must never pop out of Elaina's original silhouette.
    # Only the two documented cases are allowed, not an arbitrary image diff overlay.
    patch=blank(); a,b=pixels(before),pixels(after)
    for xy in a.keys() | b.keys():
        if a.get(xy)==b.get(xy): continue
        require(not above.getpixel(xy)[3], (r,xy,'already occluded'))
        if near_removed.getpixel(xy)[3]: color=near_removed.getpixel(xy)
        else:
            require(near_add.getpixel(xy)[3] and body.getpixel(xy)[3],(r,xy,'unexpected visible change'))
            color=body.getpixel(xy)
        require(color==a.get(xy),(r,xy,'not original surface color')); patch.putpixel(xy,color)
    return patch


def label(d,xy,text,fill='#e9eded',size=16):
    d.text(xy,text,font=ImageFont.truetype('msyh.ttc',size),fill=fill)


def tile(board,im,x,y,box,scale):
    thumb=im.crop(box); w,h=thumb.size; w*=scale; h*=scale
    ImageDraw.Draw(board).rectangle((x,y,x+w-1,y+h-1),fill='#999ba4'); thumb=thumb.resize((w,h),NN); board.paste(thumb,(x,y),thumb)


def highlight(old,new):
    mark=blank(); plus,minus=delta(old,new)
    for at in pixels(old): mark.putpixel(at,(79,82,98,255))
    for at in pixels(plus): mark.putpixel(at,(113,226,198,255))
    for at in pixels(minus): mark.putpixel(at,(255,146,116,255))
    return mark


def review(records):
    samples=[(7,'far','07 · 远臂 / 跨断口'),(9,'far','09 · 远臂 / 袖管'),(11,'near','11 · 近臂 / 叉形'),(13,'near','13 · 近臂 / 肘折'),(13,'far','13 · 远手 / 遮挡不画')]
    box=(10,21,34,42); scale=7; left=95; cell=183; pitch=155
    b=Image.new('RGB',(left+cell*len(samples),95+pitch*3),'#28303f'); d=ImageDraw.Draw(b)
    label(d,(15,10),'伊蕾娜 · 跑步原画的手臂预处理',size=22); label(d,(15,44),'同一原点、同一倍率。薄荷色：本次补笔；珊瑚色：从手臂分离，保留在原貌资料中。',size=15)
    for j,title in enumerate(('原手臂','去遮挡稿','改动位置')): label(d,(14,95+j*pitch+57),title)
    for i,(r,side,title) in enumerate(samples):
        x=left+i*cell; label(d,(x,71),title,size=14); rec=records[r-7]; a,c=rec['raw_'+side],rec[side]
        for j,im in enumerate((a,c,highlight(a,c))): tile(b,im,x,95+j*pitch,box,scale)
    b.save(OUT/'重点断口对照.png')
    # All slots, in order (including 19 -> 07 on repeat), not a strip of only the repaired poses.
    b=Image.new('RGB',(114+13*77,58+4*70),'#28303f');d=ImageDraw.Draw(b)
    for i,rec in enumerate(records):
        x=114+i*77;label(d,(x+22,30),f'{i+7:02}',size=14)
        for j,k in enumerate(('raw_near','near','raw_far','far')):tile(b,rec[k],x,58+j*70,box,3)
    label(d,(10,6),'全周期 · 单独看每一条手臂',size=19)
    for j,title in enumerate(('近臂 · 原','近臂 · 补后','远臂 · 原','远臂 · 补后')): label(d,(12,79+j*70),title)
    b.save(OUT/'双臂全周期.png')
    cards=[]
    for i,rec in enumerate(records):
        b=Image.new('RGB',(470,250),'#28303f'); d=ImageDraw.Draw(b); label(d,(9,4),f'跑步原画 / {i+7:02}     关闭头发、衣领与躯干遮挡',size=16)
        for j,(k,title) in enumerate((('ref','原衣'),('far','远臂'),('near','近臂'),('bare_arms','双臂'))):
            x=9+j*115;label(d,(x+17,35),title);tile(b,rec[k],x,63, (4,0,39,56),3)
        cards.append(b)
    cards[0].save(OUT/'去遮挡循环.gif',save_all=True,append_images=cards[1:],duration=120,loop=0,disposal=2,optimize=False)


def ora(records):
    # Top-to-bottom order for editors. Switch off all but the two arm layers to audit the motion.
    layers=[('head','头发与面部'),('legs','双腿'),('cover','原衣优先与分离边线'),('near','近臂（补全）'),('body','身体、大衣与后发'),('far','远臂（补全）')]
    root=ET.Element('image',w='40',h='728',version='0.0.3',name='伊蕾娜跑步 · 补全手臂'); group=ET.SubElement(root,'stack')
    path=OUT/'伊蕾娜跑步_可关遮挡.ora'
    with ZipFile(path,'w') as z:
        z.writestr('mimetype','image/openraster')
        def put(name,image):
            buf=BytesIO();image.save(buf,'PNG');z.writestr(name,buf.getvalue())
        for k,title in layers:
            name=f'data/{k}.png';ET.SubElement(group,'layer',src=name,name=title,x='0',y='0',visibility='visible',opacity='1.0',**{'composite-op':'svg:src-over'});put(name,stack([rec[k] for rec in records]))
        z.writestr('stack.xml',ET.tostring(root,encoding='utf-8',xml_declaration=True)); merged=stack([rec['ref'] for rec in records]);put('mergedimage.png',merged)
        merged.thumbnail((256,256),NN);put('Thumbnails/thumbnail.png',merged)
    with ZipFile(path) as z:
        plates=[Image.open(BytesIO(z.read(n.attrib['src']))).convert('RGBA') for n in reversed(ET.fromstring(z.read('stack.xml')).findall('stack/layer'))]
        for i,rec in enumerate(records): require(same(over(*(frame(p,i) for p in plates)),rec['ref']), (i+7,'ORA reassembly drift'))


def check_duplicate_frames(records):
    groups = ((7,), (8,), (9,15), (10,16), (11,17), (12,18), (13,19), (14,))
    for keys in (('raw_far','body','raw_near','legs','head'), ('ref',)):
        found = {}
        for row, rec in zip(FRAMES,records,strict=True):
            signature = tuple(rec[k].tobytes() for k in keys)
            found.setdefault(signature,[]).append(row)
        require(tuple(map(tuple,found.values())) == groups, ('source repeat groups changed',keys))
    for group in groups:
        for k in ('near','far'):
            require(len({records[row-7][k].tobytes() for row in group}) == 1, ('repair differs across duplicate slots',group,k))


def main():
    OUT.mkdir(exist_ok=True)
    names=dict(raw_near='Elaina_FrontHand_Running',raw_far='Elaina_BackHand_Running',body='身体部分',legs='Elaina2legs',head='Elaina2head',old_body='身体部分_Orig')
    paths={k:ART/(n+'.png') for k,n in names.items()}; hashes={p:sha256(p.read_bytes()).digest() for p in paths.values()}
    sheets={k:Image.open(p).convert('RGBA') for k,p in paths.items()}; records=[]; rows=[]
    for r in FRAMES:
        rec={k:frame(sheet,r-7 if k.startswith('raw_') else r) for k,sheet in sheets.items()}
        n,b,body,legs,head=(rec[k] for k in ('raw_near','raw_far','body','legs','head')); old=rec['old_body']
        for arm,prefix in ((n,'paobuyoushou'),(b,'paobuzuoshou')):
            require(same(arm,Image.open(ART/'paobu'/f'{prefix}{r-6}.png').convert('RGBA')),(r,'split source mismatch'))
        require(same(over(b,body,n),old),(r,'legacy color reference differs'))
        cn,cb=repair(r,n,b); np,nm=delta(n,cn); bp,bm=delta(b,cb)
        require(not pixels(bm) and set(pixels(nm))==(set(SEPARATE) if r in (11,17) else set()),(r,'unexpected removed pixels'))
        for side, im, clean in (('near',n,cn),('far',b,cb)):
            raw, corrected=pixels(im),pixels(clean); hands={p:c for p,c in raw.items() if bytes(c[:3]) in SKIN}
            require(all(corrected.get(p)==c for p,c in hands.items()),(r,'original palm moved'))
            require(components(corrected)==1, (r,side,'disconnected sleeve'))
            if side=='far' and r in HIDDEN_FAR_HAND:
                require(clean.tobytes()==im.tobytes() and not hands, (r,'occluded hand must not be reconstructed'))
            else:
                require(bool(hands), (r,side,'unexpected missing palm'))
        ref=over(old,legs,head); above=over(legs,head); direct=over(cb,body,cn,legs,head)
        cover=restore_clothed(r,ref,direct,body,above,np,nm)
        require(same(over(cb,body,cn,cover,legs,head),ref),(r,'study composite differs from original'))
        rec.update(near=cn,far=cb,ref=ref,bare_arms=over(cb,cn),cover=cover)
        rows.append((r,len(pixels(np)),len(pixels(nm)),len(pixels(bp)),len(pixels(cover)),sum(bytes(c[:3]) in SKIN for c in pixels(cb).values())))
        records.append(rec)
    check_duplicate_frames(records)
    for k,title in (('near','近臂_补全'),('far','远臂_补全'),('cover','原衣优先与分离边线')):
        stack([rec[k] for rec in records]).save(OUT/(title+'.png'))
    with (OUT/'逐帧核对.tsv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(('原图行','近臂补笔','近臂分离','远臂补笔','原衣模式额外遮回','补后远掌肤色格数'));w.writerows(rows)
    ora(records); review(records)
    require(Image.open(OUT/'去遮挡循环.gif').n_frames==13,'GIF frame count')
    require(all(sha256(p.read_bytes()).digest()==h for p,h in hashes.items()),'source modified')
    print(*rows,sep='\n');print('13 rows / 26 isolated arms / layered ORA vs legacy source OK')


if __name__=='__main__': main()
