"""Fit the actual photograph to the patrol armor, then compile its eight-angle animation."""
from PIL import Image, ImageDraw, ImageOps
from artwork import ART, ROOT, BOX, NEAREST, cell, export_monster_frames


def build():
    photo = ImageOps.exif_transpose(Image.open(ROOT/'monster2.jpg')).convert('RGB')
    # Coordinates are normalized to the supplied 640x854 photograph.
    photo = photo.resize((640,854), Image.Resampling.LANCZOS)
    crop = photo.crop((260,188,380,374)).resize((480,744), Image.Resampling.LANCZOS)
    head = crop.convert('RGBA')
    outline = [(43,310),(42,238),(53,183),(62,139),(82,107),(116,78),(160,55),
               (211,39),(257,35),(309,45),(354,68),(390,102),(408,153),(419,218),
               (440,277),(459,286),(469,313),(466,354),(457,389),(437,411),
               (422,421),(419,474),(420,514),(400,554),(365,590),(324,620),
               (275,640),(233,643),(193,625),(157,600),(127,565),(102,529),
               (85,486),(69,444),(57,396)]
    mask = Image.new('L',head.size)
    ImageDraw.Draw(mask).polygon(outline,fill=255)
    head.putalpha(mask)
    head = head.crop(mask.getbbox())
    head.save(ART/'patrol-photo-head.png')
    sheet = Image.open(ART/'patrol-turnaround.png').convert('RGBA')
    poses=[]
    # Five visible-face views use source photo pixels. Rear views use the atlas.
    placements = {0:(222,0,110,147), 1:(207,0,110,147), 2:(194,2,94,139),
                  6:(212,0,94,139), 7:(246,0,110,147)}
    for i in range(8):
        tile=cell(sheet,i)
        if i in placements:
            cx,y,w,h=placements[i]
            # Remove the atlas head before fitting the photograph into the collar.
            draw=ImageDraw.Draw(tile)
            draw.rectangle((cx-62,0,cx+64,106),fill=(0,0,0,0))
            draw.polygon([(cx-48,100),(cx+43,100),(cx+25,139),(cx-28,139)],fill=(0,0,0,0))
            source=ImageOps.mirror(head) if i in (6,7) else head
            tile.alpha_composite(source.resize((w,h),Image.Resampling.LANCZOS),(cx-w//2,y))
        tile=tile.resize((147,147),BOX)
        tile.putalpha(tile.getchannel('A').point(lambda a:255 if a>130 else 0))
        poses.append(tile)
    export_monster_frames(poses,'patrol','PTRL')
    preview=Image.new('RGB',(900,460),'#1c242c')
    ref=crop.resize((270,419),Image.Resampling.LANCZOS)
    preview.paste(ref,(12,20))
    cut=head.resize((245,360),Image.Resampling.LANCZOS)
    preview.paste(cut,(315,25),cut)
    mob=poses[0].resize((340,340),NEAREST)
    preview.paste(mob,(555,70),mob)
    preview.save(ART/'patrol-likeness.png')
    contact=Image.new('RGB',(588,294),'#1c242c')
    for i,tile in enumerate(poses):
        contact.paste(tile,(147*(i%4),147*(i//4)),tile)
    contact.save(ART/'patrol-directions.png')
    return poses


if __name__=='__main__':
    build()
