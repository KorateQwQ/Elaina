"""把两套受击试拍的八幅原画对齐到腰点，供 KL 的死亡动画直接取帧。"""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from PIL import Image


HERE = Path(__file__).resolve().parent
ART = HERE / '最终成品'
OUT = HERE.parents[1] / 'Items/Armors'
FRAMES = ('捂腹', '直腿', '坠落1', '坠落2', '坠落3', '触地', '躺地', '侧躺')
SIZE = 64
PIVOT = SIZE // 2


def bake(swim):
    # 直接调用试拍的图层合成与镜像逻辑，不从 GIF 截帧，也不写回分层稿。
    swimsuit = run_path(str(ART / '伊蕾娜（泳装）/制作/受击场景/build.py'))
    scene = swimsuit['scene']
    if swim:
        art = scene['poses'](swimsuit['ROOT'], swimsuit['NAME'], swimsuit=True)
        art['直腿'] = swimsuit['straight']()
    else:
        art = scene['poses']()
        straight = run_path(str(ART / '伊蕾娜/制作/受击场景/straight.py'))
        art['直腿'] = straight['straight_pose'](scene)

    strip = Image.new('RGBA', (SIZE, SIZE * len(FRAMES)))
    scale = scene['SCALE']
    for i, name in enumerate(FRAMES):
        large, (x, y) = art[name]
        image = large.resize((large.width // scale, large.height // scale), Image.Resampling.NEAREST)
        assert image.resize(large.size, Image.Resampling.NEAREST).tobytes() == large.tobytes(), name
        assert not any(image.getchannel('A').histogram()[1:255]), name
        left, top, right, bottom = image.getbbox()
        assert max(x - left, y - top, right - x, bottom - y) < PIVOT, name
        if i >= FRAMES.index('触地'):
            assert bottom - y == 8, name
        strip.paste(image.crop((left, top, right, bottom)),
                    (PIVOT + left - x, i * SIZE + PIVOT + top - y))
    return strip


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for swim, folder in ((False, '新版身体'), (True, 'Swimsuit')):
        path = OUT / folder / 'Death.png'
        sheet = bake(swim)
        if not args.check:
            sheet.save(path)
        with Image.open(path) as source:
            assert source.mode == 'RGBA' and source.size == sheet.size and source.tobytes() == sheet.tobytes(), path
        print(f'{path}: {sheet.size}, {len(FRAMES)} 帧，逐像素一致')
