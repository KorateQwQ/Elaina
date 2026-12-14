"""只用 Pillow 回读图片与动画，不写入或展示图像。"""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
from xml.etree import ElementTree
import json
import sys
from PIL import Image

src = Path(__file__).resolve().parent
folder = src.parent
actor = folder.parents[1]
W, H = 56, 56


def read(file, size=(W,H)):
    with Image.open(file) as im:
        assert im.size == size, (file, im.size)
        data = im.convert('RGBA').tobytes()
        assert set(data[3::4]) <= {0,255}, file
        return data


def over(layers):
    result = bytearray(len(layers[0]))
    for layer in layers:
        assert len(layer)==len(result)
        for offset in range(0,len(layer),4):
            if layer[offset+3]:
                result[offset:offset+4] = layer[offset:offset+4]
    return bytes(result)


if sys.argv[1:]==['--read-partner']:
    side=actor/'双人侧身'
    layers=[read(p) for p in sorted((side/'图层').glob('*.png'))]
    assert len(layers)==20 and over(layers)==read(side/'芙宁娜_双人侧身.png')
    sys.stdout.buffer.write(b''.join(layers[:7]))
    sys.exit(0)

if len(sys.argv)>1:
    folder=Path(sys.argv[1]).resolve()
assert __debug__, '请勿禁用断言'
frame_count=16
atlas=(224,224)
meters=json.loads((folder/'源文件/坐标.json').read_text(encoding='utf-8'))
exposure=[90,90,40,40,50,50,60,60,90,50,50,60,60,70,70,70]
assert [v['delayMs'] for v in meters['frames']]==exposure
assert [v['timeMs'] for v in meters['frames']]==[sum(exposure[:i]) for i in range(frame_count)]
assert meters['frameCount']==frame_count and meters['durationMs']==sum(exposure)==1000
assert meters['columns']==meters['rows']==4 and meters['width']==meters['height']==56
assert meters['referenceFrames']==[1,3,6]
refs=actor/'站立抬腿/参考图'
ref_files=['01_起始.png','02_中间.png','03_贴合.png']
expected_refs=['0d15d43526c0dde5ec4a2d3ecf78ebdbe411987924cce3f43364f69cfb1bdae5',
               '9b44e997f95e8d6189181d18d2325c3a575222e609be741ed22d947f7076d12b',
               '9c72c19c8d03a78707062c79a96e55d4c1ba6685fd27423413c1afd84a1c9e57']
for file,check in zip(ref_files,expected_refs):
    assert sha256((refs/file).read_bytes()).hexdigest()==check,file+' 动作参考已变更'
    with Image.open(refs/file) as ref:
        assert ref.size==(896,1152)
        ref.verify()
original=read(actor/'立绘/芙宁娜.png',(40,H))
example=read(actor/'俯身回眸/芙宁娜_俯身回眸.png',(40,H))
assert sha256(original).hexdigest()=='5ae401c87838d51dc7a762a1236771026d8d1696892f1a4789be5eca1fdbf3c3'
assert sha256(example).hexdigest()=='2e20f86d81f286056f22665640d5d3e9dbbd428365c34bf551a030dad0a8bad9'
portrait_parts=[read(f,(40,H)) for f in sorted((actor/'立绘/图层').glob('*.png'))]
assert len(portrait_parts)==10 and over(portrait_parts)==original
with ZipFile(actor/'立绘/芙宁娜.ora') as archive:
    for i,raw in enumerate(portrait_parts,1):
        assert read(BytesIO(archive.read(f'data/layer{i:02d}.png')),(40,H))==raw


def colors(raw):
    return {raw[i:i+4] for i in range(0,len(raw),4) if raw[i+3]}


def area(raw):
    return raw[3::4].count(255)


def tile(raw,i):
    x,y=i%4*W,i//4*H
    return b''.join(raw[((y+r)*224+x)*4:((y+r)*224+x+W)*4] for r in range(H))


sheet=read(folder/'动作帧表.png',atlas)
solo=read(folder/'单人/芙宁娜_单人帧表.png',atlas)
assert colors(solo)<=colors(original)
assert colors(sheet)<=colors(original)|colors(read(actor/'双人侧身/芙宁娜_双人侧身.png'))|{bytes.fromhex(c+'ff') for c in ['ffffff','c6e7f0','94b6d2']}
ordered=sorted((folder/'分层').glob('*.png'))
assert len(ordered)==len(meters['layers'])==26
assert [f.name for f in ordered]==[l['file'] for l in meters['layers']]
parts={}
with ZipFile(folder/'动作帧表.ora') as z:
    assert z.testzip() is None and z.namelist()[0]=='mimetype'
    assert z.getinfo('mimetype').compress_type==0 and z.read('mimetype')==b'image/openraster'
    assert z.read('stack.xml')==(folder/'源文件/stack.xml').read_bytes()
    stack=ElementTree.fromstring(z.read('stack.xml'))
    assert (int(stack.get('w')),int(stack.get('h')))==atlas
    assert read(BytesIO(z.read('mergedimage.png')),atlas)==sheet
    assert read(BytesIO(z.read('Thumbnails/thumbnail.png')),atlas)==sheet
    for node,path,entry in zip(stack.findall('stack/layer')[::-1],ordered,meters['layers'],strict=True):
        assert node.get('x')==node.get('y')=='0'
        assert node.get('visibility')=='visible' and node.get('opacity')=='1.0'
        assert node.get('name')==path.stem and node.get('src')=='data/'+path.name
        assert z.read(node.get('src'))==path.read_bytes()
        parts[entry['id']]=read(path,atlas)
assert over(list(parts.values()))==sheet
assert over([p for f,p in zip(ordered,parts.values()) if '_芙_' in f.stem])==solo
assert len(parts)==26
seq=[tile(sheet,i) for i in range(frame_count)]
actor_frames=[tile(solo,i) for i in range(frame_count)]
assert len(set(seq))==len(set(actor_frames))==frame_count
assert len(list((folder/'逐帧').glob('*.png')))==frame_count
for i,item in enumerate(meters['frames']):
    assert item['frame']==i+1 and (item['x'],item['y'])==(i%4*W,i//4*H)
    assert seq[i]==read(folder/f'逐帧/{i+1:02d}.png')
    assert .9*area(original)<=area(actor_frames[i])<=1.1*area(original)
    assert (area(tile(parts['spray'],i))>0)==(3<=i<=9)
    feet=seq[i][52*W*4:]
    at_rest=seq[0][52*W*4:]
    fx=tile(parts['spray'],i)[52*W*4:]
    assert feet==over([at_rest,fx]),'脚底除独立液滴外应当完全固定'
    for key in ['nearLeg','farLeg','standing']:
        foot=tile(parts[key],i)[52*W*4:]
        assert foot==tile(parts[key],0)[52*W*4:] and area(foot)>0
    for key in ['left','right']:
        hair=tile(parts[key],i)
        source_lock=portrait_parts[1 if key=='left' else 0]
        def rows(raw,w):
            return [bytes(row).strip(bytes([0])) for row in [raw[j*w*4:(j+1)*w*4] for j in range(H)] if any(row)]
        assert rows(hair,W)[-5:]==rows(source_lock,40)[-5:],(key,i+1)


def background(raw):
    blue=bytes.fromhex('344660ff')
    shade=bytes.fromhex('23314aff')
    res=bytearray(raw)
    for k in range(W*H):
        if res[4*k+3]:
            continue
        x,y=k%W,k//W
        ink=shade if y==55 and (8<=x<=26 or 32<=x<=40) else blue
        res[4*k:4*k+4]=ink
    return bytes(res)


def magnified(raw,w,h,scale,back=None):
    for y in range(h):
        line=bytearray()
        for x in range(w):
            off=(y*w+x)*4
            value=raw[off:off+4]
            line.extend((value if value[3] or back is None else back)*scale)
        yield bytes(line)*scale


for basename,k,frames,opaque in [('芙宁娜_站立抬腿_原尺寸',1,seq,False),('芙宁娜_站立抬腿_六倍',6,seq,False),
        ('芙宁娜_站立抬腿_10倍预览',10,seq,True),('单人/芙宁娜_单人_10倍预览',10,actor_frames,False)]:
    with Image.open(folder/(basename+'.gif')) as gif:
        assert gif.n_frames==frame_count and gif.size==(k*W,k*H) and gif.info['loop']==0
        for i,frame in enumerate(frames):
            gif.seek(i)
            assert gif.info['duration']==exposure[i] and gif.disposal_method==2
            expect=background(frame) if opaque else frame
            assert gif.convert('RGBA').tobytes()==b''.join(magnified(expect,W,H,k)),(basename,i+1)
        gif.seek(0)
        assert gif.info['duration']==exposure[0]

with Image.open(folder/'立绘与动作分层对照.png') as board:
    assert board.size==(1920,3088)
    matte=bytes.fromhex('2b3c57ff')
    def review(x,y,data,w,k,h=56):
        target=b''.join(magnified(data,w,h,k,matte))
        actual=board.crop((x,y,x+w*k,y+h*k)).convert('RGBA').tobytes()
        assert actual==target,(x,y,w,k,h)
    for j,data in enumerate([original,example,actor_frames[0],seq[0]]):
        w=40 if j<2 else W
        x=56+j*456
        review(x+364,111,data,w,1)
        review(x+220-w*7//2,170,data,w,7)
    for j,n in enumerate(meters['referenceFrames']):
        review(56+608*j+277,1057,seq[n-1],W,5)
    for j,data in enumerate(seq):
        review(78+228*(j%8),1458+(j//8)*234,data,W,3)
    for j,(name,data) in enumerate(parts.items()):
        review(94+260*(j%7),2055+(j//7)*248,tile(data,5 if name=='spray' else 0),W,3)
    for k,data in enumerate([actor_frames[5],seq[5]]):
        review(94+(5+k)*260,2799,data,W,3)
print('通过  3 张动作参考、原立绘与分层、16 张逐帧、26 层 PNG 与 ORA、单人及合成帧表、4 个 GIF、对照图')
print('体量  原立绘 / 俯身回眸 / 动作单人范围',area(original),area(example),min(map(area,actor_frames)),max(map(area,actor_frames)))
