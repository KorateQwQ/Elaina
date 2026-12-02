"""Bake the straight-alpha fire skin and its registered emission tile; U repeats."""
from math import sin, tau, exp, floor
from pathlib import Path
from PIL import Image, ImageFilter

root = Path(__file__).resolve().parents[2]
kl = root.parent / 'KL/Effects/Tex'
fire = root / 'ElainaModSkills/Skills/Fire'
w, h = 512, 128
ramp = Image.open(fire / 'FireTornadoFireRamp.png').convert('RGB')
water = Image.open(kl / '水波.png').convert('L')
wind = Image.open(kl / 'Wind/wind1.png').convert('RGBA').getchannel('A')
noise = Image.open(kl / 'Noise/Eff_Noise_20.png').convert('L')


def sample(im, u, v):
    x, y = u * im.width - .5, v * im.height - .5
    i, j = floor(x), floor(y)
    dx, dy = x-i, y-j
    def at(a,b): return im.getpixel((a % im.width,b % im.height))
    return ((1-dy)*((1-dx)*at(i,j) + dx*at(i+1,j)) + dy*((1-dx)*at(i,j+1) + dx*at(i+1,j+1))) / 255


def sat(v):
    return min(1, max(0, v))


skin = Image.new('RGBA', (w, h))
heat = Image.new('L', (w, h))
for x in range(w):
    u = (x + .5) / w
    for y in range(h):
        v = (y + .5) / h
        warp = .058 * sin(tau*u) + .032 * sin(tau*3*u + 1) + .085 * (sample(noise, u, v*.6) - .5)
        z = v - warp
        fold = sample(wind, u + .22*z, 1.9*z + .19*sin(tau*u))
        grain = sample(water, 2*u - .38*z, 2.6*z + warp)
        broken = sample(noise, 3*u + .2*z, z*2.1)
        # Signed field: both the silhouette and slits in the skin get the SAME scorched lip.
        field = .22 - abs(z - .50) + .13*(fold-.38) + .20*(grain-.50) + .10*(broken-.50)
        slit = abs(z - (.52 + .11*sin(tau*u+1) + .08*(grain-.5))) - .082 * sat(2.4*(broken-.36))
        field = min(field, slit)
        coverage = sat(field * 73 + .5)
        edge = exp(-(field / .017)**2) * sat(1.95*(grain+.47*fold-.34))
        ember = sat(.02 + .60*grain**2 + .37*fold + .10*broken + .54*edge)
        rgb = ramp.getpixel((round(255*ember), 0)) if coverage else (0, 0, 0)
        skin.putpixel((x,y), (*rgb, round(255*coverage)))
        heat.putpixel((x,y), round(255*sat(edge + coverage*.24*max(0, ember-.58))))

# Pad horizontally before filtering so light crosses the U seam without a join.
wrapped = Image.new('L', (3*w,h))
for i in range(3): wrapped.paste(heat,(i*w,0))
halo = wrapped.filter(ImageFilter.GaussianBlur(4)).crop((w,0,2*w,h))
atlas = Image.new('RGBA', (w,2*h))
atlas.paste(skin)
for y in range(h):
    for x in range(w):
        hot = heat.getpixel((x,y))/255
        glow = halo.getpixel((x,y))/255
        a = sat(hot + .75*glow) * sat(min(y,h-1-y)/4)
        if round(255*a):
            atlas.putpixel((x,h+y), (255,round(55+129*hot),round(13+76*hot**2),round(255*a)))
assert all(not atlas.getpixel((x,y))[3] for x in range(w) for y in (0,h-1,h,2*h-1))
atlas.save(fire / 'FireTornadoRibbon.png')

