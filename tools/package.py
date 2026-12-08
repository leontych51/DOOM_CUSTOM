"""Build the offline campaign from the editable sources."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import json
import random

from PIL import Image,ImageDraw,ImageFont,ImageEnhance
import artwork, audio, maps, patrol, third, fourth, new_faces

ROOT=artwork.ROOT
OUT=artwork.OUT
BUILD=ROOT/'BUILD'
SPECS=json.loads((ROOT/'src/maps/campaign.json').read_text(encoding='utf8'))


def font(name,size):
    return ImageFont.truetype(str(Path('C:/Windows/Fonts')/name),size)


def screens():
    death = Image.new('RGBA',(1200,200))
    draw = ImageDraw.Draw(death)
    face = font('times.ttf',108)
    text = 'НА КАЗАРМУ!'
    spacing = 12
    width = sum(face.getlength(char) for char in text) + spacing*(len(text)-1)
    x = (1200-width)/2
    for char in text:
        draw.text((x,36),char,font=face,fill='#98221e')
        x += face.getlength(char)+spacing
    artwork.export(death,'graphics/HXDEATH.png')
    back=Image.open(ROOT/'art/reactor.png').convert('RGB').resize((640,360),Image.Resampling.BOX)
    for name in ('TITLEPIC','HXEND','INTERPIC'):
        im=back.copy()
        d=ImageDraw.Draw(im)
        if name in ('TITLEPIC','HXEND'):
            left=36
            d.rectangle((left,86,left+26,89),fill='#f44a31')
            d.text((left+34,80),'НИИ «ГОРИЗОНТ»   /   СЕКТОР 09',font=font('consolab.ttf',11),fill='#d2c8a9')
            d.text((left-2,105),'КРАСНЫЙ' if name=='TITLEPIC' else 'ЯДРО',font=font('impact.ttf',53),fill='#e8dfbf',stroke_width=1,stroke_fill='#291a18')
            d.text((left-2,156),'КОНТУР' if name=='TITLEPIC' else 'ЗАГЛУШЕНО',font=font('impact.ttf',66 if name=='TITLEPIC' else 49),fill='#ee4833',stroke_width=1,stroke_fill='#321711')
            line='ПРОТОКОЛ ИЗОЛЯЦИИ' if name=='TITLEPIC' else 'Карантин снят. Канал связи восстановлен.'
            d.text((left,245),line,font=font('consolab.ttf',12),fill='#c0b59b')
            if name=='TITLEPIC':
                d.text((left,323),'ENTER   /   ГЛАВНОЕ МЕНЮ',font=font('consolab.ttf',10),fill='#ddd3bc')
        else:
            im=ImageEnhance.Brightness(im).enhance(.50)
        artwork.export(im,'graphics/'+name+'.png')
    logo=Image.new('RGBA',(158,36))
    ImageDraw.Draw(logo).text((0,0),'КРАСНЫЙ КОНТУР',font=font('impact.ttf',20),fill='#f1c99a',stroke_width=1,stroke_fill='#712e25')
    artwork.export(logo,'graphics/M_DOOM.png')
    panel=Image.new('RGB',(202,176),'#181c1d')
    pd=ImageDraw.Draw(panel)
    pd.rectangle((0,0,201,175),outline='#5f6661')
    pd.rectangle((3,3,198,172),outline='#303637')
    pd.rectangle((12,43,189,44),fill='#4e4b43')
    pd.rectangle((12,43,44,44),fill='#b14332')
    for x in (4,196):
        for y in (4,170): pd.point((x,y),fill='#aaa593')
    artwork.export(panel,'graphics/HXMENU.png')
    for s in SPECS:
        i=SPECS.index(s)+1
        tf=font('impact.ttf',18)
        name=s['name'].upper()
        tag=Image.new('RGBA',(round(tf.getlength(name))+6,26))
        ImageDraw.Draw(tag).text((3,0),name,font=tf,fill='#e8dfbf',stroke_width=1,stroke_fill='#362721')
        artwork.export(tag,f'graphics/HXNAME{i}.png')
        im=Image.new('RGB',(128,128),'#2d393b')
        d=ImageDraw.Draw(im)
        for y in range(128):
            for x in range(128):
                v=((x*7+y*13+x*y)%17)//3
                d.point((x,y),fill=(34+v,44+v,45+v))
        d.rectangle((2,18,125,108),fill='#182024',outline='#80908a',width=2)
        d.rectangle((6,22,121,42),fill='#'+s['color'])
        d.text((10,24),'HORIZON  /  R&D',font=font('consolab.ttf',12),fill='#171b1c')
        d.text((10,41),f'{i:02}',font=font('impact.ttf',41),fill='#e0d1a9')
        d.text((12,86),s['code'],font=font('consolab.ttf',13),fill='#dcb692')
        for x in (4,122):
            for y in (20,104): d.point((x,y),fill='#e9cd9f')
        artwork.export(im,f'textures/SIG{i:02}.png')
    rng=random.Random(93)
    for name,color,label in [('HXBLUE','#3d9bff','BLUE'),('HXRED','#ec3c35','RED'),
                             ('HXGOLD','#f3c344','GOLD'),('HXEXIT','#86cc86','EXIT')]:
        im=Image.new('RGB',(112,128))
        d=ImageDraw.Draw(im)
        for y in range(128):
            for x in range(112):
                n=rng.randrange(9)+max(0,12-abs(y%25-4)*3)
                d.point((x,y),fill=(43+n,50+n,51+n))
        for x in (4,102):
            d.rectangle((x,0,x+5,127),fill='#151b1c')
            for y in range(12,122,16): d.rectangle((x+1,y,x+3,y+8),fill=color)
        for y in (17,54,93,123):
            d.line((11,y,100,y),fill='#101617',width=2)
            d.line((11,y+2,100,y+2),fill='#6b7170')
        d.line((56,0,56,128),fill='#141c1d',width=3)
        d.rectangle((27,32,84,51),fill='#1d2626',outline='#92958b')
        d.text((33,33),label,font=font('consolab.ttf',17),fill=color)
        for k in range(3): d.polygon([(34+k*15,71),(41+k*15,78),(41+k*15,82),(34+k*15,75)],fill='#b9aa78')
        artwork.export(im,'textures/'+name+'.png')
    for name in ['HXLAMP','HXVENT','HXCORE']:
        im=Image.new('RGB',(64,128))
        d=ImageDraw.Draw(im)
        for y in range(128):
            v=35+round(10*(y%32)/32)
            for x in range(64):
                n=rng.randrange(9)
                d.point((x,y),fill=(v+n,v+4+n,v+7+n))
        for x in (1,60): d.rectangle((x,0,x+1,127),fill='#172527')
        for y in (5,64,122):
            for x in (4,58): d.rectangle((x,y,x+1,y+1),fill='#a8a095')
        if name=='HXVENT':
            for y in range(14,115,6):
                d.rectangle((9,y,54,y+4),fill='#12191a');d.line((10,y,53,y),fill='#849087')
        elif name=='HXCORE':
            for x in (9,25,41):
                d.rectangle((x,4,x+11,124),fill='#542622')
                d.rectangle((x+3,4,x+6,124),fill='#ff5038')
                for y in range(10,125,15): d.rectangle((x-2,y,x+13,y+2),fill='#605148')
        else:
            for y in (17,71):
                d.rectangle((17,y,46,y+36),fill='#101b1b',outline='#635e4c',width=2)
                for x in (22,30,38): d.rectangle((x,y+5,x+3,y+31),fill='#ffe6a5')
        artwork.export(im,'textures/'+name+'.png')


def metadata():
    lines=['gameinfo {','AddEventHandlers = "BarracksDeathScreen"','titlepage = "TITLEPIC"','creditpage = "TITLEPIC"',
           'titlemusic = "HX00"','titletime = 3600','intermissionmusic = "HX00"','}',
           'clearepisodes','episode MAP01 { name = "Красный контур" }']
    for i,spec in enumerate(SPECS,1):
        nextmap=f'"MAP{i+1:02}"' if i<5 else 'EndPic, "HXEND"'
        lines+= [f'map MAP{i:02} "{spec["name"]}"', '{',f'levelnum = {i}',f'next = {nextmap}',
                 f'music = "HX{i:02}"','sky1 = "SKY1"',f'par = {150+i*35}',
                 f'titlepatch = "HXNAME{i}"','nojump','nocrouch','cluster = 99','}']
    lines+=['cluster 99 {','flat = "FLOOR4_8"','music = "HX00"','}']
    (OUT/'MAPINFO').write_text('\n'.join(lines),encoding='utf8')
    content=[]
    for name in ['MainMenu','MainMenuTextOnly']:
        content.append(f'ListMenu "{name}" {{\nStaticPatch 59, 9, "HXMENU"\nStaticPatch 79, 19, "M_DOOM"\nPosition 99, 60\nLineSpacing 17')
        for label,key,menu in [('Новая игра','n','PlayerclassMenu'),('Продолжить','l','LoadGameMenu'),
                               ('Сохранить','s','SaveGameMenu'),('Настройки','o','OptionsMenu'),
                               ('Управление','c','CustomizeControls'),('Выход','q','QuitMenu')]:
            content.append(f'TextItem "{label}", "{key}", "{menu}"')
        content.append('}')
    (OUT/'MENUDEF').write_text('\n'.join(content),encoding='utf8')


def pack():
    target=BUILD/'data/REDLINE.pk3'
    with ZipFile(target,'w',ZIP_DEFLATED,compresslevel=7) as z:
        for path in sorted(OUT.rglob('*')):
            if path.is_file(): z.write(path,path.relative_to(OUT).as_posix())
    print('Packed',target,target.stat().st_size)

if __name__=='__main__':
    artwork.monsters()
    patrol.build()
    third.build()
    fourth.build()
    new_faces.build()
    artwork.weapons()
    audio.build()
    maps.build()
    screens()
    metadata()
    pack()

