"""从纱路定稿烘焙 KL 基础动作、装备手臂和测试时装图标。--check 仅读回对照。"""
import argparse

from PIL import Image

from bake_swimsuit import ARMOR, HERE, H, W, airborne_parts, equipment_arms, read, stack


ART = HERE / '最终成品/桐间纱路'
STAND, RUN, SEAT = '立绘', '跑步', '坐姿动作/内八'
HEAD = ('13', '14', '15', '16')
UPRIGHT = [('01', '02'), ('03',), tuple(f'{i:02}' for i in range(4, 12)), ('12',)]
SEATED = [tuple(f'{i:02}' for i in range(1, 8)), ('08',), ('09', '10', '11'), ('12',)]


def arm_axis(native):
    # 原装备只提供肩到掌的方向与长度。变换的是纱路自己的泡袖、手和腕饰。
    pixels = [(complex(x + .5, y + .5), native.getpixel((x, y)))
              for x in range(W) for y in range(H) if native.getpixel((x, y))[3]]
    palm = [p for p, c in pixels if c[:3] in ((254, 233, 221), (216, 160, 139))]
    hand = sum(palm) / len(palm)
    reach = max(abs(p - hand) for p, _ in pixels)
    cap = [p for p, _ in pixels if abs(p - hand) >= reach - 1.5]
    return sum(cap) / len(cap), hand


def raised_arm(dressed, template, target):
    shoulder, hand = arm_axis(template)
    to_shoulder, to_hand = arm_axis(target)
    inverse = (hand - shoulder) / (to_hand - to_shoulder)
    move = shoulder - inverse * to_shoulder
    return dressed.transform((W, H), Image.Transform.AFFINE,
        (inverse.real, -inverse.imag, move.real, inverse.imag, inverse.real, move.imag), Image.Resampling.NEAREST)


def build():
    sources = {pose: {f.stem.split()[0]: read(f) for f in (ART / pose / '图层').glob('*.png')}
               for pose in (STAND, RUN, SEAT)}
    refs = {STAND: read(ART / STAND / '桐间纱路.png'), RUN: read(ART / RUN / '桐间纱路_07-19.png'),
            SEAT: read(ART / SEAT / '桐间纱路_向右坐姿_内八.png')}
    atlas = Image.new('RGBA', (W * 4, H * 20))
    head = Image.new('RGBA', (W, H * 20))
    portrait = Image.new('RGBA', head.size)
    for row in range(20):
        pose = RUN if row >= 7 else SEAT if row == 6 else STAND
        frame = row - 7 if pose == RUN else 0
        rect = (0, frame * H, W, (frame + 1) * H)
        parts = {key: im.crop(rect) for key, im in sources[pose].items()}
        order = SEATED if pose == SEAT else UPRIGHT
        assert sorted(key for group in [*order, HEAD] for key in group) == sorted(parts)
        cells = [stack([parts[k] for k in keys], (W, H)) for keys in order]
        face = stack([parts[k] for k in HEAD], (W, H))
        assert stack([*cells, face], (W, H)).tobytes() == refs[pose].crop(rect).tobytes(), (pose, row)
        head.paste(face, (0, row * H))
        portrait.paste(stack([parts['01'], parts['02'], face], (W, H)), (0, row * H))
        if row == 5:
            air = airborne_parts(sources[STAND], sources[RUN], ('04', '05'))
            cells = [stack([air[k] for k in keys], (W, H)) for keys in order]
        if row == 0 or row >= 5:
            for col, image in enumerate(cells):
                atlas.paste(image, (W * col, H * row))

    stand = sources[STAND]
    arms = equipment_arms(stand, ('12',), ('03',), raised_arm)
    outfit = stack([stand[f'{i:02}'] for i in range(6, 12)], (W, H))
    outfit = outfit.crop(outfit.getbbox())
    icon = Image.new('RGBA', (outfit.width + 2, outfit.height + 2))
    icon.paste(outfit, (1, 1))
    assert icon.size == (23, 22)
    return {'Syaro/Pose': atlas, 'Syaro/Head': head, 'Syaro/Portrait': portrait, 'Syaro/Arms': arms,
            'Syaro/Legs': Image.new('RGBA', head.size), 'SyaroTestCostume': icon}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    check = parser.parse_args().check
    for name, image in build().items():
        path = ARMOR / f'{name}.png'
        if not check:
            path.parent.mkdir(exist_ok=True)
            image.save(path)
        saved = read(path)
        assert saved.size == image.size and saved.tobytes() == image.tobytes(), path
    print('纱路的立绘、13 个跑步时隙与内八坐姿定稿逐像素一致。')
