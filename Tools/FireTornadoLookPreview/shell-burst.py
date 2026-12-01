from pathlib import Path
import sys
from PIL import Image

folder = Path(sys.argv[1])
frames = []
for day in sorted(folder.glob('day-[0-9][0-9][0-9].png'))[1::2]:
    pair = Image.new('RGB', (678, 408))
    for index, name in enumerate(('day', 'night')):
        with Image.open(folder / day.name.replace('day', name)) as image:
            pair.paste(image.convert('RGB').resize((339, 408), Image.Resampling.LANCZOS), (339*index, 0))
    frames.append(pair)
frames[0].save(folder / 'shell-burst.gif', save_all=True, append_images=frames[1:],
               duration=[(30, 30, 40)[i % 3] for i in range(len(frames))], loop=0, disposal=1)
