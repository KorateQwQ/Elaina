from pathlib import Path
import sys
from PIL import Image, ImageFilter

source, repo, kl = map(Path, sys.argv[1:])
dest = repo / 'ElainaModSkills/Skills/Fire'
count = int((source / 'shell-count.txt').read_text())
atlas = Image.new('RGBA', (147 * 6, 180 * ((count + 5) // 6)))
# 与 FNA 预览相同的 112 世界像素扩散尺度，四周额外留出柔光尾部。
for index in range(count):
    with Image.open(source / f'mask-{index:02}.png') as mask:
        small = Image.new('L', (147, 180))
        small.paste(mask.convert('L').resize((83, 116), Image.Resampling.BOX), (32, 32))
    alpha = small.filter(ImageFilter.GaussianBlur(112 / 12))
    assert alpha.getextrema()[1] > 0
    tile = Image.merge('RGBA', [alpha] * 4)
    atlas.paste(tile, (index % 6 * 147, index // 6 * 180))
atlas.save(dest / 'FireTornadoShellGlow.png')
with Image.open(kl / 'Effects/Tex/222545rguggggwbpjh1j9h.png') as ring:
    alpha = ring.convert('RGBA').getchannel('A')
    white = alpha.point(lambda a: 255 if a else 0)
    Image.merge('RGBA', [white, white, white, alpha]).save(dest / 'FireTornadoShellRing.png')
