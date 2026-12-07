"""Synthesize the sound library and score. MIDI times are in 96 PPQN."""
import math
from pathlib import Path
import struct
import wave
import numpy as np

OUT=Path(__file__).resolve().parents[1]/'src/content'
RATE=22050


def variable(n):
    v=[n&127]
    while n>127:
        n>>=7
        v.insert(0,(n&127)|128)
    return bytes(v)


def score(level):
    events=[]
    add=lambda tick,msg:events.append((tick,bytes(msg)))
    def note(track,tick,pitch,duration,velocity):
        add(tick,[0x90|track,pitch,velocity])
        add(tick+duration,[0x80|track,pitch,0])
    tempo=round(60000000/[132,143,128,154,138,156][level])
    add(0,[255,81,3,*tempo.to_bytes(3,'big')])
    for ch,program,volume,pan in [(0,30,87,37),(1,34,90,64),(2,29,69,92),(3,81,45,75),(9,0,85,64)]:
        add(0,[192|ch,program]); add(0,[176|ch,7,volume]); add(0,[176|ch,10,pan])
    progressions=[[0,0,3,-2,0,5,3,-2],[0,0,-2,1,0,3,5,-2],[0,3,0,-2,5,1,0,-2],
                  [0,1,0,5,3,1,-2,-2],[0,-2,0,1,5,3,1,-2],[0,1,6,3,0,-2,1,-2]]
    for bar in range(32):
        root=40+progressions[level][bar%8]-(level%3)
        base=bar*384
        for beat in range(8):
            t=base+beat*48
            note(9,t,46 if beat==7 and bar%2 else 42,15,62 if beat%2 else 91)
            if beat in (0,4,5) or beat==7 and bar%2: note(9,t,36,22,104)
            if beat in (2,6): note(9,t,38,22,106)
            if beat in ((0,1,3,4,6,7) if bar%4!=3 else (0,2,3,5,6)):
                duration=21 if beat%3 else 37
                pitch=root+(7 if beat==7 else 0)
                note(0,t,pitch,duration,106 if beat%2==0 else 89)
                note(0,t,pitch+7,duration,82)
                note(1,t,pitch-12,duration+5,95)
            if bar>=8 and beat in (0,3,6):
                pitch=root+12+[0,3,7,10,7,5,3,1][(bar+beat+level)%8]
                note(2,t,pitch,70,80)
            if 16<=bar<24 and beat==0:
                note(3,t,root+24,350,68)
        if bar%8==7:
            for j in range(4): note(9,base+288+24*j,47-j,18,80+j*5)
    events.sort(key=lambda e:e[0])
    prev=0
    data=bytearray()
    for tick,msg in events:
        data.extend(variable(tick-prev)+msg); prev=tick
    data.extend(variable(32*384-prev)+b'\xff\x2f\0')
    return b'MThd'+struct.pack('>IHHH',6,0,1,96)+b'MTrk'+struct.pack('>I',len(data))+data


def build():
    (OUT/'music').mkdir(parents=True,exist_ok=True)
    (OUT/'sounds').mkdir(exist_ok=True)
    for i in range(6): (OUT/'music'/f'HX{i:02}.mid').write_bytes(score(i))
    specs={
        'PIST':(.23,210,34,.74),'SHOT':(.62,147,32,.92),'CHAIN':(.15,193,40,.72),
        'ROCKET':(.7,175,41,.70),'PLASMA':(.25,800,100,.10),'ENERGY':(1.0,156,710,.18),
        'FIST':(.16,110,30,.31),'WAKE':(.85,87,52,.35),'HURT':(.29,112,68,.38),
        'DOWN':(1.2,101,21,.48),'CLAW':(.31,234,64,.55),'STEP':(.35,64,28,.58),
        'DOOR':(.75,95,60,.72),'CLOSE':(.66,70,107,.66),'ITEM':(.14,450,700,.03),
        'PAIN':(.26,95,54,.36),'HUM':(2.0,50,50,.08)}
    for seed,(name,(duration,f0,f1,noise)) in enumerate(specs.items()):
        t=np.arange(round(RATE*duration))/RATE
        freq=np.linspace(f0,f1,len(t))
        phase=2*math.pi*np.cumsum(freq)/RATE
        rng=np.random.default_rng(seed)
        hiss=np.convolve(rng.uniform(-1,1,len(t)),np.ones(4)/4,'same')
        tone=np.sin(phase)+.36*np.sin(phase*2)+.18*np.sin(phase*3)
        if name in ('WAKE','HURT','DOWN','PAIN'): tone*=.48+.52*np.sin(phase*.16)**2
        env=np.minimum(1,t/.008)*np.exp(-t/duration*3.4)*np.minimum(1,(duration-t)/.035)
        if name in ('DOOR','CLOSE','ENERGY'):
            env=np.minimum(1,t/.03)*np.minimum(1,(duration-t)/.09)
            tone*=.5+.5*np.sin(t*75)**2
        if name=='HUM':
            tone=np.sin(2*np.pi*t*50)+.3*np.sin(2*np.pi*t*97)+.12*np.sin(2*np.pi*t*150)
            env=np.minimum(1,t/.06)*np.minimum(1,(duration-t)/.06)*.35
        data=np.tanh(1.65*((1-noise)*tone+noise*2*hiss))*env
        with wave.open(str(OUT/'sounds'/('HX'+name+'.wav')),'wb') as f:
            f.setparams((1,2,RATE,0,'NONE','not compressed'))
            f.writeframes((data*26000).astype('<i2').tobytes())
    bindings={'weapons/pistol':'PIST','weapons/shotgf':'SHOT','weapons/chngun':'CHAIN',
              'weapons/rocklf':'ROCKET','weapons/plasmaf':'PLASMA','weapons/bfgf':'ENERGY',
              'doors/dr1_open':'DOOR','doors/dr1_clos':'CLOSE','doors/dr2_open':'DOOR','doors/dr2_clos':'CLOSE',
              'misc/i_pkup':'ITEM','misc/w_pkup':'ITEM','complex/hum':'HUM'}
    for n in ('wake','down','hurt','claw','step'): bindings['warden/'+n]=n.upper()
    cfg='\n'.join(f'{key} HX{value}' for key,value in bindings.items())
    cfg+='\n$ambient 1 complex/hum point 1.0 continuous 0.22\n'
    for gender in ('male','female','other'):
        cfg+=f'$playersound player {gender} *fist HXFIST\n'
        for pct in (25,50,75,100): cfg+=f'$playersound player {gender} *pain{pct} HXPAIN\n'
    (OUT/'sounds/PATVOICE.mp3').write_bytes((OUT.parents[1]/'monster2_sound.mp3').read_bytes())
    cfg+='\npatrol/voice PATVOICE\n$limit patrol/voice 1\n'
    (OUT/'SNDINFO').write_text(cfg,encoding='utf8')
if __name__=='__main__': build()

