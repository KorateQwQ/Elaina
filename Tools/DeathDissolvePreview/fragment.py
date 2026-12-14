"""把同一播放器、两层夜景和火龙卷投影函数内联，供无本地目录的预览宿主使用。"""
import base64
from pathlib import Path
import sys


root = Path(__file__).resolve().parent
page = (root / 'index.html').read_text(encoding='utf-8')
fragment = page[page.index('<main '):page.index('</body>')]
for name in ('dusk.png', 'moss.png'):
    src = base64.b64encode((root / name).read_bytes()).decode('ascii')
    fragment = fragment.replace(name, 'data:image/png;base64,' + src)
for name in ('assets.js', '../FireTornadoLookPreview/wings.js', 'effect.js', 'player.js'):
    code = (root / name).read_text(encoding='utf-8')
    if name.endswith('wings.js'):
        code = code[:code.index('function makeWingRenderer')]
    fragment = fragment.replace(f'src="{name}">', '>' + code)
if 'src=".' in fragment or '<script src=' in fragment or len(fragment.encode('utf-8')) >= 1_000_000:
    raise ValueError('预览仍有外部依赖或超过大小上限')
Path(sys.argv[1]).write_text(fragment, encoding='utf-8', newline='\n')
