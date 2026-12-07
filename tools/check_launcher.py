"""Exercise the shipped Windows batch file on a fresh portable copy."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile
import json
from PIL import Image

root=Path(__file__).resolve().parents[1]
qa=root/'qa'
with tempfile.TemporaryDirectory(prefix='Redline portable test ') as folder:
    build=Path(folder)/'Game files'
    shutil.copytree(root/'BUILD',build,ignore=shutil.ignore_patterns('profile'))
    checks='wait 70; screenshot release-title.png; wait 4; menu_main; wait 24; screenshot release-menu.png; wait 4; '
    checks+='closemenu; map map01; wait 45; screenshot release-game.png; save release.zds; wait 8; load release.zds; wait 30; quit'
    (build/'check.cfg').write_text(checks)
    result=subprocess.run(['cmd','/d','/c','START_GAME.bat','-stdout','+vid_activeinbackground','1',
                           '+i_pauseinbackground','0','+logfile','launch.log','+exec','check.cfg'],
                          cwd=build,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
    log=(build/'launch.log').read_text(encoding='utf8',errors='replace')
    (qa/'launcher.log').write_text(log,encoding='utf8')
    for line in log.splitlines():
        if any(s in line.lower() for s in ('unknown command','error:', 'warning:', 'failed','captured','saved.','resolution:')):
            print(line)
    profile=(build/'profile/redline.ini').read_text(encoding='utf8',errors='replace')
    for entry in ['cl_run=true','language=ru','screenblocks=10','vid_rendermode=0','E=+use']:
        print('profile',entry,entry.lower() in profile.lower())
        assert entry.lower() in profile.lower()
    for name in ('release-title.png','release-menu.png','release-game.png'):
        shot=next(build.rglob(name))
        im=Image.open(shot)
        print(name,im.size,im.getextrema())
        assert im.convert('RGB').getextrema()[0][1]>160
        shutil.copyfile(shot,qa/name)
    with zipfile.ZipFile(next((build/'profile/saves').rglob('release.zds'))) as z:
        assert 'map01.map.json' in z.namelist()
    assert result.returncode==0
    print('Portable launch verified.')

