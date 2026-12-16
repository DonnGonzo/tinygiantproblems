import sys
from PIL import Image, ImageDraw
prefix,cx,cy,cz,size,step=sys.argv[1],*map(float,sys.argv[2:7])
maps={'top':(cx,cy,1),'side':(cy,cz,1),'front':(cx,cz,1),'bottom':(cx,cy,-1)}
for n,(u0,v0,sv) in maps.items():
    try: im=Image.open(f'{prefix}_{n}.png').convert('RGB')
    except FileNotFoundError: continue
    W=im.width;d=ImageDraw.Draw(im);k=W/size
    import math
    g=math.floor((u0-size/2)/step)*step
    while g<u0+size/2:
        x=(g-u0)*k+W/2;d.line([(x,0),(x,W)],fill=(255,80,80) if abs(g)<1e-6 else (90,90,90),width=1);d.text((x+2,2),f'{g:g}',fill=(255,255,0));g+=step
    g=math.floor((v0-size/2)/step)*step
    while g<v0+size/2:
        y=W/2-(g-v0)*k*sv;d.line([(0,y),(W,y)],fill=(255,80,80) if abs(g)<1e-6 else (90,90,90),width=1);d.text((2,y+2),f'{g:g}',fill=(255,255,0));g+=step
    im.save(f'{prefix}_{n}_grid.png')
