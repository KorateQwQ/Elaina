"""常服直腿击飞试拍，保留原版动图和关键帧。"""
from pathlib import Path
from runpy import run_path

from PIL import Image


def straight_pose(scene):
    here = Path(__file__).parent
    keys = scene['keys']
    src = keys['source_layers'](scene['ROOT'], '坠地死亡', (56, 40))
    legs = keys['paint']['read_layers'](here / '直腿试拍.pixels', (64, 48))
    body = keys['stack']((64, 48), src[1], src[2], *legs.values(),
                         src[6], src[7], src[8], src[9], src[10], src[11], src[12])
    scale = scene['SCALE']
    return body.resize((64 * scale, 48 * scale), Image.Resampling.NEAREST), (30, 32)


def main():
    scene = run_path(str(Path(__file__).with_name('build.py')))
    art = scene['poses']()
    art['直腿'] = straight_pose(scene)
    scene['ground'].__globals__['GROUND'] = (
        (1, '捂腹', 0), (5, '直腿', -52), (7, '直腿', -32), (9, '直腿', -15),
        (12, '直腿', -5), (15, '直腿', 0), (26, '直腿', 6),
    )
    scene['ground'](scene['OUT'].with_name('伊蕾娜_重击直腿试拍.gif'), art)


if __name__ == '__main__':
    main()
