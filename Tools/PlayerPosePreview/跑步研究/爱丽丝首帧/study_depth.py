"""Whole-hairstyle value study, alongside (never over) the hand-edited first frame."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import xml.etree.ElementTree as ET
from PIL import Image,ImageDraw,ImageFont
from build import HERE,SRC,OUT,native,slot,over,points,blank,NN,png
from study_hair import material,REAR,FRONT

DEST=HERE/'用色研究'/'整头前后分色'

def rgba(c):return bytes.fromhex(c+'ff')

def colours(im,regions):
    out=im.copy();d=ImageDraw.Draw(out)
    for c,pts in regions:d.polygon(pts,fill='#'+c)
    transparent=blank();transparent.paste(out,mask=im.getchannel('A'));return transparent

def study():
    DEST.mkdir(exist_ok=True,parents=True)
    paths=sorted((OUT/'图层').glob('*.png'));layers=[native(p) for p in paths];base=over(*layers)
    back=layers[1];assert back.tobytes()==native(HERE/'手绘原稿/02 后发.png').tobytes()
    field=Image.new('RGBA',back.size,'#303442')
    # Rear curtain recedes behind the legs. A nearer, turned lock crosses its
    # left side before curling back. Give that lock a face, not a rim light.
    regions=[('242735',[(22,15),(29,15),(28,50),(20,51),(20,43),(21,33)]),
             ('41495b',[(17,20),(19,20),(19,29),(18,33),(15,36),(11,38),(7,40),(5,42),(4,45),(5,47),(7,50),(5,48),(3,47),(2,45),(2,41),(5,38),(10,36),(14,33),(16,30)]),
             ('242735',[(11,40),(15,38),(19,34),(18,38),(15,41),(14,44),(15,48),(14,50),(11,47),(10,44)])]
    newback=colours(field,regions);newback.putalpha(back.getchannel('A'));newback=over(newback)
    # Local silhouette cleanup on the working frame only, not the artist master.
    trim={(14,26),(14,27)}
    assert all(min(x for x in range(40) if newback.getpixel((x,y))[3])==edge for y,edge in ((25,15),(26,14),(27,14),(28,15)))
    for xy in trim:newback.putpixel(xy,(0,0,0,0))
    # Keep brow/eyelid, eyes, skin and accessory untouched. Change only the
    # existing midtone of the hair; the light region is one connected plane.
    face=layers[10];nf=face.copy();front_mask=blank();dr=ImageDraw.Draw(front_mask)
    dr.polygon([(18,11),(27,11),(30,14),(30,17),(28,18),(28,20),(26,18),(25,20),(24,22),(22,18),(20,17),(19,21),(18,22),(17,18),(17,15)],fill='#ffffff')
    for pt in points(front_mask):
        if bytes(face.getpixel(pt))==rgba('41495b'):nf.putpixel(pt,tuple(rgba('566174')))
    layers[1]=newback;layers[10]=nf;full=over(*layers);head=slot(SRC/'Elaina2head.png',7);body=slot(SRC/'身体部分.png',7);legs=slot(SRC/'Elaina2legs.png',7)
    ref=over(slot(SRC/'身体部分_Orig.png',7),legs,head); hair0=over(material(body,REAR),material(head,FRONT))
    # Isolate all hair incl. face-adjacent strands, not skin, band or eyes. Shared
    # brow colours are excluded by using hair-only tones in this explanatory view.
    def isolated(back,face):return over(back,material(layers[9],{'41495b','303442','242735','566174','758696'}),material(face,{'41495b','566174','758696','242735','303442'}))
    groups=[('伊蕾娜 · 第 7 行',hair0,ref),('爱丽丝 · 调整前',isolated(back,face),base),('爱丽丝 · 前后分色',isolated(newback,nf),full)]
    board=Image.new('RGB',(639,494),'#28303f');d=ImageDraw.Draw(board)
    for j,(label,h,s) in enumerate(groups):
        x=48+195*j;d.text((x,8),label,font=ImageFont.truetype('msyh.ttc',17),fill='#e8ecf1')
        for k,img in enumerate((h,s)):
            y=41+226*k;thumb=img.resize((160,224),NN);d.rectangle((x,y,x+159,y+223),fill='#999ba6');board.paste(thumb,(x,y),thumb)
    assert points(newback)==points(back)-trim and nf.getchannel('A').tobytes()==face.getchannel('A').tobytes()
    assert all(face.getpixel(p)==nf.getpixel(p) for p in points(face) if bytes(face.getpixel(p))!=rgba('41495b'))
    board.save(DEST/'前后发对照.png'); full.save(DEST/'天童爱丽丝_首帧.png');
    # Use the known-good ORA metadata and replace only the two studied layers.
    with ZipFile(OUT/'天童爱丽丝_跑步首帧.ora') as z, ZipFile(DEST/'天童爱丽丝_首帧.ora','w') as result:
        nodes=ET.fromstring(z.read('stack.xml')).findall('stack/layer')[::-1];assert len(nodes)==len(layers)
        replace={nodes[1].get('src'):png(newback),nodes[10].get('src'):png(nf),'mergedimage.png':png(full),'Thumbnails/thumbnail.png':png(full)}
        for info in z.infolist():result.writestr(info,replace.get(info.filename,z.read(info)))
    with ZipFile(DEST/'天童爱丽丝_首帧.ora') as z:
        actual=[Image.open(BytesIO(z.read(n.get('src')))).convert('RGBA') for n in nodes];assert over(*actual).tobytes()==full.tobytes()
    print('Whole-head study: 2 colour layers changed, two-pixel outer edge cleanup; artist source untouched.')

if __name__=='__main__':study()
