"""按 60 tick/s 回放正式绘制的逐三帧样本，左右分别是平地与高空。"""
from pathlib import Path
import sys

from PIL import Image


folder = Path(sys.argv[1]) / 'dissolve'
frames = []
for tick in range(0, 373, 3):
    pair = Image.new('RGB', (480, 148), '#1f203e')
    for scene, left, crop in [('ground', 0, 72), ('air', 240, 96)]:
        with Image.open(folder / f'{scene}-{tick}.png') as frame:
            pair.paste(frame.crop((crop, 30, crop + 240, 178)), (left, 0))
    pair.paste('#3e4161', (239, 0, 240, 148))
    frames.append(pair.resize((960, 296), Image.Resampling.NEAREST))
frames[0].save(folder / 'dissolve.gif', save_all=True, append_images=frames[1:], duration=50, loop=0, disposal=1)
