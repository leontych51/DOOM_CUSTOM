"""Generate test-only engine probes. These are never packed with the game."""
from pathlib import Path
import struct
from zipfile import ZipFile
from maps import Level, KEY, UNIT, plus
from package import SPECS,ROOT

QA=ROOT/'qa'
QA.mkdir(exist_ok=True)
with ZipFile(QA/'probe.pk3','w') as z:
    z.write(ROOT/'tools/probe.zs','ZSCRIPT')
    z.writestr('MAPINFO','gameinfo { AddEventHandlers = "RedlineProbe" statscreen_single = "RedlineTestStats" }')

def binary_lines(i):
    data=(ROOT/f'src/content/maps/MAP{i:02}.wad').read_bytes()
    _,n,offset=struct.unpack_from('<4sII',data)
    lumps={k.rstrip(b'\0'):data[a:a+b] for a,b,k in struct.iter_unpack('<II8s',data[offset:offset+16*n])}
    return list(struct.iter_unpack('<7H',lumps[b'LINEDEFS']))

def position(tile,angle=0):
    return f'netevent position {tile[0]*UNIT+56} {tile[1]*UNIT+56} {angle}'

for i,spec in enumerate(SPECS,1):
    m=Level(spec,i)
    lines=binary_lines(i)
    line=lambda action:next(j for j,v in enumerate(lines) if v[3]==action)
    gate=line(KEY[spec['key']][1])
    lift=line(62)
    secret=next(j for j,v in enumerate(lines) if v[3]==1 and v[2]&32)
    exitline=line(11)
    air=next(j for j,v in enumerate(lines) if v[3]==(33 if i==5 else 1) and not v[2]&32)
    cmd=['wait 15','god','notarget','wait 2',f'netevent activate {gate}','wait 10',
         f'netevent ceiling {gate} 0 0',position(m.key),'wait 3',f'netevent key {KEY[spec["key"]][0]}',
         f'netevent activate {gate}','wait 60',f'netevent ceiling {gate} 60 300',
         f'netevent activate {lift}','wait 40',f'netevent lift {lift} -32 60',
         f'netevent activate {secret}','wait 22',position(m.secret),'wait 5','netevent secret']
    if i==5:
        cmd.extend([f'netevent activate {air}','wait 12',f'netevent ceiling {air} 0 0',
                    position(plus(m.center('end'),(-1,0),2)),'notarget','wait 16',
                    'screenshot qa/custodian.png','wait 5','netevent boss','wait 35',
                    'netevent collectskull','wait 12','netevent key 38'])
    cmd.extend([f'netevent activate {air}','wait 60',f'netevent ceiling {air} 60 300',
                'netevent status',f'netevent activate {exitline}','wait 42',
                '+use','wait 4','-use','wait 12','+use','wait 4','-use','wait 20',
                '+attack','wait 5','-attack','wait 20','netevent status','wait 4','quit'])
    (QA/f'map{i}.cfg').write_text('; '.join(cmd)+'\n')

cmd=['wait 15','god','give weapons','give ammo','wait 3']
for weapon in ('Fist','Pistol','Shotgun','Chaingun','RocketLauncher','PlasmaRifle','BFG9000'):
    cmd.extend([f'use {weapon}','wait 55','netevent ammo','+attack','wait 50','-attack',
                'wait 35','netevent ammo'])
cmd.extend(['give health',position((19,-6)),'use Pistol','wait 60','+attack','wait 7','-attack',
            'wait 28','netevent contact','con_notifytime 0','show_messages false','wait 10',
            'screenshot qa/encounter.png','wait 5','quit'])
(QA/'arsenal.cfg').write_text('; '.join(cmd)+'\n')

# Reach each intermission through the map's own use switch, with no map-change command.
cmd=['wait 15','god','notarget','wait 4']
for i,spec in enumerate(SPECS,1):
    m=Level(spec,i)
    dx,dy=m.exit_vec
    angle={(1,0):0,(-1,0):180,(0,1):90,(0,-1):270}[(dx,dy)]
    def use():
        return ['+use','wait 3','-use']
    cmd.extend([position(m.key), 'wait 4',f'netevent key {KEY[spec["key"]][0]}',
                position(plus(m.key_gate,(-dx,-dy)),angle),'wait 3',*use(),'wait 60'])
    if i==5:
        cmd.extend(['netevent boss','wait 40','netevent collectskull','wait 4','netevent key 38'])
    cmd.extend([position(plus(m.airlock,(-dx,-dy)),angle),'wait 3',*use(),'wait 60',
                position(m.exit,angle),'wait 5',*use(),'wait 65'])
    for j in range(10): cmd.extend([*use(),'wait 14'])
    if i==5:
        cmd.extend(['wait 35','screenshot qa/finale.png'])
cmd.extend(['wait 5','quit'])
(QA/'campaign.cfg').write_text('; '.join(cmd)+'\n')

m=Level(SPECS[0],1)
thing=lambda kind:next((x,y) for x,y,_,t,_ in m.things if t==kind)
cmd=['wait 15','notarget','netevent vitals','netevent injure','wait 3','netevent vitals']
for kind in (2011,2018):
    x,y=thing(kind)
    cmd.extend([f'netevent position {x} {y} 0','wait 4','netevent vitals'])
left=(m.start[0]-m.rooms['start'][2])*UNIT
y=m.start[1]*UNIT+56
cmd.extend([f'netevent position {left+20} {y} 180','wait 4',f'netevent wall {left+4} {y}',
            'netevent blast','wait 55','netevent blastcheck','togglemap','wait 8',
            'screenshot qa/automap.png','wait 4','togglemap','save check.zds','wait 8',
            'load check.zds','wait 30','netevent vitals','wait 8','quit'])
(QA/'systems.cfg').write_text('; '.join(cmd)+'\n')

