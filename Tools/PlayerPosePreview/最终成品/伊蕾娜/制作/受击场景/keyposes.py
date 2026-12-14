"""用定稿图层和三张局部像素稿合成屈膝、翻身、触地。所有坐标都是原画像素。"""
from pathlib import Path
from runpy import run_path

from PIL import Image


HERE = Path(__file__).resolve().parent
paint = run_path(str(HERE.parent / '坠地死亡/build.py'))
write_ora = run_path(str(HERE.parents[3] / '跑步研究/爱丽丝五帧审稿/build.py'))['ora']
SIZE = (64, 64)
WAIST = (32, 32)
PIVOTS = {'屈膝': (21, 34), '翻身': (29, 29), '触地': (30, 32)}
LAYERS = ['后发', '发结', '后摆', '远腿', '远鞋足', '近腿', '近鞋足', '腿带', '衣身', '手臂', '脸与前发']


def source_layers(root, folder, size, mirror=False):
    # 只取第一格。下落稿脚尖朝左，先镜像到场景朝向再套用手绘部件。
    layers = {}
    for path in sorted((root / folder / '图层').glob('*.png')):
        number = int(path.stem.split()[0])
        with Image.open(path) as source:
            assert source.width == size[0] and source.height % size[1] == 0, path
            sprite = source.convert('RGBA').crop((0, 0, *size))
        layers[number] = sprite.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if mirror else sprite
    return layers


def stack(size, *images, offset=(0, 0)):
    result = Image.new('RGBA', size)
    for layer in images:
        result.alpha_composite(layer, offset)
    return result


def draw(root, pose, swimsuit, ink):
    folder, source_size = {
        '屈膝': ('受击动作', (40, 56)),
        '翻身': ('坠落动作/持续下落', (56, 40)),
        '触地': ('坠地死亡', (56, 40)),
    }[pose]
    src = source_layers(root, folder, source_size, mirror=pose == '翻身')
    size = (56, 46) if pose == '翻身' else source_size
    part = paint['read_layers'](HERE / f'{pose}.pixels', size, ink)

    def original(*numbers, offset=(0, 0)):
        return stack(size, *(src[i] for i in numbers), offset=offset)

    art = {'远腿': part['远腿'], '近腿': part['近腿'],
           '远鞋足': part['远足' if swimsuit else '远靴'], '近鞋足': part['近足' if swimsuit else '近靴']}
    if swimsuit:
        art.update(发结=part['发结'], 腿带=part['腿带'])
    if pose == '屈膝':
        art['后发'] = part['后发']
        art['后摆'] = original(3 if swimsuit else 2, offset=(2, 1))
        art['衣身'] = original(7, 8, 9, 10, 11) if swimsuit else original(5, 6, 7)
        art['手臂'] = original(12, 13, 14) if swimsuit else original(8, 9, 10)
        head = (15, 16, 17, 18) if swimsuit else (11, 12, 13, 14)
        art['脸与前发'] = original(*head, offset=(-2, -2))
    elif pose == '翻身':
        if swimsuit:
            art['远腿'] = part['泳装远腿']
            art['近腿'] = part['泳装近腿']
        art['后发'] = part['后发']
        cloth = original(3 if swimsuit else 2)
        cloth.paste((0, 0, 0, 0), (0, 0, 13, size[1]))
        art['后摆'] = stack(size, cloth, part['罩衫尾' if swimsuit else '袍尾'])
        art['衣身'] = original(4, 8, 9, 10, 11) if swimsuit else original(3, 8, 9, 10, 11, 13)
        art['手臂'] = original(12, offset=(1, 2))
        head = (13, 14, 15) if swimsuit else (14, 15, 16)
        art['脸与前发'] = original(*head, offset=(-3, 1))
    else:
        art['后发'] = stack(size, src[1], part['发梢'])
        art['后摆'] = original(3 if swimsuit else 2)
        art['衣身'] = original(8, 9, 10, 11) if swimsuit else original(6, 7)
        art['手臂'] = original(12, 16) if swimsuit else original(8, 12)
        art['脸与前发'] = original(13, 14, 15) if swimsuit else original(9, 10, 11)

    x, y = PIVOTS[pose]
    offset = WAIST[0] - x, WAIST[1] - y
    return {key: stack(SIZE, art[key], offset=offset) for key in LAYERS if key in art}


def build(root, swimsuit, output=None):
    ink = paint['INK'].copy()
    if swimsuit:
        palette = run_path(str(root / '制作/build.py'))['INK']
        ink.update({key: palette[key] for key in 'WwnmKku'})
        ink.update(F=palette['R'], f=palette['r'], M=palette['K'], o=palette['o'])
    else:
        # 同一张稿里也画了泳装专用部件，常服不叠这些图层。
        ink.update(F=ink['R'], f=ink['u'], M=ink['v'], K=ink['k'], W=ink['i'])
    art = {pose: draw(root, pose, swimsuit, ink) for pose in PIVOTS}
    poses = {pose: stack(SIZE, *layers.values()) for pose, layers in art.items()}
    assert len({sprite.tobytes() for sprite in poses.values()}) == len(PIVOTS)
    for pose, sprite in poses.items():
        x0, y0, x1, y1 = sprite.getbbox()
        assert 0 < x0 < x1 < SIZE[0] and 0 < y0 < y1 < SIZE[1], pose
        assert not any(sprite.getchannel('A').histogram()[1:255]), pose
    assert poses['触地'].getbbox()[3] == WAIST[1] + 8
    if output is not None:
        def strip(images):
            result = Image.new('RGBA', (SIZE[0], SIZE[1] * len(poses)))
            for i, image in enumerate(images):
                result.paste(image, (0, i * SIZE[1]))
            return result

        keys = list(art['屈膝'])
        sheets = [strip(frame[key] for frame in art.values()) for key in keys]
        merged = strip(poses.values())
        output.parent.mkdir(exist_ok=True, parents=True)
        merged.save(output.with_suffix('.png'))
        write_ora(output.with_suffix('.ora'), keys, sheets, merged)
    return poses
