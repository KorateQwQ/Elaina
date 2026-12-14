"""导出泳装坐姿部件，或用手改的独立 PNG 重组 ORA。"""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo


HERE = Path(__file__).resolve().parent
CHARACTER = HERE.parents[1]
POSE = CHARACTER.parents[1]
STAND = CHARACTER / '立绘'
OUT = CHARACTER / '坐姿'
NAME = '伊蕾娜_泳装_坐姿身体'
standing_art = run_path(str(HERE.parent / 'build.py'))
paint, over, read = (standing_art[key] for key in ('strokes', 'alpha_stack', 'read_rgba'))
ora = run_path(str(POSE / '跑步研究/桐间纱路/run.py'))
SIZE = standing_art['CANVAS']
SEAT = (19, 44)  # 扫帚杆上缘在角色画布中的位置，坐骨在前一行。


def redraw_below(layer, y, rows):
    result = layer.copy()
    result.paste((0, 0, 0, 0), (0, y, *SIZE))
    return paint(y, rows, result)


def seated_layers(standing, names):
    parts = {name.split(' ', 1)[0]: layer for name, layer in standing.items()}

    # 身后的罩衫在椅沿折下来，离座的一角比贴在臀下的布长。
    parts['02'] = paint(30, [
        (15, 'zmmmmmmmzz'), (14, 'mmnnmmmmmzz'), (13, 'mnnnmmmmmmzz'),
        (13, 'nnnmmmmmmmzzzz'), (12, 'mnnmmmmmmzzzzmm'), (12, 'nnmmmmmmzzmmmnnm'),
        (11, 'wnnmmmmzzmmnnnwwm'), (11, 'nnmmmzzmmnnnwmmnnm'),
        (10, 'wnmmzzmnnnwwmmmmnnm'), (10, 'nnmmmnnnwwnmmzzmmnn'),
        (9, 'wnmmnnwwnmmzzzmmnnm'), (9, 'nnmnnwnmmmzz..mmnm'),
        (9, 'mnwnnnmmm'), (9, 'mnwnnmm'), (10, 'nwnmm'), (10, 'nwnm'), (11, 'nm'),
    ])

    # 以常服坐姿的双膝和踝为落点。远膝在右，近腿下缘压住座面。
    # 两个脚背各从自己的踝往趾尖转面，阴影只放在膝弯、足跟和趾腹。
    parts['03'] = paint(35, [
        (21, 'sspuu'), (21, 'sppuuPPu'), (21, 'sppuuPPPP'), (22, 'sppuuPPPu'),
        (23, 'sspuPPPu'), (25, 'spuPPu'), (26, 'puPPu'), (26, 'puPP'),
        (26, 'puPP'), (27, 'uPP'), (27, 'uPP'), (27, 'uPP'), (27, 'uP'),
        (27, 'uP'), (27, 'uPP'), (27, 'puPP'), (29, 'uPp'),
    ])
    parts['04'] = paint(36, [
        (17, 'sspuu'), (16, 'sspuuPPu'), (16, 'spuuPPPPPu'), (16, 'puPPPPPPPP'),
        (16, 'spuPPPPPPu'), (16, 'spuuppuPPP'), (16, 'ssppuuppPP'), (17, 'sppppuuPP'),
        (22, 'uPP'), (21, 'uPPP'), (21, 'uPP'), (21, 'uP'), (20, 'puP'),
        (20, 'uPPP'), (21, 'uPPp'),
    ])
    # 黑带绕在近侧大腿上，随大腿前伸而斜转，后半圈藏在荷叶边下。
    parts['05'] = paint(38, [(23, 'wKW'), (22, 'nkw'), (21, 'nkw'), (20, 'mKn')])

    parts['08'] = redraw_below(parts['08'], 35, [(17, 'puPPPPuu'), (16, 'ppuPPPPPuu'),
                                                  (16, 'sppuPPPPPu'), (17, 'sppuuuup')])
    # 裙后贴座，前片搭在抬起的大腿上。黑色滚边沿每个褶尖分别收口。
    parts['09'] = paint(35, [
        (17, 'nwwWwnnm'), (16, 'nwwWWwwnwWw'), (15, 'mwwWWWwnWWwmK'),
        (14, 'nwwWwnWWnKk'), (14, 'nwnwmKwnK'), (14, 'mwwwnwKk'), (14, 'nwWwnKm'),
        (14, 'mwnwKn'), (15, 'mKkk'),
    ])
    parts['11'] = paint(31, [(15, 'nw'), (15, 'nw'), (15, 'mw'), (14, 'mnw'), (14, 'nw'),
                             (13, 'mnw'), (13, 'nw'), (12, 'mnw'), (11, 'mnw'), (10, 'mnw'),
                             (10, 'nw'), (10, 'nw'), (10, 'nw'), (11, 'n')])

    return {name: parts[name.split(' ', 1)[0]] for name in names}


def prepare_preview(standing, folder):
    # 仅在测试目录给通用手臂的同形槽换上站姿原袖和原掌。选帧、旋转和前后遮挡交给 tML。
    native = read(standing_art['ARMOR'] / 'Elaina2body.png')
    clothes = {key.split(' ')[0]: image for key, image in standing.items()}
    atlas = Image.new('RGBA', native.size)
    for side, row, sleeve, arm in [('近', 0, '13', '12'), ('远', 2, '07', '06')]:
        source = native.crop((80, row * 56, 120, (row + 1) * 56))
        bounds = source.getbbox()
        shape = source.crop(bounds)
        dressed = over([clothes[arm], clothes[sleeve]])
        count = 0
        for y in range(0, atlas.height, 56):
            for x in range(0, atlas.width, 40):
                cell = native.crop((x, y, x + 40, y + 56))
                box = cell.getbbox()
                if box and cell.crop(box).size == shape.size and cell.crop(box).tobytes() == shape.tobytes():
                    atlas.alpha_composite(dressed, (x + box[0] - bounds[0], y + box[1] - bounds[1]))
                    count += 1
        assert count >= 2, side
    folder.mkdir(parents=True, exist_ok=True)
    atlas.save(folder / 'swimsuit-test-arms.png')
    # 正式头层用 bodyFrame 选行。测例里的两个上身动作共用泳装的站姿头。
    heads = Image.new('RGBA', read(standing_art['ARMOR'] / 'Elaina2head.png').size)
    for y in range(0, heads.height, 56):
        heads.paste(clothes['14'], (0, y))
    heads.save(folder / 'swimsuit-test-head.png')


def label_review(path):
    scene = read(path)
    panel_w, panel_h = scene.width // 4, scene.height // 3
    board = Image.new('RGB', (scene.width + 24, scene.height + 123), '#f4f0ed')
    draw = ImageDraw.Draw(board)
    caption = ImageFont.truetype('msyh.ttc', 15)
    for i, label in enumerate(('扫帚 · 向右', '扫帚 · 向左', '原版酒吧凳 · 向右', '原版酒吧凳 · 向左')):
        draw.text((12 + panel_w * (i + .5), 16), label, fill='#43404b', font=caption, anchor='mm')
    for i, label in enumerate(('空手', '单手施法', '双手施法')):
        top = 31 + i * (panel_h + 30)
        draw.text((13, top), label, fill='#43404b', font=caption, anchor='lt')
        board.paste(scene.crop((0, i * panel_h, scene.width, (i + 1) * panel_h)), (12, top + 21))
    board.save(OUT / '扫帚与酒吧凳.png')


def main(preview_dir, from_layers):
    order = (OUT / '绘制顺序.txt').read_text(encoding='utf-8').splitlines()
    assert len(order) == len(set(order)) and [n for n in order if n.startswith('@')] == ['@远臂', '@头部', '@近臂']
    names = [n for n in order if not n.startswith('@')]
    folder = OUT / '图层'
    if not from_layers:
        stand_name = '伊蕾娜_泳装'
        standing = ora['read_ora'](STAND / f'{stand_name}.ora', STAND / '图层', STAND / f'{stand_name}.png')
    if preview_dir or from_layers:
        assert set(names) == {p.stem for p in folder.glob('*.png')}, '绘制清单与独立坐姿部件不一致'
        seated = {name: read(folder / f'{name}.png') for name in names}
    else:
        seated = seated_layers(standing, names)
    for name, layer in seated.items():
        assert layer.size == SIZE and layer.getbbox() and not any(layer.getchannel('A').histogram()[1:255]), name
    if preview_dir:
        prepare_preview(standing, preview_dir)
        return
    png, layered = OUT / f'{NAME}.png', OUT / f'{NAME}.ora'
    full = over(seated.values())
    for x in range(SEAT[0] - 1, SEAT[0] + 2):
        assert full.getpixel((x, SEAT[1] - 1))[3] == 255 and full.getpixel((x, SEAT[1]))[3] == 0
    if not from_layers:
        upright = over(standing[key] for key in seated)
        assert upright.crop((0, 0, 40, 30)).tobytes() == full.crop((0, 0, 40, 30)).tobytes()
        folder.mkdir(parents=True, exist_ok=True)
        for name, layer in seated.items():
            layer.save(folder / f'{name}.png')
    metadata = PngInfo()
    metadata.add_text('Facing', 'right')
    metadata.add_text('SeatContact', f'{SEAT[0]},{SEAT[1]} (edge coordinates from top left)')
    full.save(png, pnginfo=metadata)
    # write_ora 会按清单回读 ORA 图层并逐像素比较。散图的文件名保留原部件编号。
    ora['write_ora'](layered, list(seated), list(seated.values()), full)
    assert read(png).tobytes() == full.tobytes()
    assert all(read(folder / f'{name}.png').tobytes() == layer.tobytes() for name, layer in seated.items())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--preview-dir', type=Path)
    mode.add_argument('--label-review', type=Path)
    mode.add_argument('--from-layers', action='store_true')
    args = parser.parse_args()
    if args.label_review:
        label_review(args.label_review)
    else:
        main(args.preview_dir, args.from_layers)
