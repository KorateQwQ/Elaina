from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
# The cover is drawn on a 30-pixel grid. Each authored pixel occupies 2×2 texels.
BOOKS = [
    ('水', ('#122b48','#18536a','#247e90','#49acb4','#79e8ed','#dbfff4'), [
        '....h..','...hm..','..hmmm.','.hmmms.','hmmmass','hmmaass','mmmmass','.sssss.','..sss..']),
    ('火焰', ('#442035','#792d3c','#a0463d','#c76643','#ff9b47','#fff1ac'), [
        '....m..','...mm..','.m.mm..','.mmmmm.','mmmamm.','mmmaamm','mmhaamm','.hhham.','..mmm..']),
    ('寒冰', ('#222e55','#384b7c','#546f9e','#7792bb','#8ce3ff','#f0fffd'), [
        '...h...','..aha..','.asham.','mashamm','.asham.','.asmam.','..shm..','...m...']),
    ('雷电', ('#30203f','#4b325b','#6b4372','#945e89','#ffc649','#fff5af'), [
        '...mhhm','..mhhm.','.mhhm..','mhham..','maaaaam','...ham.','..ham..','.ham...','.m.....']),
    ('风', ('#302741','#524161','#71537d','#96769a','#edbce4','#fff4e4'), [
        '.....hh','...hhhm','..hhham','.hham..','.hhaam.','hhamm..','hham...','ham....','m......']),
    ('治疗', ('#1f3436','#315745','#467152','#669366','#c1e99a','#ffefcd'), [
        '...hh...','..mhhm..','hm.hh.mh','hhhmmhhh','.mhhhhm.','...am...','.mmammm.','..maam..','....m...']),
]


def paint(colors, emblem):
    ink, dark, leather, bevel, accent, light = colors
    art = Image.new('RGBA', (30, 30))
    d = ImageDraw.Draw(art)
    brass, gold, glint = '#906353', '#d4a568', '#ffe1a0'
    outline = '#241f32'
    def poly(points, fill):
        d.polygon(points, fill=fill)
    def line(points, fill):
        d.line(points, fill=fill)
    # Back board, stepped page block and a notched silk marker.
    poly([(4,9),(17,5),(20,6),(24,20),(23,21),(10,25),(8,24)], outline)
    line([(9,24),(10,24),(23,20)], dark)
    poly([(7,11),(19,7),(23,19),(22,20),(10,24),(8,23)], '#887278')
    poly([(9,20),(22,16),(22,19),(10,23)], '#d2ae92')
    line([(10,22),(21,18)], '#ffdfaf')
    line([(14,22),(20,20)], '#b48d80')
    poly([(15,21),(18,20),(19,24),(17,23),(16,25)], outline)
    line([(16,21),(17,23)], bevel)
    d.point((17,21), accent)
    # The continuous dark outline and the rolled spine survive downscaling.
    poly([(4,9),(5,8),(18,4),(19,5),(23,17),(23,18),(10,22),(8,22),(4,10)], outline)
    poly([(5,9),(18,5),(22,17),(9,21)], dark)
    poly([(8,9),(18,6),(21,16),(12,19)], leather)
    line([(9,9),(17,6)], bevel)
    line([(12,19),(21,16)], ink)
    line([(5,10),(8,19)], bevel)
    line([(7,9),(11,20)], ink)
    # Raised bands on the spine and folded metal corner pieces.
    for x,y in [(5,10),(8,18)]:
        line([(x,y),(x+2,y-1)], gold)
        d.point((x,y), glint)
        line([(x,y+1),(x+2,y)], brass)
    poly([(15,6),(18,5),(19,8),(17,7)], gold)
    line([(16,6),(18,5)], glint)
    d.point((18,7), brass)
    poly([(19,17),(21,14),(22,17)], gold)
    d.point((21,15), glint)
    d.point((20,17), brass)
    # Cast one solid pixel of shadow before painting the enamel inlays.
    colors_by_key = {'s': dark, 'm': accent, 'a': bevel, 'h': light}
    pixels = [(11+x,8+y,key) for y,row in enumerate(emblem)
              for x,key in enumerate(row) if key != '.']
    for x,y,key in pixels:
        d.point((x,y+1), ink)
    for x,y,key in pixels:
        d.point((x,y), colors_by_key[key])
    return art.resize((60,60), Image.Resampling.NEAREST)


if __name__ == '__main__':
    preview = Image.new('RGB',(540,360),'#292a39')
    for index,(name,colors,emblem) in enumerate(BOOKS):
        sprite = paint(colors,emblem)
        sprite.save(OUT / f'{name}魔法书.png')
        large = sprite.resize((180,180), Image.Resampling.NEAREST)
        preview.paste(large,(index%3*180,index//3*180),large)
    preview.save(OUT / '总览.png')
