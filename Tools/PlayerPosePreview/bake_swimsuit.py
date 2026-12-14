"""从定稿的独立 PNG 烘焙游戏部件。--check 只比较正式资源的 RGBA。"""
import argparse
from pathlib import Path

from PIL import Image


HERE = Path(__file__).resolve().parent
ART = HERE / '最终成品/伊蕾娜（泳装）'
ARMOR = HERE.parents[1] / 'Items/Armors'
DEST = ARMOR / 'Swimsuit'
W, H = 40, 56
GROUPS = [('01', '01a', '02', '03', '04', '05'), ('06', '07'), ('08', '09', '10', '11'),
          ('12', '13'), ('12a',)]


def read(path):
    with Image.open(path) as image:
        return image.convert('RGBA')


def stack(parts, size):
    image = Image.new('RGBA', size)
    for part in parts:
        image.alpha_composite(part)
    return image


def layers(pose, height):
    parts = {p.stem.split()[0]: read(p) for p in sorted((ART / pose / '图层').glob('*.png'))}
    assert all(im.size == (W, height) and not any(im.getchannel('A').histogram()[1:255]) for im in parts.values())
    return parts


def airborne_parts(stand, run, leg_keys):
    # 常服 Elaina2legs 的 05 行与 08 行平移 (-3, -1) 后逐像素相同。
    # 只平移跑步腿和腿饰，保留直立的裙口、后发和肩位。
    parts = stand.copy()
    for key in leg_keys:
        leg = run[key].crop((0, H, W, 2 * H))
        parts[key] = Image.new('RGBA', (W, H))
        parts[key].paste(leg, (-3, -1))
        assert parts[key].getchannel('A').histogram() == leg.getchannel('A').histogram(), key
    return parts


def equipment_arms(standing, near=('12', '13'), far=('06', '07'), angle_frame=None):
    native = read(ARMOR / '新版身体/Elaina2body.png')
    result = Image.new('RGBA', native.size)
    # 原装备的五种普通持物方向保有各自的掌形。深色袖管换成裸臂，袖口用泳装罩衫的用色。
    colors = {bytes.fromhex(a): bytes.fromhex(b) for a, b in (
        ('2d2934', 'd8a08b'), ('3e3847', 'edc1ad'), ('4e4659', 'fee9dd'),
        ('978b9a', 'bda9bc'), ('b0a5b3', 'd9c8d6'), ('c9c0cc', 'eee3e9'))}
    for front, col, row, keys in [(True, 2, 0, near), (False, 2, 2, far)]:
        dressed = stack([standing[k] for k in keys], (W, H))
        template = native.crop((col * W, row * H, (col + 1) * W, (row + 1) * H))
        base = template.getbbox()
        for x in range(2, 9):
            for y in range(4):
                # 第 7/8 列分别是近/远臂的四档伸展，前七列按原版上下半张选臂。
                cell_is_front = x == 7 if x >= 7 else y < 2
                if cell_is_front != front:
                    continue
                dest = (x * W, y * H)
                old = native.crop((*dest, dest[0] + W, dest[1] + H))
                box = old.getbbox()
                if not box:
                    # 原装备把步态手画在独立层。飞毯/浮水等动作也会单独选到这些复合臂槽。
                    if 3 <= x <= 6 and y in (1, 3):
                        result.paste(dressed, dest)
                    continue
                if x >= 7 or (front and (x, y) == (2, 0)) or (not front and y == 2):
                    # 保留定稿的袖口和掌形，让肘部随原装备四档伸展收短。
                    left, top, right, bottom = dressed.getbbox()
                    sleeve = dressed.crop((left, top, right, bottom))
                    height = sleeve.height + (box[3] - box[1]) - (base[3] - base[1])
                    sleeve = sleeve.resize((sleeve.width, height), Image.Resampling.NEAREST)
                    result.paste(sleeve, (dest[0] + left + box[0] - base[0], dest[1] + top + box[1] - base[1]))
                elif angle_frame is not None:
                    result.paste(angle_frame(dressed, template, old), dest)
                else:
                    for px in range(box[0], box[2]):
                        for py in range(box[1], box[3]):
                            r, g, b, a = old.getpixel((px, py))
                            rgb = bytes((r, g, b))
                            if a:
                                old.putpixel((px, py), (*colors.get(rgb, rgb), a))
                    result.paste(old, dest)
    return result


def build():
    stand = layers('立绘', H)
    run = layers('跑步', H * 13)
    seat = layers('坐姿', H)
    order = (ART / '坐姿/绘制顺序.txt').read_text(encoding='utf-8-sig').splitlines()
    assert [s.split()[0] for s in order] == [*GROUPS[0], '@远臂', *GROUPS[2], '12a', '@头部', '@近臂']
    atlas = Image.new('RGBA', (len(GROUPS) * W, H * 20))
    head = Image.new('RGBA', (W, H * 20))
    portrait = Image.new('RGBA', head.size)
    for row in range(20):
        parts = stand if row < 7 else {k: im.crop((0, (row - 7) * H, W, (row - 6) * H)) for k, im in run.items()}
        head.paste(parts['14'], (0, row * H))
        portrait.paste(stack([parts[k] for k in ('01', '01a', '14')], (W, H)), (0, row * H))
        if 0 < row < 5:
            continue
        if row == 5:
            parts = airborne_parts(stand, run, ('03', '04', '05'))
        elif row == 6:
            parts = seat
        used = set()
        for col, keys in enumerate(GROUPS):
            if row == 6 and col in (1, 3):
                continue
            atlas.paste(stack([parts[k] for k in keys], (W, H)), (col * W, row * H))
            used.update(keys)
        assert used == set(parts) - {'14'}

    # 检查重排后的肩带与袖口遮挡，并与美术成图逐像素比对全部 13 个播放时隙。
    for folder, name, rows in [('立绘', '伊蕾娜_泳装.png', [0]), ('跑步', '伊蕾娜_泳装_07-19.png', range(7, 20)),
                               ('坐姿', '伊蕾娜_泳装_坐姿身体.png', [6])]:
        ref = read(ART / folder / name)
        for i, row in enumerate(rows):
            cells = [atlas.crop((x * W, row * H, (x + 1) * W, (row + 1) * H)) for x in range(len(GROUPS))]
            if row != 6:
                cells.append(head.crop((0, row * H, W, (row + 1) * H)))
            assert stack(cells, (W, H)).tobytes() == ref.crop((0, i * H, W, (i + 1) * H)).tobytes(), (name, row)
    # 双腿随罩衫后摆一起在远臂之前提交。装备腿槽仍负责隐藏原版皮肤和裤子。
    return {'Pose': atlas, 'Head': head, 'Portrait': portrait, 'Arms': equipment_arms(stand), 'Legs': Image.new('RGBA', head.size)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    check = parser.parse_args().check
    for name, image in build().items():
        path = DEST / f'{name}.png'
        if not check:
            DEST.mkdir(exist_ok=True)
            image.save(path)
        saved = read(path)
        assert saved.size == image.size and saved.tobytes() == image.tobytes(), path
    print('泳装正式资源与定稿一致。')
