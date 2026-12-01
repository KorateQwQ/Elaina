import sys
from pathlib import Path
from PIL import Image

folder = Path(sys.argv[1])
count = int((folder / 'count.txt').read_text())
for prefix, name in [('flight', 'fire-tornado-butterflies'), ('core', 'spiral-release')]:
    frames = []
    for index in range(count):
        with Image.open(folder / f'{prefix}-{index:03}.png') as frame:
            frames.append(frame.convert('RGB'))
    frames[0].save(folder / f'{name}.gif', save_all=True, append_images=frames[1:],
                   duration=[(30, 30, 40)[i % 3] for i in range(count)], loop=0, disposal=1)
