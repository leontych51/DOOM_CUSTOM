from PIL import Image,ImageOps,ImageDraw
from artwork import ROOT,ART,NEAREST

def build():
    photo=ImageOps.exif_transpose(Image.open(ROOT/'monster3.png')).convert('RGB').resize((553,800))
    mask=Image.new('L',photo.size)
    ImageDraw.Draw(mask).polygon([(196,166),(195,96),(207,58),(239,34),(286,20),(326,18),(365,30),(391,56),(404,93),(403,139),(397,176),(409,177),(411,195),(401,229),(389,243),(379,278),(357,308),(328,326),(294,329),(260,310),(236,283),(218,253),(203,246),(186,222),(180,191),(182,172)],fill=255)
    head=photo.convert('RGBA');head.putalpha(mask);head=head.crop(mask.getbbox())
    preview=photo_soldier(head,'POSS','SNTL','sentinel',85)
    board=Image.new('RGB',(700,400),'#20262a')
    cut=head.resize((245,330));board.paste(cut,(30,25),cut)
    mob=preview.resize((260,360),NEAREST);board.paste(mob,(315,20),mob)
    board.save(ART/'monster3-likeness.png')


def photo_soldier(head, source_prefix, prefix, folder, hair_base):
    import struct
    from artwork import export
    wad=(ROOT/'BUILD/data/freedoom2.wad').read_bytes()
    _,count,directory=struct.unpack_from('<4sII',wad)
    lumps={name.rstrip(b'\0').decode():wad[start:start+size]
           for start,size,name in struct.iter_unpack('<II8s',wad[directory:directory+count*16])}
    palette=lumps['PLAYPAL']
    preview=None
    for name,data in lumps.items():
        if not name.startswith(source_prefix) or len(name) not in (6,8):
            continue
        width,height,left,top=struct.unpack_from('<4h',data)
        base=Image.new('RGBA',(width,height))
        for x in range(width):
            offset=struct.unpack_from('<I',data,8+x*4)[0]
            while data[offset]!=255:
                y,length=data[offset:offset+2]
                for j in range(length):
                    index=data[offset+3+j]
                    base.putpixel((x,y+j),tuple(palette[index*3:index*3+3])+(255,))
                offset+=length+4
        # Keep the original soldier's gun, clothing, movement and death poses.
        im=base.resize((width*3,height*3),NEAREST)
        frame,direction=name[4],name[5]
        if frame in 'ABCDEFG' and direction in '12378':
            pixels=[x for y in range(min(9,height)) for x in range(width) if base.getpixel((x,y))[3]]
            center=round(sum(pixels)/len(pixels))*3 if pixels else left*3
            ImageDraw.Draw(im).rectangle((center-23,0,center+23,37),fill=(0,0,0,0))
            face=ImageOps.mirror(head) if direction in '78' else head
            face=face.resize((47,62),Image.Resampling.LANCZOS)
            im.alpha_composite(face,(center-23,-4))
        elif frame in 'ABCDEFG':
            # Rear-facing helmet pixels become grey hair.
            px=im.load()
            for y in range(min(30,im.height)):
                for x in range(im.width):
                    r,g,b,alpha=px[x,y]
                    if alpha:
                        grey=min(225,hair_base+(r+g+b)//3)
                        px[x,y]=(grey,grey,grey-8,alpha)
        export(im,'sprites/'+folder+'/'+prefix+name[4:]+'.png',(left*3,top*3))
        if name==source_prefix+'A1': preview=im
    return preview
