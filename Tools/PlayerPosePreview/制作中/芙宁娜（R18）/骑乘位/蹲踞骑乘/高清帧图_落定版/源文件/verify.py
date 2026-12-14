"""回读新成品，可选以相同眼线跟踪方法复测原版。全程不显示画面。"""
from pathlib import Path
from hashlib import sha256
from PIL import Image, ImageChops
import sys
import math
import json


def require(ok, message):
    if not ok:
        raise ValueError(message)


def ink(im,rect):
    x0,y0,x1,y1=rect
    weights=[]
    for y in range(y0,y1):
        for x in range(x0,x1):
            r,g,b,a=im.getpixel((x,y))
            if g<113 and a>165 and r<164:
                weights.append((x,y,min(1.0,(113-g)/48)))
    mass=sum(z[2] for z in weights)
    require(mass > 200, "眼部标记不足")
    return sum(x*w for x,y,w in weights)/mass,sum(y*w for x,y,w in weights)/mass,mass

def measure(im,center,eye):
    x,y=round(center),round(eye)
    lx,ly,ln=ink(im,(x-109,y-14,x-38,y+48))
    rx,ry,rn=ink(im,(x+38,y-42,x+115,y+20))
    ux,uy=rx-lx,ry-ly
    length=math.hypot(ux,uy)
    ux,uy=ux/length,uy/length
    cx,cy=(rx+lx)/2,(ry+ly)/2
    def patch(l,t,w,h):
        values=[]
        for v in range(t,t+h):
            for u in range(l,l+w):
                r,g,b,a=im.getpixel((round(cx+u*ux-v*uy),round(cy+u*uy+v*ux)))
                if a>224: values.append(.2126*r+.7152*g+.0722*b)
        return sum(values)/len(values)
    return [length,ly,ry,ln,rn,patch(-78,53,38,22),patch(50,52,38,22),patch(-42,-163,83,46)]


def face_report(file):
    # 同一画幅和观察窗。先跟踪左右眼笔触重心，再绕眼线旋转色样位置。
    x, y = 422, 300
    values = []
    with Image.open(file) as clip:
        for n in range(clip.n_frames):
            clip.seek(n)
            im = clip.convert('RGBA')
            for _ in range(2):
                left = ink(im, (x-125, y-34, x-42, y+64))
                right = ink(im, (x+35, y-55, x+126, y+44))
                x, y = (round((a + b) / 2) for a, b in zip(left[:2], right[:2]))
            values.append(measure(im, x, y))
    def step(k):
        return round(max(abs(a[k] - b[k]) for a, b in zip(values, values[1:])), 3)
    return {name:step(i) for name, i in [('眼距',0),('左眼Y',1),('右眼Y',2),('左颊',5),('右颊',6),('发色',7)]}


def same_visible(a, b):
    delta = ImageChops.difference(a,b)
    valid = a.getchannel(3).point([0]+[255]*255)
    return not delta.getchannel(3).getbbox() and all(
        not ImageChops.multiply(delta.getchannel(k), valid).getbbox() for k in range(3))


def verify(dest):
    folder=dest/'逐帧'
    meta=json.loads((folder/'frames.json').read_text(encoding='utf-8'))
    frames=meta['frames']
    preview=dest/'试播'
    names=[(r['n'],r['key']) for r in frames if 'key' in r]
    require([n for n,name in names]==[1,11,13,14,15,16,18,26,33], '关键帧次序')
    require(len(frames)==41 and len({r['rgba'] for r in frames})==41,'重帧')
    require(len(list((dest/'关键帧').glob('*.png')))==9,'关键帧目录')
    require(len(list(folder.glob('*.png')))==41,'逐帧目录')
    require([min(frames, key=lambda f:f['lift'])['n']]+[max(frames, key=lambda f:f[key])['n'] for key in ['shoulder','dy','hair']]==[16,17,18,20],'余动次序')
    elapsed=0
    gaps=[]
    marks=[]
    with (Image.open(preview/'循环_透明.webp') as loop, Image.open(preview/'单次_透明.apng') as once,
          Image.open(preview/'循环预览.gif') as gif):
        for im, count, mode in [(loop,41,0),(once,26,1),(gif,41,0)]:
            require(im.is_animated and im.size==(896,1152) and im.n_frames==count and im.info['loop']==mode, im.format)
        for i, row in enumerate(frames,1):
            require(row['n']==i and row['startMs']==elapsed, (i,'时间轴'))
            elapsed+=row['ms']
            with Image.open(folder/row['file']) as ref:
                require(ref.size==(896,1152) and ref.mode=='RGBA' and sha256(ref.tobytes()).hexdigest()==row['rgba'],(i,'PNG'))
                if 'key' in row:
                    with Image.open(dest/'关键帧'/(row['key']+'.png')) as key:
                        require(key.mode==ref.mode and key.size==ref.size and key.tobytes()==ref.tobytes(),(i,'关键帧'))
                for clip in [loop,gif]+([once] if i<=26 else []):
                    clip.seek(i-1)
                    clip.load()
                    require(clip.info['duration']==row['ms'],(i,clip.format,'时长'))
                if i<=26:
                    require(once.convert('RGBA').tobytes()==ref.tobytes(),(i,'APNG'))
                im=loop.convert('RGBA')
                require(same_visible(im,ref),(i,'WebP'))
                if i==1:
                    hold=im.crop((0,1112,896,1152)).tobytes()
                require(im.crop((0,1112,896,1152)).tobytes()==hold,(i,'下边与腕部漂移'))
                alpha=im.getchannel(3)
                require(alpha.getpixel((42,208))==0 and alpha.crop((0,1106,896,1152)).getextrema()[0]>=245,(i,'底边'))
                require(alpha.crop((433,920,480,1100)).getextrema()[0]>=220,(i,'中央遮挡'))
                gap=alpha.crop((215,935,707,1110))
                gaps.append(sum(gap.histogram()[:128]))
                if 15<=i<=29:
                    require(gap.getextrema()[0]>=224,(i,'落定轮廓有缝'))
                # 直接从解码图读取下缘标记，核对最后两格速度，避免登记值正确而画面没动。
                line=im.getchannel(1).crop((432,910,480,1111))
                stripe=[y+910 for y in range(line.height) if sum(line.crop((0,y,48,y+1)).histogram()[:109])>18]
                marks.append(next(y for y,z in zip(stripe,stripe[3:]) if z-y==3))
                if i==26:
                    require(elapsed==1400,'单次总时长')
    require(elapsed==2120,'循环总时长')
    require(all(a>b for a,b in zip(gaps[5:14],gaps[6:15])) and all(a<b for a,b in zip(gaps[28:40],gaps[29:41])),'下降或回程间隙折返')
    require(marks[14]-marks[13]>marks[13]-marks[12]>20 and 4<=marks[15]-marks[14]<=10,'落点前加速与压实')
    require(frames[13]['ms']==20 and frames[14]['ms']==50,'落点停留')
    f=face_report(preview/'循环_透明.webp')
    require(f['左颊']<2 and f['右颊']<2 and f['发色']<1 and f['眼距']<1.6,'局部换色或五官跃变')
    print('回读通过，第13到16帧下缘标记',marks[12:16],'第15至29帧最大间隙面积',max(gaps[14:29]))
    print('新稿相邻变化峰值', f)


if __name__=='__main__':
    verify(Path(sys.argv[1]))
    if len(sys.argv)>2:
        print('旧稿相邻变化峰值',face_report(Path(sys.argv[2])))
