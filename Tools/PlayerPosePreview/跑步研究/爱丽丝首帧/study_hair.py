"""Read native row 07 only; never edit the hand-drawn plate or its palette."""
from collections import Counter
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from build import HERE, SRC, OUT, NN, blank, native, over, points, slot

STUDY=HERE/'用色研究'
REAR=('808b97','a1a9b2','606a74','3e4750')
FRONT=('edf0f3','c2c8cf','a1a9b2')

def rgb(im,xy):return bytes(im.getpixel(xy)[:3]).hex()

def material(im,palette):
    out=blank()
    for xy in points(im):
        if rgb(im,xy) in palette:out.putpixel(xy,im.getpixel(xy))
    return out

def counts(im):return Counter(rgb(im,xy) for xy in points(im))

def study():
    old=native(STUDY/'上一版后发.png');edited=native(HERE/'手绘原稿/02 后发.png');sample=edited.copy()
    tones={'242735':'303442','303442':'303442','41495b':'41495b','566174':'41495b'}
    for xy in points(edited):sample.putpixel(xy,tuple(bytes.fromhex(tones[rgb(edited,xy)]))+(255,))
    assert edited.getchannel('A').tobytes()==sample.getchannel('A').tobytes()
    sample.save(STUDY/'爱丽丝后发_两色试样.png')
    body=slot(SRC/'身体部分.png',7);head=slot(SRC/'Elaina2head.png',7);legs=slot(SRC/'Elaina2legs.png',7)
    front=slot(SRC/'Elaina_FrontHand_Running.png',0);rear=material(body,REAR);silver=material(head,FRONT);visible=rear.copy()
    for p in points(over(front,legs,head)):visible.putpixel(p,(0,0,0,0))
    print('后发全层',counts(rear),'合成可见',counts(visible),'头部银发',counts(silver),'银发合计色数',len(set(counts(silver))|set(counts(rear))))
    print('旧层',counts(old),'手改',counts(edited),'两色',counts(sample))
    layers=[native(p) for p in sorted((OUT/'图层').glob('*.png'))]; assert layers[1].tobytes()==edited.tobytes()
    def dressed(hair):return over(layers[0],hair,*layers[2:])
    groups=[('伊蕾娜 · 原帧',rear,over(slot(SRC/'身体部分_Orig.png',7),legs,head)),('爱丽丝 · 上一版',old,dressed(old)),('你的手改',edited,dressed(edited)),('同形 · 两色试样',sample,dressed(sample))]
    board=Image.new('RGB',(688,475),'#27303e');d=ImageDraw.Draw(board)
    def text(x,y,s,size=16):d.text((x,y),s,font=ImageFont.truetype('msyh.ttc',size),fill='#e8ecf1')
    def tile(im,x,y):
        img=im.resize((120,168),NN);d.rectangle((x,y,x+127,y+171),fill='#989aa4');board.paste(img,(x+4,y+2),img)
    text(18,9,'跑步首帧   /   后发的形状与用色',22);text(12,142,'后发',15);text(12,346,'全身',15)
    for i,(name,plate,sprite) in enumerate(groups):
        x=60+i*155;text(x,46,name);tile(plate,x,75);tile(sprite,x,284)
        for j,c in enumerate(sorted(counts(plate),key=lambda c:-counts(plate)[c])):d.rectangle((x+1+j*23,251,x+19+j*23,264),fill='#'+c)
    board.save(STUDY/'后发用色对照.png')

if __name__=='__main__':study()
