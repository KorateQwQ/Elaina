"""Native plates for Alice's run and the original five-frame review export."""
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
PREVIEW_BG = '#54966a'
GROUND = '#417955'
PALM_CAST = (144, 152, 169, 255)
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

PORTRAIT_LAYERS = HERE.parents[1] / '图解/天童爱丽丝/图层'

def portrait_plate(name):
    with Image.open(PORTRAIT_LAYERS / name) as image:
        assert image.size == SIZE
        return image.convert('RGBA')

def fit_colour_row(target, y, source, source_y, left, right, source_left, source_right):
    # Keep both ends of a broad panel, including its one-pixel zipper.
    xs = [x for x in range(left, right) if target.getpixel((x, y))[3]]
    if not xs:
        return
    swatch = [source.getpixel((x, source_y)) for x in range(source_left, source_right)
              if source.getpixel((x, source_y))[3]]
    assert swatch
    for i, x in enumerate(xs):
        j = round(i * (len(swatch) - 1) / (len(xs) - 1)) if len(xs) > 1 else len(swatch) // 2
        target.putpixel((x, y), swatch[j])

def running_coat():
    portrait = portrait_plate('07 身体 · 白外套与蓝领.png')
    # Register both collars to the head (+3,+1). Carry each painted row into
    # the pose intact, including the grey pocket face and narrow inner lining.
    rear_shift = [(25, 3), (33, 3), (38, 2), (41, 1), (44, -1)]
    coat = blank()
    _, top, _, bottom = portrait.getbbox()
    seam = [(30, 28), (38, 28), (40, 27), (42, 26), (44, 26)]
    for y in range(top, bottom):
        rear = portrait.crop((0, y, 21, y + 1))
        coat.alpha_composite(rear, (round(interpolate(y, rear_shift)), y + 1))
        front = portrait.crop((21, y, 40, y + 1))
        span = front.getbbox()
        if span:
            # Below the collar, follow the running seam instead of adding
            # a second bend to the existing stepped edge in the standing art.
            x = 21 + span[0] + 3 if y < 30 else round(interpolate(y, seam))
            coat.alpha_composite(front.crop(span), (x, y + 1))
    return coat

def recolour_cloth(image, colours):
    result = image.copy()
    for xy in pixels(image):
        original = image.getpixel(xy)
        result.putpixel(xy, colours.get(bytes(original[:3]).hex(), original))
    return result

def shirt_fabric():
    shirt = portrait_plate('06 身体 · 颈、衬衫与百褶裙.png')
    return shirt.getpixel((20, 28)), shirt.getpixel((19, 28))

def running_sleeve(shape, portrait, near):
    # Only the shoulder stripes cross the whole arm. The cuff follows the wrist
    # painted in each pose, including when the hand rises above the bent elbow.
    white, shadow = shirt_fabric()
    cuff = portrait.getpixel((12, 36) if near else (26, 37))
    dark = portrait.getpixel((16, 26) if near else (24, 25))
    colours = {COL[k]: shadow if k in ('c','a') else white for k in ('c','a','i','w','W')}
    colours.update({COL['b']: cuff, COL['u']: cuff, COL['h']: dark})
    sleeve = recolour_cloth(shape, colours)
    source_top = portrait.getbbox()[1]
    top = shape.getbbox()[1]
    for offset in range(31 - source_top):
        fit_colour_row(sleeve, top + offset, portrait, source_top + offset, 0, 40, 0, 40)
    return sleeve

def running_arms(far, near):
    return (running_sleeve(far, portrait_plate('03 远臂 · 制服袖与手.png'), False),
            running_sleeve(near, portrait_plate('08a 近臂 · 制服袖与手.png'), True))

# The forearm changes sides of the open jacket as it swings. Place its narrow
# contact shadow against the light cloth in this pose, leaving the free edge lit.
def shade_arm_contacts(near, far, clothing):
    light, half = shirt_fabric()
    contact = (128, 141, 160, 255)
    cloth = {p for p in pixels(clothing) if clothing.getpixel(p) in (light, half)}
    for arm in (near, far):
        footprint = pixels(arm)
        palm = colours(arm, {'daa38f','efc4b2','ffeadf'})
        for x, y in footprint:
            p = (x, y)
            adjacent = ((x-1,y), (x+1,y), (x,y+1))
            if arm is near:
                touches = any(q in cloth and q not in footprint for q in adjacent)
            else:
                touches = any(q in cloth for q in adjacent)
            colour = arm.getpixel(p)
            if p in palm:
                if colour[:3] == (218,163,143):
                    skin = (192,130,107)
                elif touches or colour[:3] == (239,196,178):
                    skin = (236,188,169)
                else:
                    skin = (255,226,209)
                arm.putpixel(p, (*skin,255))
            elif colour in (light, half):
                if touches:
                    arm.putpixel(p, contact)
                elif arm is far and colour == light:
                    arm.putpixel(p, half)

def shade_coat_under_palm(coat, near):
    white, _ = shirt_fabric()
    palm = colours(near, {'c0826b','ecbca9','ffe2d1'})
    for x, y in palm:
        below = (x, y + 1)
        if not near.getpixel(below)[3] and coat.getpixel(below) == white:
            coat.putpixel(below, PALM_CAST)

def master():
    with ZipFile(MASTER/'天童爱丽丝_首帧.ora') as z:
        ns=ET.fromstring(z.read('stack.xml')).findall('stack/layer')[::-1]
        layers=[Image.open(BytesIO(z.read(n.get('src')))).convert('RGBA') for n in ns]
        assert len(layers)==13 and over(layers).tobytes()==Image.open(MASTER/'天童爱丽丝_首帧.png').convert('RGBA').tobytes()
        # Align the approved standing skirt to the row-07 hem. All poses
        # bend the same intact pleats from this position.
        with Image.open(HERE.parents[1] / '图解/天童爱丽丝/百褶裙_完整部件.png') as skirt:
            assert ns[6].get('name').endswith('百褶裙') and skirt.size == SIZE
            layers[6] = place(skirt.convert('RGBA'), 2, 1)
        layers[7] = running_coat()
        shirt = portrait_plate('06 身体 · 颈、衬衫与百褶裙.png')
        # The shirt front follows the chest; leave the independent pleated skirt intact.
        fabric = {COL[k]: shirt.getpixel((19, 28) if k in ('c','a','i') else (20, 28))
                  for k in ('c','a','i','w','W')}
        layers[5] = recolour_cloth(layers[5], fabric)
        layers[2], layers[12] = running_arms(layers[2], layers[12])
        return layers,[n.get('name') for n in ns]

# Near sleeve: preserve each original pose, paint the jacket/cuff rather than the robe's folds.
NEAR={
8:(27,[(19,'b'),(18,'hbu'),(18,'cai'),(17,'aiwW'),(17,'aiWW'),(16,'aiWWi'),(16,'ciWWibu'),(16,'aiWwibhkFF'),(17,'caiibukFF'),(18,'caiu'),(19,'ca')]),
9:(27,[(19,'b'),(18,'hbu'),(18,'cai'),(17,'aiwW'),(16,'caiWW'),(16,'aiWW'),(15,'caiW'),(15,'aiwWi'),(15,'ciwWi'),(16,'aiwWi'),(16,'aiibu'),(16,'cibukk'),(17,'ca.FF')]),
10:(26,[(19,'b'),(18,'hbu'),(18,'cai'),(17,'aiwW'),(16,'caiWW'),(16,'aiWW'),(15,'aiwWi'),(14,'ciwWi'),(13,'caiWWi'),(14,'aiwWi'),(15,'ibu'),(15,'kbu'),(15,'Fk'),(15,'FF')]),
11:(26,[(19,'b'),(18,'hbu'),(16,'ccaiu'),(15,'caiwWi'),(14,'caiwWWi'),(14,'aiwWi'),(13,'aiwWi'),(13,'aiwWi'),(12,'ciwWi'),(12,'aiwWi'),(12,'cibu'),(13,'kbu'),(13,'Fk'),(13,'FF')]),
13:(26,[(19,'b'),(18,'hbu'),(18,'cai'),(17,'aiwW'),(17,'aiWW'),(16,'aiWWi'),(16,'ciwWW'),(16,'aiwWWi'),(17,'aiwWib'),(17,'caiibuk'),(18,'caibkFF'),(19,'ca..FF')])}

def arm_plates(r):
    nr=frame(ARM/'近臂_补全.png',r-7);fr=frame(ARM/'远臂_补全.png',r-7)
    near_pose = {12: 9, 14: 8}.get(r, r)
    near=ink(*NEAR[near_pose]);assert pixels(near)==pixels(nr)
    assert colours(near,{'daa38f','ffeadf'})==colours(nr,{'d8a08b','fee9dd'})
    far=blank();d=ImageDraw.Draw(far)
    for x,y in pixels(fr):
        raw=bytes(fr.getpixel((x,y))[:3]).hex()
        lut={'2d2934':'c','3e3847':'a','4e4659':'i','978b9a':'h','b0a5b3':'b','c9c0cc':'u','a16687':'b','d8a08b':'k','ecbca9':'K','fee9dd':'F'}
        if y<=fr.getbbox()[1]+3:lut.update({'2d2934':'h','3e3847':'b','4e4659':'u'})
        d.point((x,y),fill='#'+COL[lut[raw]])
    assert colours(far,{'daa38f','efc4b2','ffeadf'})==colours(fr,{'d8a08b','ecbca9','fee9dd'})
    return running_arms(far, near)

# Elaina's leg atlas is the drawing, not a landmark guide. Every target pixel
# originates at the identical source coordinate. The two layer masks only
# partition the flattened plate; nothing is interpolated at an occlusion.
# Per scanline: which occupied x positions belong to the low (extended) foot.
LOW_START={7:[26]*13,8:[26,26,27,27,28,28,29,29,29,29,30,30,31,32],
           9:[(21,23),(22,24),(22,23),24,24,24,23,22,22,22,23,23,23,23],
           10:[25,26,25,25,25,25,25,23,22,23,{19,22},18,19,20,21],
           11:[(22,24),(22,24),23,23,24,24,25,25,25,25,26,26,27,28],
           12:[(0,x) for x in (23,23,22,22,22,21,21,21,22,23,22,23,23,23)],
           13:[(0,21) if y >= 46 else (0,23) for y in range(41,56)]}
LOW_START[14] = LOW_START[8]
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
       11:(offset_rows(EXT8,-4,0),offset_rows(SWING_CUFF,4,0)),
       12:({48:(20,21),49:(20,21),50:(19,21),51:(19,21)},
           {44:(25,27),45:(24,26),46:(23,25),47:(22,24)}),
       13:({47:(19,21),48:(18,20),49:(17,19),50:(16,18)},
           {43:(26,28),44:(25,27),45:(25,27),46:(24,26)}),
       14:(EXT8,SWING_CUFF)}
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
    if trim and r == 12:
        # Round the planted toe into the sole. The boot trim leaves a
        # one-pixel notch halfway down the short sneaker.
        planted = out[0]
        planted.putpixel((22,52), (0,0,0,0))
        planted.putpixel((23,53), (0,0,0,0))
        planted.putpixel((22,53), planted.getpixel((19,53)))
    return out[::-1] if r in (11,12,13) else out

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

# Shifts relative to the head at the middle of the hair, at its tips (x, y),
# and at the hem (x, y). The heavy back hair settles a frame after the cheek locks.
DRAPE = {
    7: (0, 0, -1, 0, 0),
    8: (1, 1, 0, 1, 0),
    9: (0, 2, 1, 1, 1),
    10: (-1, 0, 1, -1, 0),
    11: (-2, -2, -1, -2, -1),
    12: (-1, -2, 0, -1, 0),
    13: (0, -1, 1, 0, 1),
    14: (1, 1, 0, 1, 0),
}

# The skirt opening follows the hips. Rows 10–12 bring the hip forward
# even while the loose rear panel of the white coat is still swinging back.
HIP_X = {7: 0, 8: 1, 9: 1, 10: 1, 11: 1, 12: 2, 13: 1, 14: 1}

# Compression of the forward pleats at the hem. The waist stays on the hips.
SKIRT_TUCK = {7: 1, 8: 2, 9: 3, 10: 4, 11: 4, 12: 4, 13: 2, 14: 2}

# Offsets at the free ends in body-local pixels, read in running order.
# Coat hem (extra dx), tie (dx, dy).
CLOTH_SWING = {
    7:  (0, 0, 0),
    8:  (0, 1, 0),
    9:  (1, 1, 0),
    10: (1, -1, 0),
    11: (0, -3, -1),
    12: (-1, -2, -1),
    13: (-1, -1, 0),
    14: (0, 1, 0),
}

# The visible skirt opening on these poses is centred at x=22. The two
# source thigh roots together are centred at 24.5 and 24 respectively.
THIGH_ROWS = {10: (41, (-3, -2, -1)), 11: (42, (-2, -2, -1, -1))}

def fit_legs_to_skirt(row, legs):
    if row not in THIGH_ROWS:
        return legs
    first, shifts = THIGH_ROWS[row]
    fitted = [leg.copy() for leg in legs]
    for y, dx in enumerate(shifts, first):
        for original, result in zip(legs, fitted):
            strip = (0, y, original.width, y + 1)
            result.paste((0, 0, 0, 0), strip)
            result.paste(original.crop(strip), (dx, y))
    return fitted

def running_skirt(skirt, bob, hip, tuck):
    hip_anchors = [(0, 0, bob), (34, 0, bob), (41, hip, bob), (55, hip, bob)]
    # Compress only the forward folds. Keep the rear half, waist and hem line.
    skirt = skirt.copy()
    for y in range(35, 42):
        x = 23
        edge = skirt.crop((0, y, 40, y + 1)).getbbox()[2]
        fold = skirt.crop((x, y, edge, y + 1))
        width = fold.width - round(tuck * (y - 34) / 7)
        skirt.paste((0, 0, 0, 0), (x, y, edge, y + 1))
        skirt.paste(fold.resize((width, 1), NN), (x, y))
    return bend(skirt, hip_anchors)

def moving_coat_panels(coat, bob, hem, hem_y, extra_hem_dx):
    # The long front panel follows a smaller arc than the free rear tail.
    rear_tip = hem + extra_hem_dx
    tail_anchors = [(0, 0, bob), (34, 0, bob), (40, round(0.6 * hem), bob),
                    (45, rear_tip, bob + hem_y), (55, rear_tip, bob + hem_y)]
    rear, front = coat.copy(), coat.copy()
    rear.paste((0, 0, 0, 0), (25, 0, 40, 56))
    front.paste((0, 0, 0, 0), (0, 0, 25, 56))
    front_tip = round(rear_tip / 3)
    front_anchors = [(0, 0, bob), (41, 0, bob), (44, front_tip, bob),
                     (55, front_tip, bob)]
    return bend(rear, tail_anchors), bend(front, front_anchors)

def portrait_face():
    path = HERE.parents[1] / '图解/天童爱丽丝/图层/09 头部 · 面部、刘海与两侧发.png'
    with Image.open(path) as image:
        face = image.convert('RGBA')
    assert face.size == SIZE
    return place(face, 3, 1)  # standing eyes to the row-07 eye line

# Left cheek lock, in head-local pixels. The upper length reverses first;
# the tip reaches its rearmost point on 12, a slot after the shoulder swing.
# Each row gives dx at y=29, 32 and 36, then the upward lift of the tip.
LEFT_LOCK = {
    7:  (0, -2, -3, 0),
    8:  (0, -1, -1, 0),
    9:  (-1, -1, 0, 0),
    10: (-2, -3, -2, 0),
    11: (-3, -5, -5, 1),
    12: (-2, -5, -7, 2),
    13: (-1, -3, -5, 1),
    14: (0, -1, -2, 0),
}

# Offsets down the hand-drawn fringe, starting immediately below the eye line.
# The cheek leads the turn. The free tip trails on both the swing and return.
FRINGE_SWING = {
    7:  (0, 0, 0, -1),
    8:  (0, 1, 0, 0),
    9:  (0, 1, 1, 1),
    10: (0, 0, 0, 1),
    11: (-1, -1, -1, 0),
    12: (-1, -1, -2, -2),
    13: (0, 0, -1, -2),
    14: (0, 1, 0, 0),
}

# Right cheek lock: horizontal offsets at the collar (y=27) and tip (y=31).
# The shoulder-length strand crosses the lapel as its free end catches up.
RIGHT_LOCK = {
    7:  (0, -1),
    8:  (0, 0),
    9:  (-1, 0),
    10: (-1, -1),
    11: (-2, -3),
    12: (-1, -4),
    13: (0, -2),
    14: (0, -1),
}

def moving_face(row, face, bob):
    result = face.copy()
    for y, (x, width, dx) in enumerate(zip((24, 23, 22, 22), (1, 1, 2, 1), FRINGE_SWING[row]), 23):
        if dx:
            strand = face.crop((x, y, x + width, y + 1))
            underneath = face.getpixel((x + width, y))
            result.paste(underneath, (x, y, x + width, y + 1))
            result.paste(strand, (x + dx, y))
    upper, middle, tip, lift = LEFT_LOCK[row]
    # One pixel at the cheek leads the wider swing below. On the way into
    # and out of the backswing, only the lower part of the cheek opens up.
    cheek = -1 if row in (9, 10, 11, 12, 13) else 0
    cheek_y = 24 if row in (9, 13) else 21
    # Start the bend one row lower so the last wide temple row stays flush.
    left = [(0, 0, bob), (19, 0, bob), (cheek_y, cheek, bob), (26, cheek, bob),
            (29, upper, bob), (32, middle, bob),
            (36, tip, bob - lift), (55, tip, bob - lift)]
    middle, tip = RIGHT_LOCK[row]
    right = [(25, 0, bob), (27, middle, bob), (31, tip, bob)]

    # Carry the two-pixel cheek into the collar, then taper to the original tip.
    cheek_row = face.crop((29, 24, 31, 25))
    for y in range(25, 28):
        result.paste(cheek_row, (29, y))
    locks = blank()
    for box, anchors in (((0, 19, 20, 37), left), ((29, 25, 31, 32), right)):
        lock = blank()
        lock.paste(result.crop(box), box[:2])
        result.paste((0, 0, 0, 0), box)
        locks.alpha_composite(bend(lock, anchors))
    # Back the inner edge with its temple / cheek shadow. When the lock rests,
    # these five pixels are entirely covered by the original hair.
    for y in range(19, 24):
        result.putpixel((19, y), face.getpixel((20, min(y, 21))))
    return over([place(result, 0, bob), locks])

def swing_sneaker(leg, row):
    # Pose 11 shows the heel at the outside corner, the white upper across
    # the instep and a narrow dark sole. The near shin covers part of that
    # heel on 12; paint the far shoe whole and let the near layer cover it.
    if row == 12:
        rows = ((21,'sihhh'), (22,'bihT'), (23,'TT'))
    else:
        rows = ((22,'sihhh'), (23,'bih'), (23,'bbTT'), (24,'TT'))
        # The ankle moves down into this pose before the next stride.
        leg.paste((0,0,0,0), (0,47,leg.width,48))
        leg.paste(leg.crop((24,46,27,47)), (24,47))
    leg.paste((0,0,0,0), (0,48,leg.width,leg.height))
    palette = dict(zip('ihsbT', SHOE.values(), strict=True))
    for y, (left, shades) in enumerate(rows, 48):
        for x, shade in enumerate(shades, left):
            leg.putpixel((x,y), tuple(bytes.fromhex(palette[shade]))+(255,))


def make(r,m,face,neutral):
    p=[im.copy() for im in m];p[3],p[4]=fit_legs_to_skirt(r, leg_plates(r))
    if r in (12,13):
        swing_sneaker(p[3], r)
    head=frame(SRC/'Elaina2head.png',r);bob=head.getbbox()[1]-neutral.getbbox()[1]
    waist,tip,tip_y,hem,hem_y=DRAPE[r]
    p[1]=bend(m[1],[(0,0,bob),(28,0,bob),(38,waist,bob),(49,tip,bob+tip_y),(55,tip,bob+tip_y)])
    if r != 7:
        p[2],p[12]=arm_plates(r)
    for i in (0,5,9,11):p[i]=place(m[i],0,bob)
    p[10] = moving_face(r, face, bob)
    extra_hem_dx, tie_dx, tie_dy = CLOTH_SWING[r]
    p[6] = running_skirt(m[6], bob, HIP_X[r], SKIRT_TUCK[r])
    rear, front = moving_coat_panels(m[7], bob, hem, hem_y, extra_hem_dx)
    # Cut the posed legs out of the right panel before rejoining the coat layer.
    front.paste((0, 0, 0, 0), (0, 0, *SIZE), over(p[3:5]).getchannel('A'))
    p[7] = over([rear, front])
    # The knot is two rows tall. Let the blade start turning before the tip.
    tie_mid = round(hem * 0.5)
    p[8] = bend(m[8], [(0,0,bob), (28,0,bob), (31,tie_mid,bob),
                        (34,tie_dx,bob+tie_dy), (55,tie_dx,bob+tie_dy)])
    if tie_dy < 0:
        # At full lift the pointed end turns sideways. Continue its dark
        # underside for one pixel so the foreshortened tip meets the blade.
        x, y = 22 + tie_dx, 34 + bob + tie_dy
        p[8].putpixel((x + 1, y), m[8].getpixel((22, 34)))
    shade_arm_contacts(p[12], p[2], over([p[5], p[6], p[7], p[8]]))
    shade_coat_under_palm(p[7], p[12])
    return p

# Stable part indices for the drawing code, standing portrait order for compositing.
PAINT_ORDER = (0, 1, 9, 2, 3, 4, 5, 6, 7, 8, 12, 10, 11)

def layer_names(master_names):
    names = master_names.copy()
    names[3:5] = ['04 远腿 · 袜与鞋', '05 近腿 · 袜与鞋']
    names[10] = '11 脸、刘海与两侧发'
    return [f'{k:02} {names[i].split(" ", 1)[1]}' for k, i in enumerate(PAINT_ORDER, 1)]

def png(im):buf=BytesIO();im.save(buf,format='PNG');return buf.getvalue()

def atlas(frames):
    out=Image.new('RGBA',(40,56*len(frames)))
    for i,im in enumerate(frames):out.paste(im,(0,i*56))
    return out

def ora(path,names,sheets,merged):
    root=ET.Element('image',w=str(merged.width),h=str(merged.height),version='0.0.3');st=ET.SubElement(root,'stack')
    with ZipFile(path,'w') as z:
        z.writestr('mimetype','image/openraster')
        for i in reversed(range(len(names))):
            src=f'data/{i:02}.png';ET.SubElement(st,'layer',src=src,name=names[i],x='0',y='0',opacity='1.0',visibility='visible',**{'composite-op':'svg:src-over'});z.writestr(src,png(sheets[i]))
        z.writestr('stack.xml',ET.tostring(root,encoding='utf-8'));z.writestr('mergedimage.png',png(merged));thumb=merged.copy();thumb.thumbnail((256,256),NN);z.writestr('Thumbnails/thumbnail.png',png(thumb))
    with ZipFile(path) as z:
        out=Image.new('RGBA',merged.size);nodes=ET.fromstring(z.read('stack.xml')).findall('stack/layer')[::-1]
        assert [node.get('name') for node in nodes] == names
        for n, sheet in zip(nodes, sheets):
            plate = Image.open(BytesIO(z.read(n.get('src')))).convert('RGBA')
            assert plate.tobytes() == sheet.tobytes()
            out.alpha_composite(plate)
        assert out.tobytes()==merged.tobytes()

def card(im, background='#999ba6', ground='#abb1bc'):
    b = Image.new('RGB', (46,58), background)
    b.paste(im, (3,0), im)
    ImageDraw.Draw(b).line((0,56,45,56), fill=ground)
    return b.resize((230,290), NN)

def previews(elaina,alice):
    board=Image.new('RGB',(794,433),'#27303e');d=ImageDraw.Draw(board)
    def text(x,y,s,size=16):d.text((x,y),s,font=ImageFont.truetype('msyh.ttc',size),fill='#e8edf0')
    text(14,9,'跑步审稿   /   原图第 07—11 行',22);text(555,14,'同原点 · 3× 最近邻')
    for j,r in enumerate(ROWS):
        x=101+j*137;text(x+42,48,f'{r:02}',16)
        for k,g in enumerate((elaina,alice)):
            y=76+k*178;d.rectangle((x,y,x+119,y+167),fill=PREVIEW_BG);im=g[j].resize((120,168),NN);board.paste(im,(x,y),im)
    text(13,145,'伊蕾娜');text(13,320,'爱丽丝');board.save(OUT/'五帧对照.png')
    cards=[card(im, PREVIEW_BG, GROUND) for im in alice];cards[0].save(OUT/'爱丽丝五帧.gif',save_all=True,append_images=cards[1:],duration=[140,140,140,140,450],loop=0,disposal=2,optimize=False)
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
            d.rectangle((x,y,x+95,y+95),fill=PREVIEW_BG);review.paste(v,(x,y),v)
    d.text((8,67),'伊蕾娜',font=font,fill='#edf0f2');d.text((8,172),'爱丽丝',font=font,fill='#edf0f2')
    review.save(OUT/'前脚抬趾对照.png')


def palette_review(records):
    groups=[('伊蕾娜原腿',[]),('原位换色',[]),('低帮鞋定稿',[]),('删去的格子',[])]
    for r,rec in zip(ROWS,records):
        src=frame(SRC/'Elaina2legs.png',r);recolor=over(leg_plates(r,trim=False));final=over(leg_plates(r));mark=blank()
        for p in pixels(src):mark.putpixel(p,(234,153,119,255) if p not in pixels(final) else (95,111,125,255))
        assert pixels(recolor)==pixels(src) and all(final.getpixel(p)==recolor.getpixel(p) for p in pixels(final))
        assert over(rec[3:5]).tobytes() == over(fit_legs_to_skirt(r, leg_plates(r))).tobytes()
        for (_,frames),im in zip(groups,(src,recolor,final,mark)):frames.append(im)
    board=Image.new('RGB',(846,392),'#27303e');d=ImageDraw.Draw(board);font=ImageFont.truetype('msyh.ttc',15)
    for i,r in enumerate(ROWS):
        x=100+148*i;d.text((x+44,4),f'{r:02}',font=font,fill='#edf0f2')
        for j,(label,frames) in enumerate(groups):
            y=32+j*90
            if not i:d.text((8,y+30),label,font=font,fill='#edf0f2')
            d.rectangle((x,y,x+129,y+79),fill=PREVIEW_BG);im=frames[i].crop((10,40,36,56)).resize((130,80),NN);board.paste(im,(x,y),im)
    board.save(OUT/'腿脚原位换色.png')


def leg_review(src,pair,ref,alice):
    exposed=over(pair);exposed.paste((0,0,0,0),(0,0,40,42))  # compare only the native below-hem region
    groups=[('伊蕾娜 · 裙下',src),('爱丽丝 · 裙下',exposed),('伊蕾娜 · 着装',ref),('爱丽丝 · 着装',alice)]
    b=Image.new('RGB',(712,169),'#27303e');d=ImageDraw.Draw(b);ft=ImageFont.truetype('msyh.ttc',15)
    for i,(label,im) in enumerate(groups):
        x=10+i*176;d.text((x,8),label,font=ft,fill='#edf0f2');z=im.crop((9,39,33,56)).resize((144,102),NN);d.rectangle((x,39,x+143,140),fill=PREVIEW_BG);b.paste(z,(x,39),z)
    d.text((10,144),'09  /  同一原点、同一脚底线，6× 最近邻',font=ft,fill='#edf0f2');b.save(OUT/'09_腿部核对.png')

def main():
    OUT.mkdir(exist_ok=True);m,names=master()
    face = portrait_face()
    neutral = frame(SRC/'Elaina2head.png', 7)
    records = [make(r, m, face, neutral) for r in ROWS]
    alice = [over([p[i] for i in PAINT_ORDER]) for p in records]
    elaina=[]
    for i,r in enumerate(ROWS):
        get=lambda n:frame(SRC/(n+'.png'),r);legs=get('Elaina2legs');head=get('Elaina2head');elaina.append(over([get('身体部分_Orig'),legs,head]))
        assert colours(alice[i],{'81c5e3','457a9b'})==colours(head,{'575aad','9296fd'}),(r,'eye drift')
        bob = head.getbbox()[1] - neutral.getbbox()[1]
        rigid = place(face, 0, bob)
        for fixed in ((0, 0, 40, 19 + bob), (20, 19 + bob, 40, 23 + bob)):
            assert records[i][10].crop(fixed).tobytes() == rigid.crop(fixed).tobytes()
        for x, y in pixels(records[i][10]):
            if y >= 24 + bob:
                assert alice[i].getpixel((x,y)) == records[i][10].getpixel((x,y))
        assert max(y for x,y in pixels(alice[i]))==legs.getbbox()[3]-1,(r,'ground drift')
        y=legs.getbbox()[3]-1;assert {x for x in range(40) if legs.getpixel((x,y))[3]}=={x for x in range(40) if alice[i].getpixel((x,y))[3]},(r,'sole drift')
    assert len({im.tobytes() for im in alice})==5
    assert all(records[0][k].tobytes()==m[k].tobytes() for k in (0,5,8,9,11))
    unchanged_coat = (0, 0, 40, 39)
    assert records[0][7].crop(unchanged_coat).tobytes() == m[7].crop(unchanged_coat).tobytes()
    assert records[0][6].crop((0,0,23,56)).tobytes() == m[6].crop((0,0,23,56)).tobytes()
    for k in (2,12):
        assert records[0][k].getchannel('A').tobytes() == m[k].getchannel('A').tobytes()
    assert len({p[10].crop((0,25,40,38)).tobytes() for p in records}) >= 4
    # Row 09: read the actual skirt exits and the daylight between the ankles;
    # lowest pixels alone cannot distinguish a lifted foot from a planted one.
    sr=frame(SRC/'Elaina2legs.png',9); pair=records[2][3:5]; combined=over(pair)
    for y in (42,43):assert {x for x in range(40) if combined.getpixel((x,y))[3]}=={x for x in range(40) if sr.getpixel((x,y))[3]}
    assert all(not combined.getpixel((23,y))[3] for y in (45,46,47))
    assert [l.getbbox()[3]-1 for l in pair]==[55,52]
    assert combined.getpixel((27,53))[3]==0 and all(combined.getpixel((27,y))[3]==255 for y in (54,55))
    palette_review(records);toe_review(records);leg_review(sr,pair,elaina[2],alice[2]);strip=atlas(alice);strip.save(OUT/'爱丽丝_07-11.png')
    ora(OUT/'爱丽丝_07-11.ora',layer_names(names),[atlas([p[i] for p in records]) for i in PAINT_ORDER],strip)
    for r,im in zip(ROWS,alice):im.save(OUT/f'{r:02}.png')
    previews(elaina,alice);print('5 unique 40x56 frames; master, eyes, soles, palms, ORA and GIF OK')

if __name__=='__main__':main()
