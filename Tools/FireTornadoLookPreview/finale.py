import sys
from pathlib import Path
from PIL import Image

folder = Path(sys.argv[1])
count = int((folder / 'count.txt').read_text())
if '--night' in sys.argv:
    # 全景隔帧原速；局部从火焰散开时开始，逐帧半速，最近邻放大原图而不改粒子大小。
    for name, start, stride in [('finale', 0, 2), ('wings-slow', 48, 1)]:
        frames = []
        for index in range(start, count, stride):
            with Image.open(folder / f'{index:03}.png') as frame:
                if stride == 2:
                    shot = frame.convert('RGB').resize((500, 600), Image.Resampling.LANCZOS)
                else:
                    shot = frame.crop((320, 424, 640, 640)).convert('RGB').resize((960, 648), Image.Resampling.NEAREST)
                frames.append(shot.quantize(256))
        frames[0].save(folder / f'{name}.gif', save_all=True, append_images=frames[1:],
                       duration=[(30, 30, 40)[i % 3] for i in range(len(frames))], loop=0, disposal=1, optimize=False)
    sys.exit(0)

for prefix, name in [('flight', 'fire-tornado-butterflies'), ('core', 'spiral-release')]:
    frames = []
    for index in range(count):
        with Image.open(folder / f'{prefix}-{index:03}.png') as frame:
            frames.append(frame.convert('RGB'))
    frames[0].save(folder / f'{name}.gif', save_all=True, append_images=frames[1:],
                   duration=[(30, 30, 40)[i % 3] for i in range(count)], loop=0, disposal=1)
