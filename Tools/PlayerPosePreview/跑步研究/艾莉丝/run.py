"""Build Eris's unarmed right-facing run from her layered no-cloak portrait."""
from io import BytesIO
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PREVIEW = HERE.parents[1]
SOURCE = PREVIEW / '图解/艾莉丝（无斗篷）'
OUT = PREVIEW / '最终成品/艾莉丝（无斗篷）/跑步'
sys.path.insert(0, str(HERE.parent / '爱丽丝五帧审稿'))
import build as art

POSES = (7, 8, 9, 10, 11, 12, 13, 14, 9, 10, 11, 12, 13)
# Back hair: horizontal shift at the waist and curl, then lift at the curl.
# Tunic: shifts of trailing panel, leading panel, and lift of trailing panel.
HAIR = {7:(-2,-3,-1), 8:(-1,-2,-1), 9:(0,-1,0), 10:(-2,-1,0),
        11:(-3,-3,-1), 12:(-3,-5,-2), 13:(-2,-4,-2), 14:(-1,-2,-1)}
TUNIC = {7:(-1,0,0), 8:(0,1,0), 9:(1,2,0), 10:(0,1,0),
         11:(-2,0,-1), 12:(-3,-1,-1), 13:(-2,0,-1), 14:(0,1,0)}
# Offsets at the near cheek, shoulder and curled tip, then the short far tip.
SIDE_LOCKS = {7:(0,-1,-2,-1), 8:(0,0,-1,0), 9:(0,0,1,1), 10:(-1,-1,0,0),
              11:(-1,-3,-3,-2), 12:(-1,-2,-5,-3), 13:(0,-1,-4,-2), 14:(0,0,-2,-1)}

# Five pixels from the fixed crown root to the lit tip, in standing coordinates.
CROWN_CURL = ((20,8), (19,7), (19,6), (20,5), (21,5))
CURL_BACK = ((20,8), (19,7), (18,7), (17,7), (16,8))
CURL_SWAY = ((20,8), (19,7), (18,6), (17,6), (16,7))
CURL_RISE = ((20,8), (19,7), (18,6), (17,6), (16,6))
CURL_LIFT = ((20,8), (19,7), (19,6), (18,5), (17,5))
RUN_CURL = {7:CURL_SWAY, 8:CURL_RISE, 9:CURL_LIFT, 10:CURL_RISE,
            11:CURL_SWAY, 12:CURL_BACK, 13:CURL_BACK, 14:CURL_SWAY}


def portrait():
    with ZipFile(SOURCE / '艾莉丝.ora') as archive:
        nodes = ET.fromstring(archive.read('stack.xml')).findall('stack/layer')[::-1]
        names = [node.get('name') for node in nodes]
        layers = [Image.open(BytesIO(archive.read(node.get('src')))).convert('RGBA') for node in nodes]
    for name, layer in zip(names, layers):
        assert layer.size == art.SIZE
        assert layer.tobytes() == Image.open(SOURCE / '图层' / (name + '.png')).convert('RGBA').tobytes()
    assert art.over(layers).tobytes() == Image.open(SOURCE / '艾莉丝.png').convert('RGBA').tobytes()
    assert layers[3].getpixel((18, 53))[3] == 0
    return names, layers


def running_arm(row, near):
    path = art.ARM / ('近臂_补全.png' if near else '远臂_补全.png')
    pose = art.frame(path, row - 7)
    # Wide linen sleeve, leather wrist guard and dark glove. Keep the visible
    # fingers exactly on the reference hand, including the hidden far hand on 13.
    mapping = dict(zip(('2d2934','3e3847','4e4659'),
                       ('d3c7c5','e4d9d3','f4ece2') if near else ('b5aaac','d3c7c5','e4d9d3')))
    mapping.update({'978b9a':'514047','b0a5b3':'725e53','c9c0cc':'a5816c',
                    'a16687':'47352e','d8a08b':'47352e','ecbca9':'514047','fee9dd':'594650'})
    sleeve = art.blank()
    for xy in art.pixels(pose):
        shade = bytes(pose.getpixel(xy)[:3]).hex()
        sleeve.putpixel(xy, tuple(bytes.fromhex(mapping[shade])) + (255,))
    assert art.pixels(sleeve) == art.pixels(pose)
    return sleeve


# Each row starts at the leftmost shoe pixel of Alice's corresponding pose.
# B is beige leather at toe, heel and sole; D is its shadow. S/M are bare
# skin in light/shadow. Dots preserve the daylight under a raised toe.
SHOE_PIXELS = {
    'swing': ('DMSSB', 'DSB', 'DBBB', 'BB'),
    'reach': ('DSS', 'DMSSB', 'DSSBB', 'BBB'),
    'raised_toe': ('DSSS.B', 'DMSSBB', 'DSBB', 'BB'),
    'planted': ('DSS', 'DSS', 'DMSSB', 'DBBBB'),
    'cross_front': ('DMSSBB', 'DMSSB', 'DSSB', 'DBBB', 'BB'),
    'cross_back': ('DMSS', 'DMSSB', 'DSSBB', 'DBBB', 'BBB'),
    'hidden': ('DMSSB', 'DSSB', 'BB'),
    'planted_toe': ('DSS', 'DSSB', 'DMSSB', 'DBBBB'),
}
# Far and near shoes in layer order, irrespective of which foot is leading.
SHOE_POSES = {
    7: ('reach', 'swing'), 8: ('raised_toe', 'swing'),
    9: ('planted', 'swing'), 10: ('cross_back', 'cross_front'),
    11: ('swing', 'raised_toe'), 12: ('hidden', 'planted_toe'),
    13: ('swing', 'cross_back'), 14: ('raised_toe', 'swing'),
}
SHOE_COLOURS = {'B':'#c5a68d', 'D':'#a5816c', 'S':'#ffead8', 'M':'#eab8a3'}


# Outer and inner edges of the trouser thighs, from the hip toward the knee.
# Rows end at each pose's own turn into the calf. Far leg comes first.
THIGHS = {
    7:  ((38, ((23,26),(23,27),(24,28),(24,28),(25,28),(26,29))),
         (38, ((19,22),(19,23),(19,23),(19,23),(19,22)))),
    8:  ((38, ((23,26),(23,27),(24,28),(24,28),(25,28),(26,29))),
         (38, ((19,22),(19,23),(20,24),(20,24),(20,23)))),
    9:  ((38, ((23,26),(23,27),(23,27),(24,27),(24,27))),
         (38, ((19,22),(19,23),(20,24),(20,24),(20,23),(21,23)))),
    10: ((37, ((23,26),(23,27),(23,27),(24,28),(24,28),(25,27))),
         (37, ((20,23),(20,24),(20,24),(21,25),(22,25)))),
    11: ((38, ((22,25),(23,26),(23,27),(23,27),(24,27),(24,26))),
         (38, ((20,23),(20,24),(20,24),(21,25),(21,25),(22,25),(22,25)))),
    12: ((38, ((21,24),(21,25),(21,25),(22,26),(23,26))),
         (38, ((19,22),(19,23),(20,24),(20,24),(20,23),(20,23)))),
    13: ((37, ((22,25),(22,26),(22,26),(23,27),(24,28),(25,28))),
         (37, ((19,22),(19,23),(20,24),(20,24),(20,24),(20,23),(20,23)))),
    14: ((38, ((23,26),(23,27),(24,28),(24,28),(25,28),(26,29))),
         (38, ((19,22),(19,23),(19,23),(19,23),(19,22)))),
}


def running_legs(row, tunic, belt):
    far, near = art.leg_plates(row)
    if row in (12,13):
        art.swing_sneaker(far, row)
    if row == 9:
        # Follow each shin back to its own thigh through the overlap. Keep
        # the one-pixel daylight between the ankles below this split.
        upper = art.over((far, near))
        for x, y in art.pixels(upper):
            if y <= 44:
                leg, other = (far, near) if x >= 24 else (near, far)
                leg.putpixel((x,y), upper.getpixel((x,y)))
                other.putpixel((x,y), (0,0,0,0))
    if row == 10:
        # Continue the ankle behind the crossing foot, including the hidden
        # centre of its shoe opening on row 51.
        draw = ImageDraw.Draw(far)
        for y, (left, right) in enumerate(((24,26), (24,26), (23,25), (23,25),
                                            (22,24), (22,24), (21,23), (19,22)), 44):
            draw.line((left,y,right,y), fill='white')
    if row == 11:
        draw = ImageDraw.Draw(far)
        draw.line((23,44,25,44), fill='white')
        draw.line((23,45,24,45), fill='white')
    if row == 12:
        # Bring the lifted thigh forward from inside Eris's slit, then
        # turn back at the knee to meet the existing lower leg.
        far.paste((0,0,0,0), (0,40,far.width,45))
        draw = ImageDraw.Draw(far)
        # Both edges of the three-pixel knee turn together into the shin.
        thigh = ((22,25), (22,25), (24,26), (25,27), (24,26))
        for y, (left, right) in enumerate(thigh, 40):
            draw.line((left,y,right,y), fill='white')
    if row == 13:
        # Follow the thigh from inside the tunic to the bent knee. Starting
        # directly above the outside of the knee leaves only a vertical stub.
        far.paste((0,0,0,0), (0,39,far.width,45))
        draw = ImageDraw.Draw(far)
        thigh = ((23,25), (23,26), (24,27), (25,28), (26,28), (25,27))
        for y, (left, right) in enumerate(thigh, 39):
            draw.line((left,y,right,y), fill='white')
    if row == 14:
        # Four-pixel calf and ankle along the swing, including the turn-up.
        draw = ImageDraw.Draw(near)
        for y, left in enumerate((17,16,15,14,13), 45):
            draw.line((left,y,left+3,y), fill='white')

    # The belt follows the torso even while the two hem panels swing.
    # Place both hips inside that fitted cross-section of Eris's tunic.
    hip_y = belt.getbbox()[1]
    waist = tunic.crop((0,hip_y,tunic.width,hip_y+1)).getbbox()
    waist_center = (waist[0] + waist[2] - 1) // 2
    legs = []
    for side, (mask, style) in enumerate(zip((far, near), SHOE_POSES[row])):
        shoe = SHOE_PIXELS[style]
        top, bottom = mask.getbbox()[1::2]
        shoe_y = bottom - len(shoe)
        # Leave bare ankle between the dark turn-up and the low-cut shoe.
        # The far foot on 12 is partly hidden behind the weight-bearing leg.
        cuff_y = shoe_y - (3 if style in ('hidden', 'reach') else 4)
        bent_knee = row == 13 and side == 0
        if bent_knee:
            cuff_y = shoe_y - 3
        if style == 'raised_toe':
            # Continue the diagonal across the two-pixel notch in the cuff.
            left = mask.crop((0,cuff_y,mask.width,cuff_y+1)).getbbox()[0]
            mask.putpixel((left-1,cuff_y), (255,255,255,255))
        result = art.blank()
        draw = ImageDraw.Draw(result)
        for y in range(top, bottom):
            xs = [x for x in range(mask.width) if mask.getpixel((x,y))[3]]
            left = xs[0]
            if y >= shoe_y:
                paint = shoe[y - shoe_y]
                assert [left+i for i, c in enumerate(paint) if c != '.'] == xs, (row, side, y)
                for i, c in enumerate(paint):
                    if c != '.':
                        draw.point((left+i,y), fill=SHOE_COLOURS[c])
            else:
                for x in xs:
                    if y < cuff_y:
                        colour = '#594650' if x == left or side == 0 else '#66525a'
                        if row in (12,13) and side == 0 and x == left:
                            colour = '#514047'
                    elif y == cuff_y:
                        colour = '#514047' if x == left else '#594650'
                    else:
                        colour = SHOE_COLOURS['M' if x == left else 'S']
                    draw.point((x,y), fill=colour)
        # A two-pixel diagonal crosses the exposed instep. Mirror its slant
        # relative to the ankle so it meets the leather on the turned foot.
        upper_y = shoe_y - 2
        upper = mask.crop((0,upper_y,mask.width,upper_y+1)).getbbox()
        lower = mask.crop((0,upper_y+1,mask.width,upper_y+2)).getbbox()
        if lower[0] < upper[0]:
            strap = (upper[0], min(upper[0]+1, lower[2]-1))
        else:
            strap = (upper[2]-1, max(upper[2]-2, lower[0]))
        draw.point((strap[0],upper_y), fill=SHOE_COLOURS['D'])
        draw.point((strap[1],upper_y+1), fill=SHOE_COLOURS['B'])
        hip = waist_center + (-1 if side else 1)
        join_left, _, join_end, _ = mask.crop((0,top,mask.width,top+1)).getbbox()
        assert hip_y < top
        assert all(tunic.getpixel((x,hip_y))[3] for x in range(hip-1,hip+2))
        for y in range(hip_y, top):
            t = (y - hip_y) / (top - hip_y)
            left = round((1-t)*(hip-1) + t*join_left)
            right = round((1-t)*(hip+1) + t*(join_end-1))
            draw.line((left,y,right,y), fill='#594650' if side else '#514047')
        start, thigh = THIGHS[row][side]
        assert hip_y <= start and start + len(thigh) <= cuff_y
        shadow, cloth = ('#594650', '#66525a') if side else ('#514047', '#594650')
        for y, (left, right) in enumerate(thigh, start):
            result.paste((0,0,0,0), (0,y,result.width,y+1))
            draw.line((left,y,right,y), fill=cloth)
            draw.point((left,y), fill=shadow)
        alpha = result.getchannel('A')
        widths = [alpha.crop((0,y,mask.width,y+1)).histogram()[255]
                  for y in (cuff_y-1, cuff_y, cuff_y+1)]
        assert len(set(widths)) == 1, (row, side, 'cuff', widths)
        ImageDraw.floodfill(alpha, next(iter(art.pixels(result))), 127)
        assert alpha.histogram()[255] == 0, (row, side, 'disconnected leg')
        legs.append(result)
    return legs


def split_tunic(layer, row, bob):
    back_dx, front_dx, lift = TUNIC[row]
    # Keep the placket, buckle and chest fitted. Below the start of the slit
    # the rear flap streams left; the short leading panel stays over the thigh.
    rear = layer.copy()
    rear.paste((0,0,0,0), (21,0,40,56))
    front = layer.copy()
    front.paste((0,0,0,0), (0,0,21,56))
    def panel(image, dx, dy):
        return art.bend(image, [(0,3,bob), (27,3,bob), (35,2,bob),
                                (40,2+dx,bob+dy), (55,2+dx,bob+dy)])
    return art.over([panel(rear, back_dx, lift), panel(front, front_dx, 0)])


def flowing_hair(standing_hair, row, bob):
    middle, curl, lift = HAIR[row]
    return art.bend(standing_hair, [(0,3,bob), (17,3,bob), (24,1,bob), (32,middle,bob),
                                    (40,curl,bob+lift), (55,curl,bob+lift)])


def moving_front_hair(standing_face, row, bob):
    head = standing_face.copy()
    for xy in CROWN_CURL:
        head.putpixel(xy, (0,0,0,0))
    curl = RUN_CURL[row]
    root = CROWN_CURL[0]
    assert curl[0] == root and all(x < root[0] for x, _ in curl[1:]), (row, curl)
    for source, target in zip(CROWN_CURL, curl, strict=True):
        colour = standing_face.getpixel(source)
        assert colour[3] == 255
        head.putpixel(target, colour)
    cheek, shoulder, tip, far_tip = SIDE_LOCKS[row]
    locks = art.blank()
    for box, anchors in (
        ((0,18,16,30), [(18,3,bob), (21,3+cheek,bob), (24,3+shoulder,bob),
                        (28,3+tip,bob-int(tip <= -4)), (29,3+tip,bob-int(tip <= -4))]),
        ((26,20,28,28), [(20,3,bob), (23,3,bob), (26,3+far_tip,bob), (27,3+far_tip,bob)]),
    ):
        lock = art.blank()
        lock.paste(head.crop(box), box[:2])
        head.paste((0,0,0,0), box)
        locks.alpha_composite(art.bend(lock, anchors))
    # The temple behind the near lock is revealed when it swings back.
    for y in range(18,21):
        head.putpixel((15,y), head.getpixel((16,y)))
    return art.over((art.place(head,3,bob), locks))


def pose_layers(row, standing):
    reference_head = art.frame(art.SRC / 'Elaina2head.png', row)
    bob = 1 + reference_head.getbbox()[1] - 8
    hair = flowing_hair(standing[0], row, bob)
    face = moving_front_hair(standing[7], row, bob)
    body_anchors = [(0,3,bob), (27,3,bob), (35,2,bob), (55,2,bob)]
    tunic = split_tunic(standing[4], row, bob)
    belt = art.bend(standing[6], body_anchors)
    far_leg, near_leg = running_legs(row, tunic, belt)
    return [hair, running_arm(row, False), far_leg, near_leg,
            tunic, art.bend(standing[5], body_anchors), belt, face,
            art.place(standing[8],3,bob), running_arm(row, True)]


def comparison(frames):
    board = Image.new('RGB', (976, 570), '#303540')
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype('msyh.ttc', 15)
    for i, sprite in enumerate(frames):
        row = i + 7
        reference = art.over([art.frame(art.SRC / name, row) for name in
                              ('身体部分_Orig.png','Elaina2legs.png','Elaina2head.png')])
        x, y = 79 + 128*(i % 7), 8 + 282*(i // 7)
        draw.text((x+33,y), f'{row:02}', font=font, fill='#e6e7ec')
        for line, (label, image) in enumerate((('伊蕾娜', reference), ('艾莉丝', sprite))):
            top = y + 24 + line*125
            if i % 7 == 0:
                draw.text((12,top+45), label, font=font, fill='#e6e7ec')
            tile = image.resize((80,112), art.NN)
            draw.rectangle((x,top,x+79,top+111), fill='#999ba6')
            board.paste(tile,(x,top),tile)
    board.save(HERE / '逐帧对照.png')


def main():
    names, standing = portrait()
    poses = {row: pose_layers(row, standing) for row in sorted(set(POSES))}
    frames = [art.over(poses[row]) for row in POSES]
    assert len({im.tobytes() for im in frames}) == 8
    parts = OUT / '图层'
    singles = OUT / '逐帧'
    parts.mkdir(parents=True, exist_ok=True)
    singles.mkdir(exist_ok=True)
    sheets = []
    for i, name in enumerate(names):
        sheet = art.atlas([poses[row][i] for row in POSES])
        sheet.save(parts / (name + '.png'))
        sheets.append(sheet)
    strip = art.atlas(frames)
    strip.save(OUT / '艾莉丝_07-19.png')
    art.ora(OUT / '艾莉丝_07-19.ora', names, sheets, strip)
    for row, image in enumerate(frames, 7):
        legs = art.frame(art.SRC / 'Elaina2legs.png', row)
        floor = legs.getbbox()[3] - 1
        box = (0,floor,40,floor+1)
        assert image.getbbox()[3] == floor+1
        assert image.crop(box).getchannel('A').tobytes() == legs.crop(box).getchannel('A').tobytes()
        image.save(singles / f'{row:02}.png')
    cards = [art.card(image) for image in frames]
    path = OUT / '艾莉丝跑步.gif'
    cards[0].save(path, save_all=True, append_images=cards[1:], loop=0,
                  duration=90, disposal=2, optimize=False)
    with Image.open(path) as gif:
        assert gif.n_frames == len(cards)
        for i, expected in enumerate(cards):
            gif.seek(i)
            assert gif.convert('RGB').tobytes() == expected.tobytes()
    comparison(frames)
    print('13 slots, 8 poses, 10 layers: source portrait, ORA, GIF and ground contacts verified.')


if __name__ == '__main__':
    main()
