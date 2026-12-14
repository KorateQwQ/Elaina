from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import json
import sys
from xml.etree import ElementTree
from PIL import Image

root = Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else Path(__file__).resolve().parents[1]
character = Path(__file__).resolve().parents[3]
info = json.loads((root / '源文件/坐标.json').read_text(encoding='utf8'))
rows = info['frames']
W, H = 40, 56
N = 15
full = (W, H * N)
assert [r['delayMs'] for r in rows] == [100,110,30,40,50,50,60,70,80,60,50,50,60,70,80]
assert [r['hipY'] for r in rows] == [39,39,44,46,46,46,45,46,46,45,44,43,42,41,40]
assert [r['headTop'] for r in rows][2:6] == [4,5,7,8]
assert info['durationMs'] == sum(r['delayMs'] for r in rows) == 960


def raw(path, size=full):
    with Image.open(path) as im:
        assert im.size == size
        data = im.convert('RGBA').tobytes()
        assert set(data[3::4]) <= {0, 255}
        return data


def merge(parts):
    result = bytearray(len(parts[0]))
    for data in parts:
        for j in range(0, len(data), 4):
            if data[j+3]:
                result[j:j+4] = data[j:j+4]
    return bytes(result)


def crop(data, index):
    return data[W*H*4*index:W*H*4*(index+1)]


def solid(data):
    return {(i % W, i // W) for i, a in enumerate(data[3::4]) if a}


def connected(points):
    assert points
    left = set(points)
    stack = [left.pop()]
    while stack:
        x, y = stack.pop()
        for u in (x-1, x, x+1):
            for v in (y-1, y, y+1):
                if (u,v) in left:
                    left.remove((u,v))
                    stack.append((u,v))
    assert not left, ('断开的图层', i+1, len(left))


def colors(buf):
    return {buf[i:i+3] for i in range(0,len(buf),4) if buf[i+3]}


sheet = raw(root / '动作帧表.png')
solo = raw(root / '对照/单人帧表.png')
plain = raw(root / '对照/无特效帧表.png')
parts = sorted((root / '分层').glob('*.png'))
layers = [raw(p) for p in parts]
original = raw(character / '立绘/芙宁娜.png',(W,H))
example = raw(character / '俯身回眸/芙宁娜_俯身回眸.png',(W,H))
assert colors(solo) <= colors(original)
assert len(layers) == 14 and merge(layers) == sheet and merge(layers[:12]) == plain
assert merge(layers[:2]+layers[4:12]) == solo
assert len({crop(sheet,i) for i in range(N)}) == N
with ZipFile(root / '动作帧表.ora') as ora:
    assert ora.testzip() is None and ora.namelist()[0] == 'mimetype'
    assert ora.read('mimetype') == b'image/openraster' and ora.getinfo('mimetype').compress_type == 0
    assert raw(BytesIO(ora.read('mergedimage.png'))) == sheet
    nodes = ElementTree.fromstring(ora.read('stack.xml')).findall('stack/layer')[::-1]
    assert len(nodes) == len(layers)
    for node,layer,p in zip(nodes,layers,parts):
        assert node.get('src') == 'data/'+p.name and node.get('visibility') == 'visible'
        assert node.get('x') == '0' and node.get('y') == '0' and node.get('opacity') == '1.0'
        assert raw(BytesIO(ora.read(node.get('src')))) == layer

areas = []
for i,m in enumerate(rows):
    assert m['ms'] == sum(r['delayMs'] for r in rows[:i])
    hero = solid(crop(solo,i))
    body = solid(crop(plain,i))
    pts = [solid(crop(p,i)) for p in layers]
    for shape in [hero,body,*pts[:12]]:
        connected(shape)
    for shape in (body,hero):
        assert not any((x,y) not in shape and all(q in shape for q in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]) for y in range(1,H-1) for x in range(1,W-1))
    assert all(0 < x < W-1 and 0 < y <= 48 for x,y in hero)
    assert all((x,46) in pts[n] for x,n in [(6,7),(34,8)])
    assert (20,m['hipY']) in pts[11] & pts[3]
    assert all((20,y) in body for y in range(39,52))
    assert min(y for x,y in pts[3]-set().union(*pts[4:12]) if x == 20) == m['contactY']
    for arm in (4,5):
        palm = {(x,y) for x,y in pts[arm] if y >= m['handY']}
        visible = pts[arm]-set().union(*pts[arm+1:12])
        assert palm and visible and not (palm & visible), (i, '掌形与遮挡不符')
    for row,width in ((m['shoulderY']+2,13),(m['shoulderY']+5,15)):
        xs = [x for x,y in pts[4] | pts[5] | pts[6] if y == row]
        assert max(xs)-min(xs)+1 == len(xs) == width
    assert bool(pts[12]) == (3 <= i <= 8)
    assert bool(pts[13]) == (2 <= i <= 6)
    assert not (pts[13] & hero), (i,'动势线压住人物')
    assert len(hero) < 1.09 * len(solid(original)) and len(hero) > 0.85 * len(solid(original))
    areas.append(len(hero))
def compare_zoom(data, expected, scale):
    for y in range(H):
        row = b''.join(expected[j:j+4]*scale for j in range(y*W*4,(y+1)*W*4,4))
        span = len(row)*scale
        assert data[y*span:(y+1)*span] == row*scale


for k,stem in enumerate(['01_起势','02_中间','03_落定']):
    assert raw(root/'关键帧'/(stem+'.png'),(W,H)) == crop(sheet,k+1)
    compare_zoom(raw(root/'关键帧'/(stem+'_10倍.png'),(400,560)),crop(sheet,k+1),10)
with Image.open(root/'05_关键姿势_10倍.png') as page:
    assert page.size == (1280,1180)
    for order,k in enumerate((1,2,3,5,7,11)):
        x,y = 20+420*(order%3),20+580*(order//3)
        compare_zoom(page.crop((x,y,x+400,y+560)).convert('RGBA').tobytes(),crop(sheet,k),10)
for name,base,scale,amount,speed in [('01_背面动作_10倍预览.gif',sheet,10,N,1), ('02_单次动作_10倍.gif',sheet,10,9,1), ('03_去特效_10倍.gif',plain,10,N,1), ('04_原尺寸.gif',sheet,1,N,1), ('对照/半速慢放.gif',sheet,10,N,2)]:
    with Image.open(root / name) as im:
        assert im.n_frames == amount and im.size == (W*scale,H*scale)
        assert im.info.get('loop') == (0 if amount==N else None)
        for i in range(amount):
            im.seek(i)
            assert im.info['duration'] == rows[i]['delayMs']*speed
            data = im.convert('RGBA').tobytes()
            compare_zoom(data, crop(base, i), scale)
print('回读通过。15 帧、14 层、5 份 GIF，原立绘、体量参考与单人轮廓面积',len(solid(original)),len(solid(example)),min(areas),max(areas))
