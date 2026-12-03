from pathlib import Path
import sys
from PIL import Image

folder = Path(sys.argv[1])
frames = []
for day in sorted(folder.glob('day-[0-9][0-9][0-9].png'))[1::2]:
    with Image.open(day) as source:
        width = round(408 * source.width / source.height)
    pair = Image.new('RGB', (2 * width, 408))
    for index, name in enumerate(('day', 'night')):
        with Image.open(folder / day.name.replace('day', name)) as image:
            pair.paste(image.convert('RGB').resize((width, 408), Image.Resampling.LANCZOS), (width*index, 0))
    frames.append(pair)
frames[0].save(folder / 'shell-burst.gif', save_all=True, append_images=frames[1:],
               duration=[(30, 30, 40)[i % 3] for i in range(len(frames))], loop=0, disposal=1)
