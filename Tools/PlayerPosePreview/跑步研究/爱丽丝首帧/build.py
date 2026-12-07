"""One hand-authored native pixel plate. No motion-rig input or writes to game assets."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
STAND=HERE.parents[1]/'图解/天童爱丽丝'
SRC=HERE.parents[3]/'Items/Armors/新版身体'
ARM=HERE.parent/'伊蕾娜手臂预处理/输出'
OUT=HERE/'输出'
SIZE=(40,56)
NN=Image.Resampling.NEAREST
COLORS=dict(o='242735',d='303442',h='41495b',m='566174',s='758696',g='90a8ac',
            b='36547d',u='517da1',t='348799',T='68b9c5',k='daa38f',K='efc4b2',F='ffeadf',
            c='929bad',a='afb9c9',i='d1d7e1',w='e6e9f1',W='f6f6f7',q='828c9c',
            X='3b3e49',Y='414550',Z='454954',P='252832',N='171a23',v='598f81',j='405f59',l='334e4c')
C={k:'#'+v for k,v in COLORS.items()}

def blank():return Image.new('RGBA',SIZE)
def native(p):return Image.open(p).convert('RGBA')
def slot(p,r):return native(p).crop((0,56*r,40,56*(r+1)))
def over(*images):
    out=blank()
    for im in images:out.alpha_composite(im)
    return out

def moved(im,x,y):
    out=blank();out.paste(im,(x,y));return out

def points(im):return {(x,y) for y in range(56) for x in range(40) if im.getpixel((x,y))[3]}
def row(im,y,x,pattern):
    d=ImageDraw.Draw(im)
    for i,k in enumerate(pattern):
        if k!='.':d.point((x+i,y),fill=C[k])

def rows(im,y,spec):
    for j,(x,pattern) in enumerate(spec):row(im,y+j,x,pattern)

def poly(im,k,*pts):ImageDraw.Draw(im).polygon(pts,fill=C[k])
def line(im,k,*pts):ImageDraw.Draw(im).line(pts,fill=C[k])

def solid(im,col):
    out=Image.new('RGBA',SIZE,col);out.putalpha(im.getchannel('A'));return out

def hair():
    # Artist-edited silhouette: never regenerate from the old scanlines, or
    # overwrite newer work in the exported editable PNG.
    source=HERE/'手绘原稿'/'02 后发.png'
    editable=OUT/'图层'/'02 后发.png'
    if editable.exists() and editable.read_bytes()!=source.read_bytes():
        raise ValueError('导出目录的后发有新的手改，请先同步到 手绘原稿/02 后发.png 再重建。')
    im=native(source)
    assert im.size==SIZE
    return im


def elaina_draft_body():
    # The dress and the robe share ink on the source plate. Infer the dress
    # under the coat, but keep the neck, waist and first exposed thigh rows.
    im=blank();d=ImageDraw.Draw(im)
    for y,(l,r) in enumerate([(23,24),(23,24),(20,27),(19,28),(19,28),(19,28),
                              (19,28),(20,28),(20,27),(20,27),(21,27)],23):
        d.line((l,y,r,y),fill='#9ba9ad')
    for y,(l,r) in enumerate([(21,26),(21,26),(20,27),(20,27),
                              (19,28),(18,29),(17,30),(17,30)],34):
        d.line((l,y,r,y),fill='#85979f')
    return im

def legs():
    back,front=blank(),blank()
    # Upper attachments under the skirt are inferred; the visible contours below are registered.
    poly(back,'k',(21,36),(24,36),(24,39),(22,42),(20,42),(19,40));poly(front,'k',(24,36),(27,36),(28,42),(26,42),(24,39))
    rows(back,42,[(20,'kkk'),(19,'KKkk'),(18,'KFFF'),(17,'KFFF'),(16,'kFFF'),(15,'dmmh'),(14,'dhdmh'),(13,'cihWc'),(12,'awWic'),(13,'iha'),(13,'awWi'),(14,'cc')]);
    rows(front,42,[(26,'kkk'),(26,'kkK'),(27,'KFF'),(27,'KFF'),(27,'KFF'),(28,'KF'),(28,'dhmd'),(28,'hddd'),(27,'ciih'),(28,'ihw'),(28,'awciw'),(28,'ciwWW'),(29,'ccc')]);
    return back,front

def arms():
    raw_near=slot(ARM/'近臂_补全.png',0);raw_far=slot(ARM/'远臂_补全.png',0)
    near,far=blank(),blank()
    # Read the native bent sleeve as twelve short rows, not a thick line between joints.
    rows(near,27,[(19,'b'),(18,'hbu'),(18,'cai'),(17,'aiwW'),(17,'aiWW'),(16,'aiWWi'),(16,'ciWWiu'),(16,'aiWwibh'),(17,'aiwWbukF'),(17,'caiubkFF'),(18,'caiu'),(19,'ca')]);
    shades={'2d2934':'c','3e3847':'a','4e4659':'i','978b9a':'h','b0a5b3':'b','c9c0cc':'u','ecbca9':'K'}
    for x,y in points(raw_far):
        hexcolor=bytes(raw_far.getpixel((x,y))[:3]).hex();k=shades[hexcolor] if y>27 else {'2d2934':'h','3e3847':'b','4e4659':'u'}[hexcolor];row(far,y,x,k)
    assert points(near)==points(raw_near) and points(far)==points(raw_far)
    return near,far,raw_near,raw_far

def shirt_and_skirt():
    im=blank();rows(im,23,[(23,'kk'),(23,'kK'),(20,'uiikKiwb'),(20,'iwWKKWWib'),(20,'iiwWWWWib'),(20,'aiiwWWWwi'),(20,'aiiwWWWWi'),(20,'aiiwWWWWi'),(20,'aiiwWWWwi'),(20,'aiiwWWWwi'),(20,'aaiwWWWwi'),(20,'aiwwWWWic')]);
    skirt=blank();rows(skirt,34,[(20,'XYYYYYYYX'),(19,'XYYPYYYZYX'),(19,'XYYYYZZZYX'),(18,'XXYPYYZZPYXX'),(18,'XXYPYYYZZYYX'),(17,'XXYPYYYZZYPYX'),(16,'lljjvvvvvjjjll'),(16,'NNPPPPPPPPPPNN')]);return im,skirt

def coat():
    im=blank()
    # The left panel opens behind the bent elbow, instead of continuing the white sleeve.
    poly(im,'q',(19,25),(22,25),(21,30),(19,35),(18,39),(15,43),(12,45),(10,45),(12,42),(14,38),(16,32));
    poly(im,'i',(19,26),(21,27),(19,33),(18,36),(17,40),(14,43),(11,44),(14,40),(15,36));
    poly(im,'w',(17,34),(18,33),(17,38),(16,41),(13,43),(15,39));line(im,'a',(16,39),(14,40));
    # Far-side panel is narrow. Its line hangs in front of the hip, not in front of the shoe.
    poly(im,'a',(27,25),(29,25),(29,30),(28,35),(29,39),(30,43),(29,44),(27,42),(26,38),(26,33));
    poly(im,'w',(28,27),(29,27),(28,32),(27,35),(28,39),(29,42),(28,41),(27,39),(27,32));
    line(im,'q',(27,36),(28,36));row(im,43,29,'i');
    poly(im,'d',(18,26),(19,24),(22,24),(24,26),(22,30),(21,28));
    line(im,'b',(19,25),(21,25),(23,27),(22,29));line(im,'u',(20,25),(22,26));
    poly(im,'d',(26,25),(28,24),(29,25),(28,28),(26,29));line(im,'b',(26,26),(28,25));return im

def tie():
    im=blank(); rows(im,27,[(24,'Tt'),(24,'t'),(24,'Tt'),(24,'Tt'),(23,'Tt'),(23,'Tt'),(22,'Tt'),(22,'t')]);return im

def png(im):
    buf=BytesIO();im.save(buf,format='PNG');return buf.getvalue()

def save_layers(parts,full):
    path=OUT/'天童爱丽丝_跑步首帧.ora';root=ET.Element('image',w='40',h='56',version='0.0.3',name='天童爱丽丝 · 跑步首帧');st=ET.SubElement(root,'stack');
    with ZipFile(path,'w') as z:
        z.writestr('mimetype','image/openraster')
        for i,(name,im) in enumerate(reversed(parts.items())):
            src=f'data/{i:02}.png';ET.SubElement(st,'layer',src=src,name=name,x='0',y='0',opacity='1.0',visibility='visible',**{'composite-op':'svg:src-over'});z.writestr(src,png(im))
        z.writestr('stack.xml',ET.tostring(root,encoding='utf-8',xml_declaration=True));z.writestr('mergedimage.png',png(full));z.writestr('Thumbnails/thumbnail.png',png(full))
    with ZipFile(path) as z:
        ns=ET.fromstring(z.read('stack.xml')).findall('stack/layer')[::-1]; restored=[]
        for node,(name,im) in zip(ns,parts.items(),strict=True):
            a=Image.open(BytesIO(z.read(node.attrib['src']))).convert('RGBA');assert name==node.attrib['name'] and a.tobytes()==im.tobytes();restored.append(a)
        assert over(*restored).tobytes()==full.tobytes()==Image.open(BytesIO(z.read('mergedimage.png'))).tobytes()

def board(frames):
    board=Image.new('RGB',(792,344),'#27303e');dr=ImageDraw.Draw(board)
    def text(x,y,s,size=15,color='#e5e9ee'):dr.text((x,y),s,font=ImageFont.truetype('msyh.ttc',size),fill=color)
    text(14,8,'天童爱丽丝   /   向右跑步 · 第 1 帧',21);text(524,15,'装备图第 07 行    ·    40 × 56 px')
    for i,(label,im) in enumerate(frames):
        x=14+193*i;y=50;dr.rectangle((x,y,x+178,y+227),fill='#999ba6');im4=im.resize((160,224),NN);board.paste(im4,(x+9,y+2),im4);text(x+4,286,label,16);board.paste(im,(x+139,279),im)
    board.save(OUT/'首帧对照.png')

def main():
    OUT.mkdir(exist_ok=True);stand={p.name.split()[0]:native(p) for p in (STAND/'图层').glob('*.png')}
    get=lambda n:slot(SRC/(n+'.png'),7)
    sourcelegs=get('Elaina2legs');sourcehead=get('Elaina2head');ref=over(get('身体部分_Orig'),sourcelegs,sourcehead)
    near,far,n0,f0=arms();left,right=legs();shirt,skirt=shirt_and_skirt();jacket=coat();neck=tie()
    face=moved(stand['09'],3,1);band=moved(stand['09a'],3,1);lock=moved(stand['02a'],3,1);halo=moved(stand['01'],3,1)
    parts={'01 方形光环':halo,'02 后发':hair(),'03 远袖与掌':far,'04 前跨腿与鞋':right,'05 后收腿与鞋':left,'06 衬衫':shirt,'07 百褶裙':skirt,'08 白外套与蓝领':jacket,'09 青领带':neck,'10 侧束与发饰':lock,'11 脸与前发':face,'12 发箍':band,'13 近袖与掌':near}
    full=over(*parts.values());under=over(far,right,left,shirt,skirt,neck,face,band,near)
    # Flat study shows what fixes the pose; omit the inferred hip attachments under the skirt.
    draft_body=elaina_draft_body()
    draft=over(solid(f0,'#616d86'),draft_body,solid(sourcelegs,'#d4c4ac'),solid(face,'#c9d2cd'),solid(n0,'#d98865'))
    def color_locs(im,colors):return {p for p in points(im) if bytes(im.getpixel(p)[:3]).hex() in colors}
    eyes=color_locs(sourcehead,{'9296fd','575aad'});assert color_locs(full,{'457a9b','81c5e3'})==eyes
    for pt in eyes:draft.putpixel(pt,(74,101,117,255))
    for pt in points(sourcelegs):
        if bytes(sourcelegs.getpixel(pt)[:3]).hex() not in {'d8a08b','ecbca9','f5d2c2','fee9dd'}:draft.putpixel(pt,(113,122,142,255))
    palm=color_locs(n0,{'d8a08b','fee9dd'});assert len(palm)==5 and color_locs(near,{'daa38f','ffeadf'})==palm and all(full.getpixel(p)==near.getpixel(p) for p in palm)
    # Tiny boot trim is real in the source image, but reads as a spur in a
    # flat-colour pose study. Smooth the study only; do not lower either sole.
    for pt in ((19,48),(16,52)):
        assert sourcelegs.getpixel(pt)[3];draft.putpixel(pt,(0,0,0,0))
    assert all(not draft.getpixel(pt)[3] for pt in ((30,39),(19,48),(16,52)))
    assert draft.getbbox()[3]==55
    for pt in palm:draft.putpixel(pt,(255,223,177,255))
    farpalm=color_locs(f0,{'ecbca9'});assert len(farpalm)==4 and all(over(*list(parts.values())[3:]).getpixel(p)[3] for p in farpalm)
    for limb,x0,x1,y in ((left,0,23,53),(right,23,40,54)):
        assert limb.getbbox()[3]-1==y
        assert {x for x in range(x0,x1) if limb.getpixel((x,y))[3]}=={x for x in range(x0,x1) if sourcelegs.getpixel((x,y))[3]}
    (OUT/'图层').mkdir(exist_ok=True)
    for key,im in parts.items():
        path=OUT/'图层'/(key+'.png')
        if key=='02 后发':
            if not path.exists():path.write_bytes((HERE/'手绘原稿'/'02 后发.png').read_bytes())
        else:im.save(path)
    assert over(*(native(p) for p in sorted((OUT/'图层').glob('*.png')))).tobytes()==full.tobytes()
    draft.save(OUT/'伊蕾娜动作底稿.png');full.save(OUT/'天童爱丽丝_跑步首帧.png');save_layers(parts,full)
    board([('伊蕾娜 · 原帧',ref),('动作底稿',draft),('爱丽丝 · 基础着装',under),('爱丽丝 · 完整首帧',full)])
    print('40x56 / 13 ORA layers / eyes, near and far hands, both soles OK')

if __name__=='__main__':main()
