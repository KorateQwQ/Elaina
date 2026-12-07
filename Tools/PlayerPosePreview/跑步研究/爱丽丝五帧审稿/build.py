"""Five right-facing review slots only. Native plates, no in-game assets written."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
STUDY=HERE.parent
MASTER=STUDY/'爱丽丝首帧/用色研究/整头前后分色'
ARM=STUDY/'伊蕾娜手臂预处理/输出'
SRC=HERE.parents[3]/'Items/Armors/新版身体'
OUT=HERE/'输出'
SIZE=(40,56); NN=Image.Resampling.NEAREST; ROWS=range(7,12)
COL=dict(S='343847',s='282b39',B='20222c',h='41495b',d='303442',m='566174',c='929bad',a='afb9c9',i='d1d7e1',w='e6e9f1',W='f6f6f7',b='36547d',u='517da1',k='daa38f',K='efc4b2',F='ffeadf')

def blank():return Image.new('RGBA',SIZE)
def over(layers):
    out=blank()
    for im in layers:out.alpha_composite(im)
    return out

def frame(path,i):
    with Image.open(path) as im:return im.convert('RGBA').crop((0,56*i,40,56*i+56))

def place(im,x,y):
    out=blank();out.paste(im,(x,y));return out

def pixels(im):return {(x,y) for x in range(40) for y in range(56) if im.getpixel((x,y))[3]}
def colours(im,cs):return {p for p in pixels(im) if bytes(im.getpixel(p)[:3]).hex() in cs}
def ink(y,lines):
    im=blank();d=ImageDraw.Draw(im)
    for j,(x,s) in enumerate(lines):
        for k,c in enumerate(s):
            if c!='.':d.point((x+k,y+j),fill='#'+COL[c])
    return im

def master():
    with ZipFile(MASTER/'天童爱丽丝_首帧.ora') as z:
        ns=ET.fromstring(z.read('stack.xml')).findall('stack/layer')[::-1]
        layers=[Image.open(BytesIO(z.read(n.get('src')))).convert('RGBA') for n in ns]
        assert len(layers)==13 and over(layers).tobytes()==Image.open(MASTER/'天童爱丽丝_首帧.png').convert('RGBA').tobytes()
        return layers,[n.get('name') for n in ns]

# Near sleeve: preserve each original pose, paint the jacket/cuff rather than the robe's folds.
NEAR={
8:(27,[(19,'b'),(18,'hbu'),(18,'cai'),(17,'aiwW'),(17,'aiWW'),(16,'aiWWi'),(16,'ciWWibu'),(16,'aiWwibhkFF'),(17,'caiibukFF'),(18,'caiu'),(19,'ca')]),
9:(27,[(19,'b'),(18,'hbu'),(18,'cai'),(17,'aiwW'),(16,'caiWW'),(16,'aiWW'),(15,'caiW'),(15,'aiwWi'),(15,'ciwWi'),(16,'aiwWi'),(16,'aiibu'),(16,'cibukk'),(17,'ca.FF')]),
10:(26,[(19,'b'),(18,'hbu'),(18,'cai'),(17,'aiwW'),(16,'caiWW'),(16,'aiWW'),(15,'aiwWi'),(14,'ciwWi'),(13,'caiWWi'),(14,'aiwWi'),(15,'ibu'),(15,'kbu'),(15,'Fk'),(15,'FF')]),
11:(26,[(19,'b'),(18,'hbu'),(16,'ccaiu'),(15,'caiwWi'),(14,'caiwWWi'),(14,'aiwWi'),(13,'aiwWi'),(13,'aiwWi'),(12,'ciwWi'),(12,'aiwWi'),(12,'cibu'),(13,'kbu'),(13,'Fk'),(13,'FF')])}

def arm_plates(r):
    nr=frame(ARM/'近臂_补全.png',r-7);fr=frame(ARM/'远臂_补全.png',r-7)
    near=ink(*NEAR[r]);assert pixels(near)==pixels(nr)
    assert colours(near,{'daa38f','ffeadf'})==colours(nr,{'d8a08b','fee9dd'})
    far=blank();d=ImageDraw.Draw(far)
    for x,y in pixels(fr):
        raw=bytes(fr.getpixel((x,y))[:3]).hex()
        lut={'2d2934':'c','3e3847':'a','4e4659':'i','978b9a':'h','b0a5b3':'b','c9c0cc':'u','a16687':'b','d8a08b':'k','ecbca9':'K','fee9dd':'F'}
        if y<=fr.getbbox()[1]+3:lut.update({'2d2934':'h','3e3847':'b','4e4659':'u'})
        d.point((x,y),fill='#'+COL[lut[raw]])
    assert colours(far,{'daa38f','efc4b2','ffeadf'})==colours(fr,{'d8a08b','ecbca9','fee9dd'})
    return far,near

# Elaina's leg atlas is the drawing, not a landmark guide. Every target pixel
# originates at the identical source coordinate. The two layer masks only
# partition the flattened plate; nothing is interpolated at an occlusion.
# Per scanline: which occupied x positions belong to the low (extended) foot.
LOW_START={7:[26]*13,8:[26,26,27,27,28,28,29,29,29,29,30,30,31,32],
           9:[(21,23),(22,24),(22,23),24,24,24,23,22,22,22,23,23,23,23],
           10:[25,26,25,25,25,25,25,23,22,23,{19,22},18,19,20,21],
           11:[(22,24),(22,24),23,23,24,24,25,25,25,25,26,26,27,28]}
# Ranges mark the retained width inside the boot opening. Outside these ranges
# remove only original leather. The separate row-09 boot tip exception is below.
SWING_CUFF={45:(18,20),46:(17,19),47:(16,18),48:(15,17),49:(14,16)}
EXT7={48:(28,29),49:(28,29),50:(28,30)}
EXT8={49:(29,31),50:(29,31),51:(30,32)}
def offset_rows(rows,dx,dy):return {y+dy:(l+dx,h+dx) for y,(l,h) in rows.items()}
CUFFS={7:(EXT7,SWING_CUFF),8:(EXT8,offset_rows(SWING_CUFF,1,0)),
       9:({48:(24,25),49:(24,25),50:(23,25),51:(23,25)},offset_rows(SWING_CUFF,3,-1)),
       10:({44:(25,26),45:(25,26),46:(24,25),47:(24,25),48:(23,24),49:(23,24),50:(22,23)},
           {43:(22,24),44:(21,23),45:(21,23),46:(20,22)}),
       11:(offset_rows(EXT8,-4,0),offset_rows(SWING_CUFF,4,0))}
SKIN={'c0826b':'bc897b','d8a08b':'daa38f','ecbca9':'efc4b2','f5d2c2':'f5d7c8','fee9dd':'ffeadf'}
# Native upper leather (two purples) and contrasting trim/sole (three pinks)
# receive separate ramps. No bottom-per-column outline or synthetic highlights.
SHADES=['2d2934','4e4659','804967','a16687','cb8eb1']
SHOE=dict(zip(SHADES,['a1aabc','edf0f3','20222c','303340','494d5c']))
SOCK=dict(zip(SHADES,['282b38','2e3140','353947','3c4050','444958']))

def leg_plates(r,trim=True):
    src=frame(SRC/'Elaina2legs.png',r);out=[blank(),blank()]; removed=set();top=src.getbbox()[1]
    for side in (0,1): # side 0 is the extended foot, regardless of layer order
        cuff=CUFFS[r][side];shoe={};plate=out[side]
        for x,y in pixels(src):
            v=LOW_START[r][y-top]
            if isinstance(v,set):extended=x in v
            elif isinstance(v,tuple):extended=v[0]<=x<=v[1]
            else:extended=x>=v
            if extended!=(side==0):continue
            c=bytes(src.getpixel((x,y))[:3]).hex()
            if c in SKIN:dest=SKIN[c]
            elif y in cuff:
                left,right=cuff[y]
                if trim and not left<=x<=right:removed.add((x,y));continue
                dest=SOCK[c]
            else:shoe[x,y]=c;continue
            plate.putpixel((x,y),tuple(bytes.fromhex(dest))+(255,))
        if trim and r==9 and side==0:
            # Hook above the toe of the boot; the low sneaker ends on the row below.
            assert shoe.pop((27,53))=='cb8eb1'
            removed.add((27,53))
        for (x,y),c in shoe.items():
            plate.putpixel((x,y),tuple(bytes.fromhex(SHOE[c]))+(255,))
    assert pixels(out[0]).isdisjoint(pixels(out[1]))
    assert pixels(over(out))==pixels(src)-removed
    assert bool(removed)==trim and all(bytes(src.getpixel(q)[:3]).hex() in SHADES for q in removed)
    assert colours(over(out),set(SKIN.values()))==colours(src,set(SKIN))
    return out[::-1] if r==11 else out

# Native displacement control points, interpolated from tip back to a stationary
# attachment. Roots follow the head; lower strands lag by a different amount per row.
def interpolate(y,pts):
    if y<=pts[0][0]:return pts[0][1]
    for (a,va),(b,vb) in zip(pts,pts[1:]):
        if y<=b:return va+(vb-va)*(y-a)/(b-a)
    return pts[-1][1]

def bend(im,anchors):
    # Inverse sample y: no transparent gaps when the hair stretches by one row.
    out=blank(); yy=[(sy+dy,sy) for sy,dx,dy in anchors]; xx=[(sy,dx) for sy,dx,dy in anchors]
    for y in range(56):
        if y<yy[0][0] or y>yy[-1][0]:continue
        sy=round(interpolate(y,yy));dx=round(interpolate(sy,xx));strip=im.crop((0,sy,40,sy+1));out.paste(strip,(dx,y))
    return out

# dx at waist, dx and dy at the trailing tips; each row is an art decision, not a phase formula.
DRAPE={8:(0,-1,0,0),9:(1,0,-1,1),10:(1,1,-1,1),11:(0,2,-1,0)}

def make(r,m):
    p=[im.copy() for im in m];p[3],p[4]=leg_plates(r)
    if r==7:return p
    head=frame(SRC/'Elaina2head.png',r);bob=head.getbbox()[1]-8
    waist,tip,tip_y,hem=DRAPE[r]; p[0]=place(m[0],0,bob);p[1]=bend(m[1],[(0,0,bob),(30,0,bob),(38,waist,bob),(47,tip,tip_y),(55,tip,tip_y)])
    p[2],p[12]=arm_plates(r)
    for i in [5,8,9,10,11]:p[i]=place(m[i],0,bob)
    for i in (6,7):p[i]=bend(m[i],[(0,0,bob),(32,0,bob),(39,0,bob),(45,hem,bob),(55,hem,bob)])
    return p

def png(im):buf=BytesIO();im.save(buf,format='PNG');return buf.getvalue()

def atlas(frames):
    out=Image.new('RGBA',(40,56*len(frames)))
    for i,im in enumerate(frames):out.paste(im,(0,i*56))
    return out

def ora(path,names,sheets,merged):
    root=ET.Element('image',w='40',h=str(merged.height),version='0.0.3');st=ET.SubElement(root,'stack')
    with ZipFile(path,'w') as z:
        z.writestr('mimetype','image/openraster')
        for i in reversed(range(len(names))):
            src=f'data/{i:02}.png';ET.SubElement(st,'layer',src=src,name=names[i],x='0',y='0',opacity='1.0',visibility='visible',**{'composite-op':'svg:src-over'});z.writestr(src,png(sheets[i]))
        z.writestr('stack.xml',ET.tostring(root,encoding='utf-8'));z.writestr('mergedimage.png',png(merged));thumb=merged.copy();thumb.thumbnail((256,256),NN);z.writestr('Thumbnails/thumbnail.png',png(thumb))
    with ZipFile(path) as z:
        out=Image.new('RGBA',merged.size);nodes=ET.fromstring(z.read('stack.xml')).findall('stack/layer')[::-1]
        for n in nodes:out.alpha_composite(Image.open(BytesIO(z.read(n.get('src')))).convert('RGBA'))
        assert out.tobytes()==merged.tobytes()

def card(im):
    b=Image.new('RGB',(46,58),'#999ba6'); b.paste(im,(3,0),im);ImageDraw.Draw(b).line((0,56,45,56),fill='#abb1bc');return b.resize((230,290),NN)

def previews(elaina,alice):
    board=Image.new('RGB',(794,433),'#27303e');d=ImageDraw.Draw(board)
    def text(x,y,s,size=16):d.text((x,y),s,font=ImageFont.truetype('msyh.ttc',size),fill='#e8edf0')
    text(14,9,'跑步审稿   /   原图第 07—11 行',22);text(555,14,'同原点 · 3× 最近邻')
    for j,r in enumerate(ROWS):
        x=101+j*137;text(x+42,48,f'{r:02}',16)
        for k,g in enumerate((elaina,alice)):
            y=76+k*178;d.rectangle((x,y,x+119,y+167),fill='#999ba6');im=g[j].resize((120,168),NN);board.paste(im,(x,y),im)
    text(13,145,'伊蕾娜');text(13,320,'爱丽丝');board.save(OUT/'五帧对照.png')
    cards=[card(im) for im in alice];cards[0].save(OUT/'爱丽丝五帧.gif',save_all=True,append_images=cards[1:],duration=[140,140,140,140,450],loop=0,disposal=2,optimize=False)
    with Image.open(OUT/'爱丽丝五帧.gif') as gif:
        assert gif.n_frames==5
        for i,c in enumerate(cards):gif.seek(i); assert gif.convert('RGB').tobytes()==c.tobytes()

def toe_review(records):
    review=Image.new('RGB',(456,250),'#27303e');d=ImageDraw.Draw(review);font=ImageFont.truetype('msyh.ttc',15)
    for i,(r,layer,cap_x) in enumerate(((7,3,32),(8,3,35),(11,4,31))):
        leg=records[r-7][layer];src=frame(SRC/'Elaina2legs.png',r)
        floor=leg.getbbox()[3]-1
        # Check the whole original toe face column, including its negative space.
        assert {y for x,y in pixels(leg) if x==cap_x}=={y for x,y in pixels(src) if x==cap_x}
        assert max(y for x,y in pixels(leg) if x==cap_x)<floor
        d.text((101+i*118,4),f'{r:02}',font=font,fill='#edf0f2')
        for j,im in enumerate((src,leg)):
            x,y=83+i*118,29+j*105;v=im.crop((cap_x-9,44,cap_x+3,56)).resize((96,96),NN)
            d.rectangle((x,y,x+95,y+95),fill='#999ba6');review.paste(v,(x,y),v)
    d.text((8,67),'伊蕾娜',font=font,fill='#edf0f2');d.text((8,172),'爱丽丝',font=font,fill='#edf0f2')
    review.save(OUT/'前脚抬趾对照.png')


def palette_review(records):
    groups=[('伊蕾娜原腿',[]),('原位换色',[]),('低帮鞋定稿',[]),('删去的格子',[])]
    for r,rec in zip(ROWS,records):
        src=frame(SRC/'Elaina2legs.png',r);recolor=over(leg_plates(r,trim=False));final=over(rec[3:5]);mark=blank()
        for p in pixels(src):mark.putpixel(p,(234,153,119,255) if p not in pixels(final) else (95,111,125,255))
        assert pixels(recolor)==pixels(src) and all(final.getpixel(p)==recolor.getpixel(p) for p in pixels(final))
        for (_,frames),im in zip(groups,(src,recolor,final,mark)):frames.append(im)
    board=Image.new('RGB',(846,392),'#27303e');d=ImageDraw.Draw(board);font=ImageFont.truetype('msyh.ttc',15)
    for i,r in enumerate(ROWS):
        x=100+148*i;d.text((x+44,4),f'{r:02}',font=font,fill='#edf0f2')
        for j,(label,frames) in enumerate(groups):
            y=32+j*90
            if not i:d.text((8,y+30),label,font=font,fill='#edf0f2')
            d.rectangle((x,y,x+129,y+79),fill='#999ba6');im=frames[i].crop((10,40,36,56)).resize((130,80),NN);board.paste(im,(x,y),im)
    board.save(OUT/'腿脚原位换色.png')


def leg_review(src,pair,ref,alice):
    exposed=over(pair);exposed.paste((0,0,0,0),(0,0,40,42))  # compare only the native below-hem region
    groups=[('伊蕾娜 · 裙下',src),('爱丽丝 · 裙下',exposed),('伊蕾娜 · 着装',ref),('爱丽丝 · 着装',alice)]
    b=Image.new('RGB',(712,169),'#27303e');d=ImageDraw.Draw(b);ft=ImageFont.truetype('msyh.ttc',15)
    for i,(label,im) in enumerate(groups):
        x=10+i*176;d.text((x,8),label,font=ft,fill='#edf0f2');z=im.crop((9,39,33,56)).resize((144,102),NN);d.rectangle((x,39,x+143,140),fill='#999ba6');b.paste(z,(x,39),z)
    d.text((10,144),'09  /  同一原点、同一脚底线，6× 最近邻',font=ft,fill='#edf0f2');b.save(OUT/'09_腿部核对.png')

def main():
    OUT.mkdir(exist_ok=True);m,names=master();names[3:5]=['04 远腿 · 袜与鞋','05 近腿 · 袜与鞋']; records=[make(r,m) for r in ROWS];alice=[over(p) for p in records];elaina=[]
    for i,r in enumerate(ROWS):
        get=lambda n:frame(SRC/(n+'.png'),r);legs=get('Elaina2legs');head=get('Elaina2head');elaina.append(over([get('身体部分_Orig'),legs,head]))
        assert colours(alice[i],{'81c5e3','457a9b'})==colours(head,{'575aad','9296fd'}),(r,'eye drift')
        assert max(y for x,y in pixels(alice[i]))==legs.getbbox()[3]-1,(r,'ground drift')
        y=legs.getbbox()[3]-1;assert {x for x in range(40) if legs.getpixel((x,y))[3]}=={x for x in range(40) if alice[i].getpixel((x,y))[3]},(r,'sole drift')
    assert all(records[0][k].tobytes()==m[k].tobytes() for k in range(13) if k not in (3,4)) and len({im.tobytes() for im in alice})==5
    # Row 09: read the actual skirt exits and the daylight between the ankles;
    # lowest pixels alone cannot distinguish a lifted foot from a planted one.
    sr=frame(SRC/'Elaina2legs.png',9); pair=records[2][3:5]; combined=over(pair)
    for y in (42,43):assert {x for x in range(40) if combined.getpixel((x,y))[3]}=={x for x in range(40) if sr.getpixel((x,y))[3]}
    assert all(not combined.getpixel((23,y))[3] for y in (45,46,47))
    assert [l.getbbox()[3]-1 for l in pair]==[55,52]
    assert combined.getpixel((27,53))[3]==0 and all(combined.getpixel((27,y))[3]==255 for y in (54,55))
    palette_review(records);toe_review(records);leg_review(sr,pair,elaina[2],alice[2]);strip=atlas(alice);strip.save(OUT/'爱丽丝_07-11.png');ora(OUT/'爱丽丝_07-11.ora',names,[atlas(group) for group in zip(*records)],strip)
    for r,im in zip(ROWS,alice):im.save(OUT/f'{r:02}.png')
    previews(elaina,alice);print('5 unique 40x56 frames; master, eyes, soles, palms, ORA and GIF OK')

if __name__=='__main__':main()
