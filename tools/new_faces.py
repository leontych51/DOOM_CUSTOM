from PIL import Image,ImageOps,ImageDraw
from artwork import ROOT,ART,NEAREST,angles,export_monster_frames
from third import photo_soldier

def cut_head(filename,size,outline):
    photo=ImageOps.exif_transpose(Image.open(ROOT/filename)).convert('RGB').resize(size)
    mask=Image.new('L',size)
    ImageDraw.Draw(mask).polygon(outline,fill=255)
    photo=photo.convert('RGBA')
    photo.putalpha(mask)
    return photo.crop(mask.getbbox())

def preview(head,mob,name):
    board=Image.new('RGB',(700,400),'#20262a')
    face=head.resize((245,340))
    board.paste(face,(20,25),face)
    mob=mob.resize((350,350),NEAREST)
    board.paste(mob,(315,25),mob)
    board.save(ART/name)

def build():
    head=cut_head('monster4.png',(464,700),[(119,147),(121,96),(131,67),(152,42),(184,24),(220,20),(258,29),(287,44),(303,66),(308,109),(305,147),(315,144),(319,154),(313,181),(306,194),(304,227),(289,265),(263,290),(232,309),(207,310),(174,290),(150,264),(135,239),(127,204),(122,196),(120,173),(116,155)])
    mob=photo_soldier(head,'CPOS','GUN4','gunner',15)
    preview(head,mob,'monster4-new-likeness.png')
    head=cut_head('monster5.png',(467,700),[(165,325),(163,300),(171,278),(188,262),(213,253),(235,252),(256,261),(267,279),(273,303),(273,328),(279,327),(279,350),(272,367),(268,387),(254,409),(236,422),(215,428),(194,419),(178,399),(168,376),(163,360),(162,339)])
    poses=angles(head,red_eyes=False)
    for im in poses:
        px=im.load()
        for y in range(27,147):
            for x in range(147):
                if 48<x<101 and y<58:
                    continue
                r,g,b,a=px[x,y]
                if g>r*.8 and b>r*.8: px[x,y]=(min(255,int(b*1.55)),int(r*.45),min(255,int(g*1.8)),a)
                elif r>g*1.25: px[x,y]=(min(255,int(r*1.5)),min(255,int(r*1.1)),int(b*.65),a)
    export_monster_frames(poses,'overlord','BOS5')
    preview(head,poses[0],'monster5-likeness.png')
