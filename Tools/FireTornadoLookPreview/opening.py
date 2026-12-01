from pathlib import Path
import sys
from PIL import Image

folder = Path(sys.argv[1])
frames = []
for path in sorted(folder.glob('[0-9][0-9][0-9].png'))[1::2]:
    with Image.open(path) as frame:
        frames.append(frame.convert('RGB'))
frames[0].save(folder / 'fire-tornado-opening.gif', save_all=True, append_images=frames[1:],
               duration=[(30, 30, 40)[i % 3] for i in range(len(frames))], loop=0, disposal=1)
