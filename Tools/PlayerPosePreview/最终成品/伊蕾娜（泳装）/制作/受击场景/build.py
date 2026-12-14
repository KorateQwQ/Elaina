"""从泳装像素稿和常服定稿图层导出六张动作与两个场景。--from-layers 保留手改 PNG。"""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT.parent / '伊蕾娜'
NAME = '伊蕾娜_泳装'
HURT, FALL, LAND = '受击动作', '坠落动作/持续下落', '坠地死亡'
OUT = ROOT / '受击场景'
stand = run_path(str(HERE.parent / 'build.py'))
read = stand['read_rgba']
paint = run_path(str(BASE / '制作/坠地死亡/build.py'))['read_layers']
cycle = run_path(str(BASE / '制作/坠落动作/build_cycle.py'))
broom = run_path(str(BASE / '制作/受击场景/broom.py'))
scene = broom['ground']
ora = run_path(str(ROOT.parents[1] / '跑步研究/爱丽丝五帧审稿/build.py'))['ora']


def original(folder, index, number):
    path, = (BASE / folder / '图层').glob(f'{number:02} *.png')
    sheet = read(path)
    height = 56 if folder == HURT else 40
    assert sheet.height >= (index + 1) * height
    return sheet.crop((0, index * height, sheet.width, (index + 1) * height))


def hurt(index):
    layers = paint(HERE / '捂腹.pixels', (40, 56), stand['INK'])
    for i, name in [(1, '01 后发'), (10, '14 捂腹的近手'), (11, '15 面部与颈部'),
                    (12, '16 眉眼'), (13, '17 前发与呆毛'), (14, '18 鬓发与金环')]:
        layers[name] = original(HURT, index, i)
    return layers


def fall(phase):
    layers = paint(HERE / '下落.pixels', (56, 40), stand['INK'])
    for i, name in [(1, '01 后发'), (14, '13 面部与眉眼'), (15, '14 前发与呆毛'), (16, '15 鬓发与金环')]:
        layers[name] = original(FALL, phase, i)
    for i, name in [(4, '05 远腿与裸足'), (6, '06 近腿与裸足')]:
        layers[name].alpha_composite(original(FALL, phase, i))
    if phase:
        # 发结沿后发弧线移动。罩衫外角迟半拍翻起，贴身的肩、腕和腰不漂移。
        shift = -1 if phase == 1 else 1
        bows = Image.new('RGBA', (56, 40))
        bows.paste(layers['02 粉色发结'], (shift, shift))
        layers['02 粉色发结'] = bows
        bands = [(35, 40, -1), (40, 45, -2), (45, 55, -1)] if phase == 1 else [
            (40, 45, 1), (45, 49, -1), (49, 55, -2)]
        layers['03 罩衫后摆'] = cycle['bend_columns'](layers['03 罩衫后摆'], bands)
        layers['09 荷叶裙边'] = cycle['skirt'](layers['09 荷叶裙边'], phase)
    return layers


def landed(index):
    pose = ('躺地', '侧躺')[index]
    layers = paint(HERE / f'{pose}.pixels', (56, 40), stand['INK'])
    for i, name in [(1, '01 后发'), (9, '13 面部与颈部'), (10, '14 眉眼'),
                    (11, '15 前发与发环'), (12, '16 近掌')]:
        layers[name] = original(LAND, index, i)
    return layers


def straight():
    """泳装直腿击飞姿势；复用泳装衣身和头部图层，重画伸直的裸腿。"""
    keys = scene['keys']
    src = keys['source_layers'](ROOT, LAND, (56, 40))
    legs = paint(HERE / '直腿.pixels', (64, 48), stand['INK'])
    # 单独检查两条腿，避免另一条腿或后摆遮住断开的脚踝。
    for name, root in [('远腿', (38, 29)), ('近腿', (38, 33))]:
        mask = legs[name].getchannel('A')
        assert mask.getpixel(root) and mask.getbbox()[2] > 53, name
        ImageDraw.floodfill(mask, root, 0)
        assert not mask.getbbox(), f'{name}轮廓断开：{mask.getbbox()}'
    body = keys['stack']((64, 48), src[1], src[2], src[3], src[4],
                         legs['远腿'], legs['近腿'], legs['腿带'],
                         *(src[i] for i in range(8, 17)))
    scale = scene['SCALE']
    return body.resize((64 * scale, 48 * scale), Image.Resampling.NEAREST), (30, 32)


def rider(hat):
    seat = ROOT / '坐姿'
    parts = {p.stem: read(p) for p in (seat / '图层').glob('*.png')}
    idle = {p.stem.split()[0]: read(p) for p in (ROOT / '立绘/图层').glob('*.png')}
    slots = {'@远臂': ('06', '07'), '@头部': ('14',), '@近臂': ('12', '13')}
    parts.update({slot: stand['alpha_stack']([idle[k] for k in keys]) for slot, keys in slots.items()})
    order = (seat / '绘制顺序.txt').read_text(encoding='utf-8-sig').splitlines()
    assert set(order) == parts.keys()
    sprite = stand['alpha_stack']([parts[name] for name in order])
    sprite.alpha_composite(hat, (4, 1))
    # 原场景以 (47,40) 为锚，杆顶位于局部 y=44。泳装坐骨为 (19,44)。
    ride = Image.new('RGBA', (90, 56))
    ride.paste(sprite, (28, 0))
    return ride


def export(folder, title, names, from_layers):
    dest = ROOT / folder
    directory = dest / '图层'
    size = (40, 56) if folder == HURT else (56, 40)
    width, height = size
    sheet_size = width, height * len(names)
    if from_layers:
        sheets = {p.stem: read(p) for p in sorted(directory.glob('*.png'))}
        if not sheets:
            raise FileNotFoundError(directory)
    else:
        directory.mkdir(parents=True, exist_ok=True)
        make_pose = {HURT: hurt, FALL: fall, LAND: landed}[folder]
        poses = [make_pose(i) for i in range(len(names))]
        assert all(p.keys() == poses[0].keys() for p in poses)
        sheets = {}
        for key in sorted(poses[0]):
            sheet = Image.new('RGBA', sheet_size)
            for i, pose in enumerate(poses):
                assert pose[key].size == size
                sheet.paste(pose[key], (0, i * height))
            sheets[key] = sheet
            sheet.save(directory / f'{key}.png')
    merged = Image.new('RGBA', sheet_size)
    for key, sheet in sheets.items():
        assert sheet.size == sheet_size and not any(sheet.getchannel('A').histogram()[1:255]), key
        merged.alpha_composite(sheet)
    ora(dest / f'{NAME}_{title}.ora', list(sheets), list(sheets.values()), merged)
    if len(names) > 1:
        merged.save(dest / f'{NAME}_{title}.png')
    frames = []
    for i, name in enumerate(names):
        frame = merged.crop((0, i * height, width, (i + 1) * height))
        assert frame.getbbox() and (folder == FALL or frame.getbbox()[3] == height)
        path = dest / f'{name}.png'
        path.parent.mkdir(exist_ok=True)
        frame.save(path)
        frames.append(frame)
    assert len({f.tobytes() for f in frames}) == len(names)
    return frames


def review(hit, air, ground):
    board = Image.new('RGB', (190, 106), '#394851')
    board.paste(hit, (10, 2), hit)
    cards = []
    for i, frame in enumerate(air):
        card = Image.new('RGB', (62, 46), '#394851')
        card.paste(frame, (3, 3), frame)
        cards.append(card.resize((372, 276), Image.Resampling.NEAREST))
        board.paste(frame, (3 + 62 * i, 62), frame)
    for i, frame in enumerate(ground):
        board.paste(frame, (64 + 63 * i, 18), frame)
    board.paste('#728080', (0, 58, 190, 59))
    board.resize((board.width * 7, board.height * 7), Image.Resampling.NEAREST).save(OUT / '泳装动作对照.png')
    cards[0].save(ROOT / FALL / f'{NAME}_持续下落.gif', save_all=True, append_images=cards[1:],
                  duration=cycle['FRAME_MS'], loop=0, disposal=1)


def main(from_layers):
    OUT.mkdir(exist_ok=True)
    hit, = export(HURT, '向右受击_捂腹', [f'{NAME}_向右受击_捂腹'], from_layers)
    air = export(FALL, '持续下落', ['逐帧/01', '逐帧/02', '逐帧/03'], from_layers)
    ground = export(LAND, '倒地', [f'{NAME}_躺地', f'{NAME}_侧躺'], from_layers)
    review(hit, air, ground)
    scenes()


def scenes():
    poses = scene['poses'](ROOT, NAME, swimsuit=True, export_to=OUT / f'{NAME}_受击关键帧')
    scene['ground'](OUT / f'{NAME}_重击与坠地.gif', poses)
    launch_poses = dict(poses)
    launch_poses['直腿'] = straight()
    prop, hat = broom['props']()
    assets = [broom['enlarge'](image) for image in (rider(hat), prop, hat)]
    launch_out = OUT / f'{NAME}_骑扫帚捂腹击飞试拍.gif'
    broom['flight'](launch_out, *assets, launch_poses, launch=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--from-layers', action='store_true')
    mode.add_argument('--scenes-only', action='store_true', help='只导出受击场景和三张关键帧')
    args = parser.parse_args()
    if args.scenes_only:
        scenes()
    else:
        main(args.from_layers)
