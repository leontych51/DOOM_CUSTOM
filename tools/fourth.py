from PIL import Image,ImageOps,ImageDraw
from artwork import ROOT,ART,NEAREST
from third import photo_soldier

def build():
    photo=ImageOps.exif_transpose(Image.open(ROOT/'monster4.jpg')).convert('RGB').resize((533,800))
    mask=Image.new('L',photo.size)
    ImageDraw.Draw(mask).polygon([(171,158),(169,116),(175,80),(193,52),(222,29),
        (254,17),(294,13),(331,21),(357,42),(376,72),(383,107),(382,150),
        (390,155),(394,172),(391,201),(381,223),(373,228),(366,263),
        (351,299),(330,320),(303,336),(276,341),(246,331),(222,312),
        (207,288),(196,253),(192,240),(180,238),(172,220),(168,198),(166,171)],fill=255)
    head=photo.convert('RGBA')
    head.putalpha(mask)
    head=head.crop(mask.getbbox())
    preview=photo_soldier(head,'SPOS','SHG4','shotgunner',15)
    board=Image.new('RGB',(700,400),'#20262a')
    cut=head.resize((245,340))
    board.paste(cut,(30,25),cut)
    mob=preview.resize((260,360),NEAREST)
    board.paste(mob,(315,20),mob)
    board.save(ART/'monster4-likeness.png')
