from pathlib import Path
import sys
from PIL import Image, ImageDraw
p=Path(sys.argv[1]); frames=[]
for f in sorted(p.glob('kl-[0-9][0-9][0-9].png')):
    with Image.open(f) as im: frames.append(im.convert('RGB'))
frames[0].save(p/'fire-ribbon-kl.gif',save_all=True,append_images=frames[1:],duration=[(30,30,40)[i%3] for i in range(len(frames))],loop=0,disposal=1)
on=frames[-1]; off=Image.open(p/'kl-off.png').convert('RGB'); bg=off.getpixel((0,0))
outside=sum(b==bg and a[0]-b[0]>=8 for a,b in zip(on.getdata(),off.getdata()))
if outside<100: raise ValueError(f'KL Bloom did not illuminate the background: {outside} pixels')
print(f'KL outside-surface halo: {outside} background pixels gained >=8 red levels')
w,h=on.size; sheet=Image.new('RGB',(w,h*2)); sheet.paste(off); sheet.paste(on,(0,h));draw=ImageDraw.Draw(sheet)
for y,label in [(0,'BLOOM OFF'),(h,'KL BLOOM ON')]: draw.text((14,y+12),label,fill='#d8cfbb')
sheet.save(p/'kl-comparison.png')

# Per-source maps use the same HDR readback and display transfer in Study.InspectSources.
sources=Image.new('RGB',(w*2,h*2)); label=ImageDraw.Draw(sources)
for i,(name,title) in enumerate([('source-body','01 / BODY OVERFLOW'),('source-edge','02 / ADDED EDGE OVERFLOW'),('body-only','03 / BODY + KL BLOOM'),('kl-083','04 / BODY + EDGE + KL BLOOM')]):
    x,y=i%2*w,i//2*h
    with Image.open(p/(name+'.png')) as im:sources.paste(im.convert('RGB'),(x,y))
    label.text((x+14,y+12),title,fill='#d8cfbb')
sources.save(p/'edge-budget.png')
