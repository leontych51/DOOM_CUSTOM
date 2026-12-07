"""Run a bounded real-engine session and retain diagnostics independently of player saves."""
from pathlib import Path
import subprocess
import sys
import os

ROOT=Path(__file__).resolve().parents[1]
QA=ROOT/'qa'
QA.mkdir(exist_ok=True)
scenario=sys.argv[1] if len(sys.argv)>1 else 'smoke'
args=[str(ROOT/'BUILD/engine/gzdoom.exe'),'-iwad','BUILD/data/freedoom2.wad','-file','BUILD/data/REDLINE.pk3',
      '-config','qa/test.ini','-savedir','qa','-stdout','-noautoload','-nospriterename','-nojoy',
      '-width','960','-height','540','+vid_fullscreen','0','+vid_preferbackend','2','+vid_rendermode','0',
      '+vid_scalefactor','0.5','+vid_vsync','0',
      '+gl_texture_filter','0','+screenblocks','10','+screenshot_dir','qa','+language','enu',
      '+vid_activeinbackground','1','+i_pauseinbackground','0','+vid_lowerinbackground','0',
      '+logfile',f'qa/{scenario}.log']
if scenario=='smoke':
    cmd=['wait 55','god','screenshot qa/intake.png','save check.zds','wait 12','load check.zds','wait 35',
         'cmdlist *warp*','cmdlist *angle*','cmdlist *pos*','cmdlist *freeze*','cmdlist *demo*']
    for i in range(2,6):
        cmd.extend([f'map map{i:02}','wait 36','give all',f'slot {i+2}','wait 23','+attack','wait 12','-attack'])
    cmd.extend(['warp 2408 -616','wait 15','screenshot qa/lair.png','wait 5','quit'])
    (QA/'smoke.cfg').write_text('; '.join(cmd)+'\n')
    args+=['-warp','1','+exec','qa/smoke.cfg']
elif scenario=='title':
    (QA/'title.cfg').write_text('wait 40; screenshot qa/title.png; wait 4; menu_main; wait 15; screenshot qa/menu.png; wait 4; quit\n')
    args+=['+language','ru','+exec','qa/title.cfg']
else:
    args+=sys.argv[2:]
p=subprocess.Popen(args,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
try: output,_=p.communicate(timeout=105)
except subprocess.TimeoutExpired:
    p.kill()
    output,_=p.communicate()
    print('SESSION TIMEOUT')
(QA/(scenario+'.stdout')).write_bytes(output)
print(output.decode(errors='replace')[-11000:])
print('exit',p.returncode)
sys.exit(p.returncode)

