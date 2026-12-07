"""Export all thirteen right-facing run slots from the reviewed native plates."""
from shutil import copyfile

from PIL import Image, ImageDraw, ImageFont

import build as art


OUT = art.HERE / '完整循环'
ROWS = range(7, 20)
POSES = (7, 8, 9, 10, 11, 12, 13, 14, 9, 10, 11, 12, 13)
FRAME_MS = 90


def comparison(elaina, alice):
    board = Image.new('RGB', (1048, 796), '#27303e')
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype('msyh.ttc', 17)
    for block, start in enumerate((0, 7)):
        top = 8 + block * 394
        for line, (label, frames) in enumerate((('伊蕾娜', elaina), ('爱丽丝', alice))):
            y = top + 32 + line * 178
            draw.text((12, y + 72), label, font=font, fill='#e8edf0')
            for column, sprite in enumerate(frames[start:start + 7]):
                x = 90 + column * 138
                if line == 0:
                    draw.text((x + 49, top), f'{7 + start + column:02}', font=font, fill='#e8edf0')
                draw.rectangle((x, y, x + 119, y + 167), fill=art.PREVIEW_BG)
                enlarged = sprite.resize((120, 168), art.NN)
                board.paste(enlarged, (x, y), enlarged)
    board.save(OUT / '十三帧对照.png')


def main():
    master, names = art.master()
    face = art.portrait_face()
    neutral = art.frame(art.SRC / 'Elaina2head.png', 7)
    drawings = {pose: art.make(pose, master, face, neutral) for pose in sorted(set(POSES))}
    records = [drawings[pose] for pose in POSES]
    alice = [art.over([plates[i] for i in art.PAINT_ORDER]) for plates in records]
    elaina = []
    for row, pose, sprite in zip(ROWS, POSES, alice, strict=True):
        body, legs, head = [
            art.frame(art.SRC / name, row)
            for name in ('身体部分_Orig.png', 'Elaina2legs.png', 'Elaina2head.png')
        ]
        reference = art.over([body, legs, head])
        if row != pose:
            assert reference.tobytes() == elaina[pose - 7].tobytes(), row
            for source, offset in ((art.SRC / 'Elaina2legs.png', 0), (art.SRC / 'Elaina2head.png', 0),
                                   (art.ARM / '近臂_补全.png', 7), (art.ARM / '远臂_补全.png', 7)):
                assert art.frame(source, row - offset).tobytes() == art.frame(source, pose - offset).tobytes(), row
        if row in art.ROWS:
            with Image.open(art.OUT / f'{row:02}.png') as reviewed:
                assert sprite.tobytes() == reviewed.convert('RGBA').tobytes(), row
        assert art.colours(sprite, {'81c5e3', '457a9b'}) == art.colours(head, {'575aad', '9296fd'}), row
        bob = head.getbbox()[1] - neutral.getbbox()[1]
        coat = drawings[pose][7]
        _, _, _, hem, hem_y = art.DRAPE[pose]
        rear, front = art.moving_coat_panels(master[7], bob, hem, hem_y, art.CLOTH_SWING[pose][0])
        assert front.getbbox()[3] == master[7].getbbox()[3] + bob, (row, 'front hem length')
        # Check the swing on the full drawing, including cloth hidden by the knee.
        lean = []
        for panel in (rear, front):
            waist_span = panel.crop((0, 33 + bob, panel.width, 34 + bob)).getbbox()
            hem_span = panel.crop((0, 43 + bob, panel.width, 44 + bob)).getbbox()
            lean.append((waist_span[0] + waist_span[2] - hem_span[0] - hem_span[2]) / 2)
        left, right = lean
        assert 0 < right <= 3 and left > right, (row, 'coat lean', left, right)
        skirt = drawings[pose][6]
        stride = art.over(drawings[pose][3:5])
        for point in art.pixels(front):
            if point[1] < skirt.getbbox()[3]:
                continue
            leg_pixel = stride.getpixel(point)
            if leg_pixel[3]:
                assert coat.getpixel(point)[3] == 0 and sprite.getpixel(point) == leg_pixel, (row, point)
            else:
                assert coat.getpixel(point) == front.getpixel(point), (row, 'missing hem pixel', point)
        for y in range(skirt.getbbox()[1], skirt.getbbox()[3]):
            skirt_edge = skirt.crop((0, y, 40, y + 1)).getbbox()[2]
            coat_edge = coat.crop((0, y, 40, y + 1)).getbbox()[2]
            assert skirt_edge <= coat_edge, (row, 'exposed forward pleat', y)
        tie = drawings[pose][8]
        knot = (0, 27 + bob, 40, 29 + bob)
        assert tie.crop(knot).tobytes() == master[8].crop((0, 27, 40, 29)).tobytes(), row
        previous = None
        for y in range(27 + bob, tie.getbbox()[3]):
            xs = [x for x in range(40) if tie.getpixel((x, y))[3]]
            assert xs and len(xs) == xs[-1] - xs[0] + 1, (row, 'tie width', y)
            if previous:
                assert xs[0] <= previous[-1] + 1 and previous[0] <= xs[-1] + 1, (row, 'tie gap', y)
            previous = xs
        edges = [next(x for x in range(40) if sprite.getpixel((x, y + bob))[3])
                 for y in (19, 20, 21)]
        assert edges[1] >= min(edges[0], edges[2]), (row, 'temple silhouette', edges)
        # Each thigh must emerge directly below the skirt, including the
        # rearward coat swing on 11/17. Checking the shoe alone missed this.
        top = legs.getbbox()[1]
        assert skirt.getbbox()[3] == top, row
        for x in range(legs.width):
            if any(part.getpixel((x, top))[3] for part in drawings[pose][3:5]):
                assert skirt.getpixel((x, top - 1))[3], (row, x)
        if pose in (10, 11):
            drawn_legs = art.over(drawings[pose][3:5])
            roots = [x for x in range(40) if drawn_legs.getpixel((x, top))[3]]
            # The swept front panel may hide the middle of the skirt. The
            # previously fitted thigh roots stay centred on the same hip.
            assert abs((min(roots) + max(roots)) / 2 - 22) <= 0.5, row
            footwear = {*art.SOCK.values(), *art.SHOE.values()}
            for original, fitted in zip(art.leg_plates(pose), drawings[pose][3:5]):
                sock_top = min(y for x, y in art.colours(original, footwear))
                lower_leg = (0, sock_top, original.width, original.height)
                assert fitted.crop(lower_leg).tobytes() == original.crop(lower_leg).tobytes(), row
                assert art.colours(fitted, footwear) == art.colours(original, footwear), row
        assert sprite.getbbox()[3] == legs.getbbox()[3], row
        floor = legs.getbbox()[3] - 1
        sole = (0, floor, 40, floor + 1)
        assert sprite.crop(sole).getchannel('A').tobytes() == legs.crop(sole).getchannel('A').tobytes(), row
        elaina.append(reference)

    assert len({sprite.tobytes() for sprite in alice}) == 8
    OUT.mkdir(exist_ok=True)
    sheets = [art.atlas([plates[i] for plates in records]) for i in art.PAINT_ORDER]
    strip = art.atlas(alice)
    strip.save(OUT / '爱丽丝_07-19.png')
    art.ora(OUT / '爱丽丝_07-19.ora', art.layer_names(names), sheets, strip)
    for row, sprite in zip(ROWS, alice):
        sprite.save(OUT / f'{row:02}.png')

    cards = [art.card(im, art.PREVIEW_BG, art.GROUND) for im in alice]
    path = OUT / '爱丽丝跑步.gif'
    cards[0].save(path, save_all=True, append_images=cards[1:], duration=FRAME_MS,
                  loop=0, disposal=2, optimize=False)
    with Image.open(path) as gif:
        assert gif.n_frames == len(ROWS) and gif.info['loop'] == 0
        for i, expected in enumerate(cards):
            gif.seek(i)
            assert gif.info['duration'] == FRAME_MS and gif.convert('RGB').tobytes() == expected.tobytes()
    comparison(elaina, alice)
    final = art.HERE.parents[1] / '最终成品/天童爱丽丝/跑步'
    (final / '逐帧').mkdir(parents=True, exist_ok=True)
    (final / '图层').mkdir(exist_ok=True)
    for filename in ('爱丽丝_07-19.png', '爱丽丝_07-19.ora', '爱丽丝跑步.gif'):
        copyfile(OUT / filename, final / filename)
    for row in ROWS:
        filename = f'{row:02}.png'
        copyfile(OUT / filename, final / '逐帧' / filename)
    for name, sheet in zip(art.layer_names(names), sheets, strict=True):
        sheet.save(final / '图层' / (name + '.png'))
    print('07–19: 13 slots, 8 drawings, original five matched; ORA, GIF, eyes and soles verified.')


if __name__ == '__main__':
    main()
