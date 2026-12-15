from pathlib import Path
from PIL import Image
import hashlib
import json
import sys

repo, output = map(Path, sys.argv[1:3])
check = '--check' in sys.argv
entries = json.loads((output / 'pixels.json').read_text(encoding='utf-8-sig'))
for item in entries:
    raw = (output / item['Raw']).read_bytes()
    path = repo / item['Path']
    if not check:
        path.parent.mkdir(parents=True, exist_ok=True)
        # Installed tML ImageIO.ToRaw preserves RGB; store the original premultiplied bytes verbatim.
        Image.frombytes('RGBA', (item['Width'], item['Height']), raw).save(path)
    image = Image.open(path).convert('RGBA')
    assert image.size == (item['Width'], item['Height']), path
    assert image.tobytes() == raw, f'PNG pixels differ from original FNA generator: {path}'
    assert hashlib.sha256(raw).hexdigest() == item['Sha256']
    del item['Raw']
table = repo / 'ElainaModAlchemy/Rain/RainCloudBakedData.cs'
generated = (output / table.name).read_bytes()
if not check:
    table.write_bytes(generated)
# Git may normalize source-file line endings; compare C# text without changing the checked-in file.
assert table.read_text(encoding='utf-8-sig') == generated.decode('utf-8-sig').replace('\r\n', '\n'), 'Cloud reveal thresholds are stale'
manifest = repo / 'Effects/Tex/Baked/manifest.json'
# CoreNoise is an external bake; its original WindBladeVortexPreview generator is not in this checkout.
# Pin the known source pixels, without treating a changed PNG as its own reference or overwriting it.
vortex_path = 'ElainaModSkills/Skills/Wind/Assets/CoreNoise.png'
vortex_sha = '2716c0e348263d0b269df97dc69998b689338a739bb8654f9d94c7856c03f48d'
with Image.open(repo / vortex_path) as vortex:
    assert vortex.size == (128, 128) and hashlib.sha256(vortex.convert('RGBA').tobytes()).hexdigest() == vortex_sha, vortex_path
    entries.append(dict(Path=vortex_path, Width=128, Height=128, Sha256=vortex_sha, Encoding='opaque-data'))
# FNA shader-derived external bake. Rebuild with Tools/ActionTrailPreview/run.ps1 -BakeHalo.
halo_path = 'ElainaActions/Assets/WandStarHalo.png'
with Image.open(repo / halo_path) as halo:
    assert halo.mode == 'RGBA' and halo.size == (128, 128)
    entries.append(dict(Path=halo_path, Width=halo.width, Height=halo.height,
                        Sha256=hashlib.sha256(halo.tobytes()).hexdigest(), Encoding='premultiplied-RGBA'))
document = {'version': 1, 'alpha': 'Original RGBA bytes. ImageIO.ToRaw must not premultiply again.', 'textures': entries}
if not check:
    manifest.write_text(json.dumps(document, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
assert json.loads(manifest.read_text(encoding='utf-8')) == document
print(f'PASS: {len(entries)} PNGs byte-match original generated pixels; cloud reveal table matches.')
