"""独立核对输入立绘、动作稿、导出的图层和循环帧。校验过程不打开预览。"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import sys
import xml.etree.ElementTree as ET
from PIL import Image

source = Path(__file__).parent
folder = source.parent
character = folder.parents[1]
portrait = character / '立绘'
W, H, N = 40, 56, 15
size = W * H * 4


def read(path, shape=(W,H)):
    with Image.open(path) as image:
        assert image.size == shape, (path, image.size)
        data = image.convert('RGBA').tobytes()
        assert set(data[3::4]) <= {0, 255}
        return data


def compose(layers):
    data = bytearray(len(layers[0]))
    for buf in layers:
        assert len(buf) == len(data)
        for offset in range(0, len(buf), 4):
            if buf[offset+3]:
                data[offset:offset+4] = buf[offset:offset+4]
    return bytes(data)


def layers_from(path, parts, merged, shape, inside):
    with ZipFile(path) as ora:
        assert ora.testzip() is None
        assert ora.namelist()[0] == 'mimetype' and ora.read('mimetype') == b'image/openraster'
        assert ora.getinfo('mimetype').compress_type == 0
        assert read(BytesIO(ora.read('mergedimage.png')),shape) == merged
        stack = ET.fromstring(ora.read('stack.xml'))
        assert (int(stack.get('w')),int(stack.get('h'))) == shape
        nodes = stack.findall('stack/layer')[::-1]
        assert len(nodes)==len(parts)==len(inside)
        result=[]
        for node, disk, name in zip(nodes,parts,inside):
            assert node.get('src') == name and node.get('x','0') == node.get('y','0') == '0'
            raw=ora.read(name)
            image=read(disk,shape)
            assert read(BytesIO(raw),shape)==image
            result.append(image)
        assert compose(result)==merged
        return result


original = read(portrait/'芙宁娜.png')
assert sha256(original).hexdigest()=='5ae401c87838d51dc7a762a1236771026d8d1696892f1a4789be5eca1fdbf3c3'
parts=sorted((portrait/'图层').glob('*.png'))
raw_parts=layers_from(portrait/'芙宁娜.ora', parts, original,(W,H),[f'data/layer{i:02d}.png' for i in range(1,11)])
if sys.argv[1:] == ['--read-source']:
    sys.stdout.buffer.write(b''.join(raw_parts))
    sys.exit(0)

example=read(character/'俯身回眸/芙宁娜_俯身回眸.png')
assert sha256(example).hexdigest()=='2e20f86d81f286056f22665640d5d3e9dbbd428365c34bf551a030dad0a8bad9'
spec=json.loads((source/'坐标.json').read_text(encoding='utf-8'))
assert (spec['width'],spec['height'],spec['frameCount'],spec['columns'],spec['rows'])==(W,H,N,1,N)
expected_delays=[90,110,30,40,50,50,60,70,90,50,60,60,70,70,80]
assert spec['durationMs']==sum(expected_delays)==980
assert [v['delayMs'] for v in spec['frames']]==expected_delays
assert [v['hipY'] for v in spec['frames']][:4]==[39,39,42,46]
assert [v['headTop'] for v in spec['frames']][3:6]==[8,11,12]
assert {v['reference'] for v in spec['frames']}=={2,3,4}
assert len(list((folder.parent/'参考图/正面').glob('*.png')))==3
sheet=read(folder/'动作帧表.png',(W,H*N))
paths=sorted((folder/'分层').glob('*.png'))
assert len(paths)==15
parts=layers_from(folder/'动作帧表.ora',paths,sheet,(W,H*N),['data/'+p.name for p in paths])
titles=[p.stem.split('_',1)[1] for p in paths]
assert len(set(titles))==len(parts)
solo=compose([p for title,p in zip(titles,parts) if title not in ('远景','前景','飞溅')])


def pixels(buf):
    return {buf[p:p+4] for p in range(0,len(buf),4) if buf[p+3]}


def extent(buf):
    return sum(int(a>0) for a in buf[3::4])


def connected(buf):
    solid = {p for p, alpha in enumerate(buf[3::4]) if alpha}
    assert solid
    queue=[min(solid)]
    visited=set(queue)
    for p in queue:
        for delta in (-W-1,-W,1-W,-1,1,W-1,W,1+W):
            n=p+delta
            if abs(n%W-p%W)<=1 and n in solid and n not in visited:
                visited.add(n)
                queue.append(n)
    assert visited==solid


def pixel(buf,x,y):
    p=4*(y*W+x)
    return buf[p:p+4]


def runs(buf,y):
    return [x for x in range(W) if pixel(buf,x,y)[3]]


def check_scale(data,reference,scale):
    if scale==1:
        assert data==reference
        return
    for j in range(H):
        row=b''.join(pixel(reference,x,j)*scale for x in range(W))
        start=j*len(row)*scale
        assert data[start:start+len(row)*scale]==row*scale, (j,scale)


assert pixels(solo) <= pixels(original)
assert pixels(sheet)<=pixels(original)|pixels(read(character/'双人侧身/芙宁娜_双人侧身.png',(56,56)))|{bytes.fromhex(c) for c in ['ffffffff','c6e7f0ff','94b6d2ff']}
frames=[]
areas=[]
hands=[set(),set()]
for number,item in enumerate(spec['frames']):
    assert item['frame']==number+1 and item['y']==H*number and item['x']==0
    start=number*size
    frame=sheet[start:start+size]
    hero=solo[start:start+size]
    layers=[l[start:start+size] for l in parts]
    named=dict(zip(titles,layers))
    arms=[named['画面左臂'],named['画面右臂']]
    waist,upper=named['腰腹'],named['胸肩']
    legs=[named['支撑腿'],named['画面右腿']]
    frames.append(frame)
    areas.append(extent(hero))
    assert item['ms']==sum(expected_delays[:number])
    assert (extent(layers[-1]) > 0)==(3<=number<=8)
    assert extent(layers[-1])<=10
    for part in [compose(layers[:-1]),hero,compose(arms+legs+[waist,upper,named['头部']]),compose([waist,upper]),*layers[:-1]]:
        connected(part)
    assert not any(frame[:4*W])
    assert all(not pixel(frame,x,y)[3] for x in (0,W-1) for y in range(H))
    assert not any(pixel(hero,x,y)[3] for y in range(49,H) for x in range(W))
    assert runs(hero,48) and runs(frame,55)
    dy=item['headTop']-4
    dx=item['headX']-20
    # 中线每帧连续相接。下落与回升时遮挡行数不同。
    cy=item['hipY']+1
    assert pixel(waist,20,cy)[3] and pixel(named['前景'],20,cy)[3]
    assert all(pixel(frame,20,y)[3] for y in range(39,51))
    shoulder=item['shoulderY']
    hip=item['hipY']
    outline=compose([waist,*arms,upper])
    # 合成后也要看得见双腕和指尖。单臂图层完整并不能说明手露在腰侧。
    assert len(runs(upper,shoulder+4))==9
    assert sum(pixel(upper,x,shoulder+4)[:3].hex()=='d7707c' for x in range(W))==2
    assert len(runs(waist,shoulder+8))==len(runs(raw_parts[6],33))+2==9
    assert len(runs(waist,hip-2))==13
    assert len(runs(outline,shoulder+1))==13
    assert len(runs(outline,shoulder+7))==15
    for row in range(shoulder+1,hip-4):
        xs=runs(outline,row)
        assert xs==list(range(xs[0],xs[-1]+1)), ('双臂与躯干间断',number,row)
        assert len(xs)<=15
    without_arms=compose([layer for name,layer in named.items() if name not in ('画面左臂','画面右臂')])
    for side,arm in enumerate(arms):
        assert extent(raw_parts[7])-5<=extent(arm)<=extent(raw_parts[7])+2
        palm=item['handY']
        lo,hi=((13,16),(24,27))[side]
        for row in range(palm-1,palm+3):
            xs=runs(arm,row)
            edge=min(runs(waist,row)) if side==0 else max(runs(waist,row))
            outside=[x for x in xs if (x<edge if side==0 else x>edge)]
            assert outside and min(abs(x-edge) for x in xs)<=1, ('手腕或手掌偏离腰侧',number,side,row)
            assert min(xs)>=lo and max(xs)<=hi
            for x in xs:
                assert pixel(hero,x,row)==pixel(frame,x,row)==pixel(arm,x,row),('手部被遮挡',number,side,x,row)
                assert pixel(frame,x,row)!=pixel(without_arms,x,row),('手部与底色混在一起',number,side,x,row)
        assert palm==hip-5 and [len(runs(arm,r)) for r in range(palm-1,palm+3)]==[3,4,3,2]
        hands[side].add(arm[(palm-1)*4*W:(palm+3)*4*W])
        assert not any(arm[(palm+3)*4*W:])
    # 发冠、呆毛以及耳后短发，保留原生像素和原始阴影。
    for y in range(4,17):
        for x in range(1,W-1):
            assert pixel(original,x,y)==pixel(hero,x+dx,y+dy),('发冠',number,x,y)
    at=(dy*W+dx)*4
    assert layers[2][max(at,0):size+min(0,at)]==raw_parts[2][max(0,-at):size-max(0,at)]
    assert len(runs(layers[12],dy+17))==len(runs(raw_parts[9],17))
    assert len(runs(layers[11],dy+23)) == len(runs(raw_parts[8],23))
    # 分别核对卷宽与末端造型。碰到膝面时长卷中段少一至四行，卷尖仍保留原来的像素。
    for idx in (0,1):
        def curl_rows(buf):
            return [[pixel(buf,x,y) for x in range(xs[0],xs[-1]+1)]
                    for y in range(H) if (xs:=runs(buf,y))]
        actual, expected=curl_rows(layers[idx]),curl_rows(raw_parts[idx])
        assert len(expected)-4<=len(actual)<=len(expected)+1
        assert max(map(len,actual))==max(map(len,expected))
        assert actual[:6]==expected[:6] and actual[-5:]==expected[-5:]
    assert 14 <= item['hipY']-item['shoulderY']+1 <= 16
    # 落定时头部比肩晚两格，下一帧回到正常颈长。
    neck=item['shoulderY']-item['headTop']
    if number==3:
        assert neck==23
    else:
        assert 20<=neck<=22
    for x in (6,34):
        assert pixel(hero,x,46)[3]
    if item['lid']!=2:
        assert pixel(hero,18+dx,21+dy)[:3].hex()=='51ceff'
        assert pixel(hero,23+dx,21+dy)[:3].hex()=='6a84f1'
        for y in range((20 if item['lid']==1 else 19)+dy,22+dy):
            used=[x for x in runs(layers[12],y) if x>23+dx]
            iris=max(x for x in range(22+dx,25+dx) if pixel(hero,x,y)[:3].hex() in ('302940','3044a5','6a84f1','fffdf6'))
            assert 0 <= min(used)-iris-1 <= 1
    for x in range(19,23):
        assert pixel(hero,x+dx,23+dy)[:3].hex() in ('ffebdf','f7cebf')
    assert 0.85*extent(original)<=extent(hero)<=1.09*extent(original)
assert all(len(samples)==1 for samples in hands), '手形或左右位置在循环中跳变'
assert len(set(frames))==N
key=spec['keyFrame']-1
assert read(folder/'芙宁娜_正面.png')==frames[key]
assert read(folder/'芙宁娜_正面单人.png')==solo[key*size:(key+1)*size]
check_scale(read(folder/'芙宁娜_正面_10倍预览.png',(400,560)),frames[key],10)
for label,scale in [('原尺寸',1),('六倍',6),('10倍预览',10)]:
    with Image.open(folder/f'正面动作_{label}.gif') as gif:
        assert gif.size==(W*scale,H*scale) and gif.n_frames==N and gif.info['loop']==0
        for i,frame in enumerate(frames):
            gif.seek(i)
            assert gif.info['duration']==expected_delays[i]
            check_scale(gif.convert('RGBA').tobytes(),frame,scale)
# 逐像素核对审稿页的整身图、分层、抽出的关键帧和三张参考旁的像素稿。
with Image.open(folder/'立绘与动作分层对照.png') as board:
    assert board.size==(1760,2786)
    bg=bytes.fromhex('25334a')
    data=board.convert('RGB').tobytes()
    def region(x,y,k,frame,rows=H):
        for row in range(rows):
            line=b''.join((p[:3] if p[3] else bg)*k for u in range(W) if (p:=pixel(frame,u,row)))
            for dy in range(k):
                off=((y+row*k+dy)*board.width+x)*3
                assert data[off:off+len(line)]==line, (x,y,k,row,dy)
    for j,art in enumerate([original,example,solo[key*size:(key+1)*size],frames[key]]):
        region(56+j*416,184,10,art)
        region(396+j*416,120,1,art)
    for j,layer in enumerate(parts):
        number=5 if j==14 else key
        region(72+j%8*208,1260+j//8*348,4,layer[number*size:(number+1)*size])
    region(1528,1608,4,frames[5])
    for j,number in enumerate((1,2,3,4,5,6,8,11)):
        region(72+j*208,2009,4,frames[number])
    for j in range(3):
        region(336+j*556,2348,5,frames[j+1])
print('OK: 40x56 / 15 timed poses / 15 layers / ORA / GIF 1x,6x,10x')
print('Opaque pixels: original, example, single character min/max',extent(original),extent(example),min(areas),max(areas))
