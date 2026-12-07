"""Verify the shipped patrol placement, sprite coverage and real-engine behavior."""
import struct
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
QA=ROOT/'qa'
with ZipFile(ROOT/'BUILD/data/REDLINE.pk3') as z:
    for frame in 'ABCDEFGHIJKLMNOPQR':
        for angle in range(1,9):
            assert f'sprites/patrol/PTRL{frame}{angle}.png' in z.namelist()
    for i,expected in enumerate([3,3,3,4,3],1):
        data=z.read(f'maps/MAP{i:02}.wad')
        _,n,start=struct.unpack_from('<4sII',data)
        lumps={name.rstrip(b'\0'):data[a:a+b] for a,b,name in struct.iter_unpack('<II8s',data[start:start+n*16])}
        things=list(struct.iter_unpack('<5h',lumps[b'THINGS']))
        assert sum(t[3]==1 for t in things)==1
        assert sum(t[3]==31003 and t[4]==7 for t in things)==expected
        print(f'MAP{i:02} verified {expected} patrol hunters and one player start')

probe="""version "4.10"
class PatrolCheck : EventHandler
{
    Actor mob;
    vector3 origin;
    bool fired;
    override void WorldThingSpawned(WorldEvent e)
    {
        if(e.Thing.GetClassName()=='DoomImpBall' && e.Thing.target==mob) fired=true;
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let p=players[e.Player].mo;
        if(e.Name=="inspect")
        {
            let it=ThinkerIterator.Create("PatrolHunter");
            mob=Actor(it.Next());
            if(!mob) { console.printf("QA FAIL missing patrol"); return; }
            p.SetOrigin(mob.pos+(-160,0,0),false);
            p.angle=0;
            mob.angle=180;
            mob.target=p;
            mob.SetStateLabel("Spawn");
            console.printf("QA PASS patrol loaded health %d",mob.health);
        }
        if(e.Name=="chase" && mob)
        {
            origin=mob.pos;
            mob.SetStateLabel("See");
        }
        if(e.Name=="moved" && mob)
            console.printf("QA %s patrol movement",mob.pos!=origin ? "PASS" : "FAIL");
        if(e.Name=="fire" && mob) mob.SetStateLabel("Missile");
        if(e.Name=="fired")
            console.printf("QA %s patrol projectile",fired ? "PASS" : "FAIL");
        if(e.Name=="hurt" && mob)
        {
            mob.DamageMobj(p,p,10,'Normal');
            console.printf("QA %s patrol damage",mob.health==100 ? "PASS" : "FAIL");
        }
        if(e.Name=="killpatrol" && mob) mob.DamageMobj(p,p,10000,'Normal');
        if(e.Name=="corpse" && mob)
            console.printf("QA %s patrol death",mob.health<=0 && !mob.bSolid ? "PASS" : "FAIL");
    }
}
"""
with ZipFile(QA/'patrol-check.pk3','w') as z:
    z.writestr('ZSCRIPT',probe)
    z.writestr('MAPINFO','gameinfo { AddEventHandlers = "PatrolCheck" }')
cmd=['wait 15','god','notarget','netevent inspect','wait 3','freeze','con_notifytime 0',
     'wait 35','screenshot qa/patrol-game.png','wait 3','freeze','netevent chase',
     'wait 50','netevent moved','netevent fire','wait 22','netevent fired',
     'netevent hurt','wait 14','netevent killpatrol','wait 35','netevent corpse']
for i in range(2,6):
    cmd.extend([f'map map{i:02}','wait 20','netevent inspect','wait 5'])
cmd.extend(['quit'])
(QA/'patrol-check.cfg').write_text('; '.join(cmd)+'\n')
subprocess.run([sys.executable,str(ROOT/'tools/engine_check.py'),'patrol','-file','qa/patrol-check.pk3',
                '-warp','1','+exec','qa/patrol-check.cfg'],cwd=ROOT,check=True)
log=(QA/'patrol.log').read_text(encoding='utf8',errors='replace')
assert 'QA FAIL' not in log
assert log.count('QA PASS patrol loaded')==5
assert 'QA PASS patrol death' in log
print('Patrol engine checks passed.')
