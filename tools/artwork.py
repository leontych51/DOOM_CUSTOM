"""Compile original sprite sheets into anchored GZDoom sprite frames."""
from pathlib import Path
from struct import pack
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageOps, ImageEnhance, ImageFont, PngImagePlugin

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'art'
OUT = ROOT / 'src/content'
NEAREST = Image.Resampling.NEAREST
BOX = Image.Resampling.BOX


def export(im, path, offset=None):
    target = OUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    metadata = PngImagePlugin.PngInfo()
    if offset is not None:
        metadata.add(b'grAb', pack('>ii', *offset))
    im.save(target, pnginfo=metadata)


def crisp(im, colors=120):
    alpha = im.getchannel('A').point(lambda a: 255 if a > 130 else 0)
    color = im.convert('RGB').quantize(colors=colors, dither=Image.Dither.NONE).convert('RGBA')
    color.putalpha(alpha)
    return color


def actual_face():
    # Landmarks in the normalized source crop. The source supplies all visible facial features.
    photo = ImageOps.exif_transpose(Image.open(ROOT/'monster.jpg')).convert('RGB')
    w, h = photo.size
    crop = photo.crop((int(w*.23), int(h*.012), int(w*.75), int(h*.45))).resize((530,665))
    head = crop.convert('RGBA')
    outline = [(43,310),(44,220),(47,171),(66,122),(102,100),(115,64),(153,49),
               (184,47),(217,29),(264,20),(324,20),(362,29),(404,50),(434,83),
               (451,117),(464,157),(468,206),(457,258),(450,312),(472,304),(488,307),
               (497,320),(497,343),(487,384),(472,422),(451,449),(427,469),(420,514),
               (397,547),(385,580),(352,609),(308,632),(253,647),(201,636),(157,629),
               (111,606),(86,575),(74,548),(64,505),(62,455),(54,417),(49,385),
               (36,356),(29,329),(30,317)]
    mask = Image.new('L',head.size)
    ImageDraw.Draw(mask).polygon(outline,fill=255)
    head.putalpha(mask)
    eyes = ImageDraw.Draw(head)
    for x,y in [(115,354),(272,349)]:
        eyes.ellipse((x-12,y-7,x+11,y+8),fill=(252,11,22))
        eyes.ellipse((x-4,y-5,x+3,y+6),fill=(94,4,10))
        eyes.point((x-4,y-4),fill=(255,209,152))
        eyes.rectangle((x+4,y+1,x+8,y+4),fill=(255,49,32))
    return crop, head.crop(mask.getbbox())


def cell(sheet, i):
    w,h=sheet.size
    return sheet.crop((round(i%4*w/4),round(i//4*h/2),round((i%4+1)*w/4),round((i//4+1)*h/2)))


def angles(face, red_eyes=True):
    sheet=Image.open(ART/'turnaround.png').convert('RGBA')
    poses=[]
    for i in range(8):
        tile=cell(sheet,i)
        tile_width=tile.width
        if i in (0,1,7):
            # Mask out the superseded painted face then fit the traced head within the gorget.
            cx=[223,180,0,0,0,0,0,268][i]
            if i==7: cx=254
            replacement=ImageOps.mirror(face) if i==7 else face
            newhead=replacement.resize((139,177),Image.Resampling.LANCZOS)
            tile.alpha_composite(newhead,(cx-69,0 if i!=7 else 2))
        if i in (2,6):
            # Visible eye on the unseen side is reconstructed in profile.
            eye=(125,92) if i==2 else (306,92)
            draw=ImageDraw.Draw(tile)
            draw.ellipse((eye[0]-3,eye[1]-1,eye[0]+2,eye[1]+1),fill=(236,36,26))
        tile=crisp(tile.resize((147,147),BOX),168)
        if red_eyes and i in (0,1,7):
            # At gameplay resolution each iris is only two pixels wide.
            left = cx-69
            for ex,ey in [(115,354),(272,349)]:
                frac=(ex-29)/469
                px=round((left+139*(1-frac if i==7 else frac))*147/tile_width)
                py=round(((2 if i==7 else 0)+(ey-20)*177/628)*147/444)
                tile.putpixel((px,py),(255,22,32,255))
                tile.putpixel((px-1,py),(185,10,19,255))
        poses.append(tile)
    return poses


def animate(base, phase, stride, attack=0, recoil=0):
    # Inverse skinning on a pixel grid, with distinct arm and leg weights.
    a=np.asarray(base)
    y,x=np.indices(a.shape[:2],dtype=float)
    u=(x-73)/73
    legs=np.clip((y-77)/47,0,1)
    arms=np.clip((abs(u)-.32)*3.2,0,1)*np.exp(-((y-89)/33)**2)
    side=np.tanh(u*7)
    dx=stride*(side*legs*.38+side*arms*.60)*phase + recoil*(1-y/147)*3
    dy=stride*(side*legs-side*arms*.85)*phase+abs(phase)*2*(1-legs)
    dy+=attack*arms*30
    sx=np.rint(x-dx).astype(int)
    sy=np.rint(y+dy).astype(int)
    valid=(sx>=0)&(sx<147)&(sy>=0)&(sy<147)
    arr=np.zeros_like(a)
    arr[valid]=a[sy[valid],sx[valid]]
    return Image.fromarray(arr)


def monsters():
    crop,face=actual_face()
    poses=angles(face)
    export_monster_frames(poses, 'warden', 'WARD')
    board=Image.new('RGB',(960,440),'#19201e')
    board.paste(crop.resize((306,385),Image.Resampling.LANCZOS),(9,20))
    pixel=crisp(face.resize((145,193),BOX),100).resize((276,367),NEAREST)
    board.paste(pixel,(335,25),pixel)
    sprite=poses[0].resize((335,335),NEAREST)
    board.paste(sprite,(622,56),sprite)
    board.save(ART/'likeness.png')
    return poses


def export_monster_frames(poses, folder, prefix):
    for direction,base in enumerate(poses,1):
        for frame,phase,stride,attack,recoil in [
                ('A',0,0,0,0),('B',.6,1,0,0),('C',1,5,0,0),('D',0,5,0,0),
                ('E',-1,5,0,0),('F',-.3,5,0,0),('G',1,10,0,0),('H',.3,10,0,0),
                ('I',-1,10,0,0),('J',-.3,10,0,0),('K',0,1,.6,0),('L',0,0,1,0),
                ('M',.4,4,.23,1),('N',-.6,4,.1,-2)]:
            out=animate(base,phase,stride,attack,recoil)
            if frame=='L':
                d=ImageDraw.Draw(out)
                for x in (23,124):
                    d.polygon([(x-7,75),(x-2,72),(x,65),(x+2,71),(x+8,72),(x+3,75),(x,81)],fill='#ff5832')
                    d.ellipse((x-2,71,x+2,75),fill='#fff5be')
            export(out,'sprites/'+folder+'/'+prefix+frame+str(direction)+'.png',(74,144))
        for frame,tilt,ratio in [('O',-10,.87),('P',-32,.67),('Q',-65,.51),('R',-87,.42)]:
            fallen=base.rotate(tilt,NEAREST,expand=True)
            fallen=fallen.crop(fallen.getbbox())
            fallen=fallen.resize((fallen.width,round(fallen.height*ratio)),NEAREST)
            export(fallen,'sprites/'+folder+'/'+prefix+frame+str(direction)+'.png',(fallen.width//2,fallen.height-2))


def weapons():
    sheet=Image.open(ART/'arsenal.png').convert('RGBA')
    for i,(name,flash,frames,flashes,width,height) in enumerate([
        ('PUNG',None,4,0,143,64),('PISG','PISF',5,1,60,79),('SHTG','SHTF',4,2,91,79),
        ('CHGG','CHGF',2,2,112,82),('MISG','MISF',2,4,106,82),
        ('PLSG','PLSF',2,2,111,85),('BFGG','BFGF',3,2,144,85)]):
        base=cell(sheet,i)
        base.putalpha(base.getchannel('A').point(lambda a:255 if a>154 else 0))
        base=crisp(base.crop(base.getbbox()).resize((width,height),BOX))
        for j in range(frames):
            im=base.copy()
            if i==0 and j:
                fist=base.crop((0,0,width//2,height))
                im=Image.new('RGBA',(width,height+14))
                im.alpha_composite(fist.resize((width//2+j*3,height+4*j),NEAREST),(27,0))
            elif i==2 and j:
                im=base.rotate(-5*j,NEAREST,expand=True)
            elif i==3 and j:
                im=ImageOps.mirror(base)
            elif j:
                im=base.resize((width+2*j,height+2*j),NEAREST)
            y=169-im.height+min(11,j*3)
            export(im,'sprites/arsenal/'+name+chr(65+j)+'0.png',(-(160-im.width//2),-y))
        for j in range(flashes):
            rng=random.Random(i*8+j)
            size=26+i*4
            im=Image.new('RGBA',(size*2,size*2))
            d=ImageDraw.Draw(im)
            for scale,col in [(1,['#ea5525','#5ba8ff','#56ed65'][0 if i<5 else i-4]),(.63,'#ffec99'),(.30,'#ffffe0')]:
                points=[]
                for k in range(18):
                    r=size*scale*(rng.uniform(.65,1) if k%2==0 else .22)
                    points.append((size+math.cos(k*math.pi/9)*r,size+math.sin(k*math.pi/9)*r))
                d.polygon(points,fill=col)
            export(im,'sprites/arsenal/'+flash+chr(65+j)+'0.png',(-(160-size),-(169-height-size+5)))


if __name__=='__main__':
    monsters()
    weapons()

