import sys
from pathlib import Path
from PIL import Image, ImageChops

out = Path(sys.argv[1])
counts = [int(value) for value in (out / 'frame-counts.txt').read_text().splitlines()]


def animate(folder, filename, count, crop=None):
    images = []
    for i in range(count):
        with Image.open(out / folder / f'{i:03}.png') as frame:
            images.append((frame.crop(crop) if crop else frame).convert('RGB'))
    if not ImageChops.difference(images[0], images[count//2]).getbbox():
        raise ValueError(f'Missing motion in {folder}')
    # Train a shared palette on effect pixels so sparse glowing lines keep their gradation.
    background = images[0].getpixel((0, 0))
    sample = Image.new('RGB', (256, 256), background)
    colors = []
    for frame in images[::10]:
        colors.extend(rgb for n, rgb in frame.getcolors(frame.width * frame.height) if rgb != background)
    sample.putdata(colors[::max(1, len(colors)//60000 + 1)])
    palette = sample.quantize(colors=256)
    indexed = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in images]
    indexed[0].save(out / filename, save_all=True, append_images=indexed[1:], loop=0,
                    duration=[(30, 30, 40)[i % 3] for i in range(count)], optimize=False, disposal=1)


with Image.open(out / 'without-bloom.png') as source, Image.open(out / 'frames/000.png') as lit:
    bg = source.getpixel((0, 0))
    halo = sum(a == bg and b[0] > bg[0] + 3 for a, b in zip(source.getdata(), lit.getdata()))
    if halo < 40:
        raise ValueError(f'Missing KL halo ({halo} exterior pixels)')
animate('frames', 'fire-butterflies.gif', counts[0])
animate('closeup', 'line-butterfly.gif', counts[1], crop=(190, 94, 530, 354))
print(f'KL Bloom verified on {halo} pixels outside particle silhouettes.')
