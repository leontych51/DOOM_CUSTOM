"""Compile the authored room layouts to standard Doom-format PWADs."""
from collections import deque, namedtuple
from dataclasses import dataclass
from pathlib import Path
import json
import math
import random
import struct

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'src/content/maps'
UNIT=112
Sector=namedtuple('Sector','floor ceil flat top light special tag wall')
N8=lambda s:s.encode('ascii').ljust(8,b'\0')
KEY={'blue':(5,32,'HXBLUE'),'red':(13,33,'HXRED'),'yellow':(6,34,'HXGOLD')}
DIRECTIONS={'W':(-1,0),'E':(1,0),'N':(0,1),'S':(0,-1)}
NEIGH=list(DIRECTIONS.values())


def plus(a,b,n=1):
    return a[0]+b[0]*n,a[1]+b[1]*n


def wad(lumps):
    data=bytearray(b'PWAD'+bytes(8))
    directory=bytearray()
    for name,lump in lumps:
        directory.extend(struct.pack('<II8s',len(data),len(lump),N8(name)))
        data.extend(lump)
    struct.pack_into('<II',data,4,len(lumps),len(data))
    return data+directory


class Level:
    def __init__(self, spec, level):
        self.spec=spec
        self.level=level
        self.rng=random.Random(511+level)
        self.cells={}
        self.doors={}
        self.exit=None
        self.things=[]
        self.occupied=set()
        self.room_tiles={}
        self.rooms={r[0]:r[1:] for r in spec['rooms']}
        self.default=Sector(0,136,spec['floor'],'CEIL3_5',148,0,0,spec['wall'])
        self.build()

    def center(self,r):
        return tuple(self.rooms[r][:2]) if isinstance(r,str) else tuple(r)

    def stamp_path(self,a,b):
        x,y=a
        # A staircase raster of a diagonal route always has edge-connected cells.
        dx,dy=b[0]-x,b[1]-y
        n=max(abs(dx),abs(dy))
        for i in range(1,n+1):
            nx,ny=round(a[0]+dx*i/n),round(a[1]+dy*i/n)
            for p in [(x,y),(nx,y),(nx,ny)]:
                self.cells[p]=self.default._replace(wall='PIPEWAL1',ceil=104,light=148 if sum(p)%5 else 188)
            x,y=nx,ny

    def place(self,p,kind,flags=7):
        assert p in self.cells,(self.level,p,kind)
        self.occupied.add(p)
        self.things.append((p[0]*UNIT+UNIT//2,p[1]*UNIT+UNIT//2,self.rng.randrange(8)*45,kind,flags))

    def distribute(self,room,items):
        loc=list(self.room_tiles[room])
        self.rng.shuffle(loc)
        for obj in items:
            p=next((p for p in loc if p not in self.occupied and p not in self.doors and self.cells[p].floor<65),None)
            if p is None: raise ValueError(room)
            self.place(p,*(obj if isinstance(obj,tuple) else (obj,)))

    def build(self):
        spec=self.spec
        for route in [*spec['routes'],spec['gate']]:
            for a,b in zip(route,route[1:]):
                self.stamp_path(self.center(a),self.center(b))
        for idx,(name,x,y,rx,ry) in enumerate(spec['rooms']):
            tiles=[]
            for dx in range(-rx,rx+1):
                for dy in range(-ry,ry+1):
                    if abs(dx)+abs(dy)>rx+ry-2: continue
                    p=(x+dx,y+dy)
                    edge=min(rx-abs(dx),ry-abs(dy))
                    floor=[0,8,0,8,0,8][idx%6]
                    ceil=160+32*((idx+self.level)%3)
                    wall=spec['wall'] if idx%3!=1 else ['COMPTALL','METAL3','PANEL6','PIPE2','MARBLE2'][self.level-1]
                    light=162+((idx*9+self.level*3)%26)
                    flat=spec['floor']
                    if name=='vault':
                        floor=8+min(4,edge)*16
                        flat='FLAT5_4' if edge else flat
                    elif name=='end' and self.level==5:
                        floor=8*edge
                        ceil=256
                        flat='RROCK09' if edge>=2 else 'DEM1_5'
                    elif idx%3==1:
                        # Two rows of columns and an inset central aisle.
                        if abs(dx)==rx-2 and abs(dy)==ry-1:
                            self.cells.pop(p,None)
                            continue
                        if abs(dy)<2:
                            floor=-12
                            flat='FLAT5_5'
                    elif idx%3==2:
                        floor=8*min(edge,3)
                        if dy==0: flat='FLOOR4_1'
                    if name==spec['lift'] and dx==0 and dy in (1,2):
                        floor,flat=80,'FLAT5_4'
                    s=self.default._replace(floor=floor,ceil=ceil,wall=wall,flat=flat,light=light+6*min(edge,3))
                    if name=='hub' and self.level==4 and abs(dx)<=1 and abs(dy)<=1:
                        s=s._replace(floor=ceil-16,wall='HXCORE',light=220)
                    if name in ('bio','cool') and abs(dx)>=2 and abs(dy)==1:
                        s=s._replace(floor=-12,flat='NUKAGE1',special=5,light=197)
                    if name=='mill' and abs(dx)==3 and dy==0:
                        s=s._replace(floor=104,wall='METAL3',flat='CEIL4_2')
                    if name=='crypt' and abs(dx)==3 and abs(dy)==1:
                        s=s._replace(floor=80,wall='MARBFACE',flat='FLAT5_2')
                    if edge>=1 and (dx+2*dy)%5==0: s=s._replace(top='CEIL3_4',light=min(s.light+18,238))
                    if name==spec['lift'] and (dx,dy)==(0,1):
                        s=s._replace(tag=7,wall='PLAT1')
                    self.cells[p]=s
                    tiles.append(p)
            self.room_tiles[name]=tiles
        a,b=map(self.center,spec['gate'])
        self.key_gate=((a[0]+b[0])//2,(a[1]+b[1])//2)
        key,locked,texture=KEY[spec['key']]
        self.add_door(self.key_gate,locked,texture)
        name,side=spec['secret']
        x,y,rx,ry=self.rooms[name]
        vec=DIRECTIONS[side]
        door=plus((x,y),vec,(rx if vec[0] else ry)+1)
        self.add_door(door,1,self.cells[plus(door,vec,-1)].wall)
        pocket=plus(door,vec)
        self.cells[pocket]=self.default._replace(special=9,light=200,wall='COMPSTA1')
        bench=plus(pocket,vec)
        side=(-vec[1],vec[0])
        for spot in [bench,plus(bench,side),plus(bench,side,-1)]:
            assert spot not in self.cells
            self.cells[spot]=self.default._replace(floor=8,ceil=100,light=174,wall='COMPSTA2')
        self.place(plus(bench,side),2049)
        self.place(plus(bench,side,-1),2011)
        self.place(pocket,2013 if self.level>=3 else 2019)
        self.secret=pocket
        self.key=self.center('vault')
        self.place(self.key,key)
        self.start=self.center('start')
        self.place(self.start,1)
        next_room=self.center(spec['routes'][0][1])
        x,y=self.start
        self.things[-1]=(x*UNIT+56,y*UNIT+56,int(math.degrees(math.atan2(next_room[1]-y,next_room[0]-x)))%360,1,7)
        balcony=plus(self.center(spec['lift']),(0,1),2)
        self.place(balcony,2014 if self.level==1 else 17)
        weapon=spec['weapon']
        # Each chapter supports pistol starts. The major weapon is directly in the arrival room.
        self.distribute('start',[weapon,2001 if weapon!=2001 else 2007,2008,2049,2018,2011,2048])
        for idx,(name,*_) in enumerate(spec['rooms']):
            if name=='start': continue
            self.distribute(name,[2012,2049,2048,2035,2035])
            if self.level>=3: self.distribute(name,[2046,17])
            if self.level>=4: self.distribute(name,[17,2047])
            if name=='end' and self.level==5:
                self.place(self.center(name),31002)
                self.distribute(name,[2004,17,17,17,2006,2012,2012,2019,2035])
            else:
                foes=[31004,31003 if name not in ('vault','end') else 3001,(31005,7),(3001,4)]
                if self.level>1 or name in ('vault','end'): foes.append(31001)
                if self.level>=3: foes.extend([(31006,7),3001])
                self.distribute(name,foes)
            self.distribute(name,[14001])
        # Every exit sits inside a dead-end airlock. Its end wall is a use switch.
        vec=(int(math.copysign(1,b[0]-a[0])) if b[0]!=a[0] else 0,
             int(math.copysign(1,b[1]-a[1])) if b[1]!=a[1] else 0)
        ex,ey,rx,ry=self.rooms['end']
        reach=rx if vec[0] else ry
        airlock=plus(b,vec,reach+1)
        self.add_door(airlock,33 if self.level==5 else 1,'HXRED' if self.level==5 else 'HXEXIT')
        self.exit=plus(airlock,vec)
        self.cells[self.exit]=self.default._replace(ceil=96,light=215,wall='EXITSIGN')
        self.exit_vec=vec
        self.airlock=airlock
        self.validate()

    def add_door(self,p,special,texture):
        self.cells[p]=self.default._replace(floor=0,ceil=0,wall=texture,flat='FLAT20')
        self.doors[p]=(special,texture)

    def reachable(self,blocked):
        visited={self.start}
        q=deque(visited)
        while q:
            p=q.popleft()
            for v in NEIGH:
                n=plus(p,v)
                if n in visited or n not in self.cells or n in blocked: continue
                a,b=self.cells[p],self.cells[n]
                if b.floor-a.floor>24 and b.tag!=7: continue
                visited.add(n)
                q.append(n)
        return visited

    def validate(self):
        locked=self.reachable({self.key_gate})
        assert self.key in locked and self.exit not in locked,(self.level,'key sequence')
        all_tiles=self.reachable(set())
        assert {self.exit,self.secret,self.center('end')}<=all_tiles,(self.level,'exit or secret')
        if self.level==5: assert self.exit not in self.reachable({self.airlock})

    def compile(self):
        sectors=[]; sides=[]; lines=[]; vertices=[]; point_id={}; sector_id={}
        def vert(point):
            if point not in point_id:
                point_id[point]=len(vertices)
                vertices.append(struct.pack('<hh',*point))
            return point_id[point]
        def sector(p):
            s=self.cells[p]
            # Doors keep separate identities even with matching textures.
            key=(s,p if p in self.doors else None)
            if key not in sector_id:
                sector_id[key]=len(sectors)
                sectors.append(struct.pack('<hh8s8shhh',s.floor,s.ceil,N8(s.flat),N8(s.top),s.light,s.special,s.tag))
            return sector_id[key]
        def side(p,up='-',low='-',mid='-',offset=0):
            sides.append(struct.pack('<hh8s8s8sh',offset,0,N8(up),N8(low),N8(mid),sector(p)))
            return len(sides)-1
        edges={}
        for p,s in self.cells.items():
            x,y=p
            corners=[(x,y),(x,y+1),(x+1,y+1),(x+1,y)]
            poly=[]
            for i,(cx,cy) in enumerate(corners):
                only=sum((cx+a,cy+b) in self.cells for a,b in [(0,0),(-1,0),(0,-1),(-1,-1)])==1
                if only and p not in self.doors and p not in (self.exit,self.secret):
                    for adjacent in (corners[(i-1)%4],corners[(i+1)%4]):
                        poly.append((cx*UNIT+(adjacent[0]-cx)*32,cy*UNIT+(adjacent[1]-cy)*32))
                else: poly.append((cx*UNIT,cy*UNIT))
            for a,b in zip(poly,poly[1:]+poly[:1]):
                k=tuple(sorted((a,b)))
                edges.setdefault(k,[]).append((a,b,p))
        for pair in edges.values():
            a,b,p=pair[0]
            s=self.cells[p]
            tag=action=0
            if len(pair)==1:
                flags=1
                nx=(b[1]-a[1]); ny=-(b[0]-a[0])
                # clockwise face: its inward normal points into the room.
                is_exit=p==self.exit and nx*self.exit_vec[0]+ny*self.exit_vec[1]<0
                action=11 if is_exit else 0
                texture='SW1EXIT' if is_exit else s.wall
                if p not in self.doors and action==0 and p not in (self.exit,self.secret):
                    if p==plus(self.start,(0,1),self.rooms['start'][3]) and a[1]==b[1]: texture='SIG%02d'%self.level
                    elif (p[0]*3+p[1])%11==0: texture='HXVENT'
                    elif (p[0]+2*p[1])%7==0: texture='HXLAMP'
                front=side(p,mid=texture)
                back=65535
            else:
                _,_,q=pair[1]
                if p in self.doors or self.cells[p].tag==7:
                    a,b,p,q=b,a,q,p
                s,t=self.cells[p],self.cells[q]
                if sector(p)==sector(q): continue
                flags=4
                upper=t.wall
                if q in self.doors:
                    action,upper=self.doors[q]
                    if action==1 and upper!='HXEXIT': flags|=32
                if t.tag==7: action,tag=62,7
                front=side(p,up=upper,low=t.wall if t.floor-s.floor>24 else 'STEP4')
                back=side(q,up=s.wall,low=s.wall if s.floor-t.floor>24 else 'STEP4')
            lines.append(struct.pack('<7H',vert(a),vert(b),flags,action,tag,front,back))
        lumps=[('MAP%02d'%self.level,b''),
               ('THINGS',b''.join(struct.pack('<5h',*t) for t in self.things)),
               ('LINEDEFS',b''.join(lines)),('SIDEDEFS',b''.join(sides)),('VERTEXES',b''.join(vertices)),
               ('SEGS',b''),('SSECTORS',b''),('NODES',b''),('SECTORS',b''.join(sectors)),
               ('REJECT',b''),('BLOCKMAP',b'')]
        return wad(lumps)


def build():
    OUT.mkdir(exist_ok=True,parents=True)
    specs=json.loads((ROOT/'src/maps/campaign.json').read_text(encoding='utf8'))
    for i,spec in enumerate(specs,1):
        m=Level(spec,i)
        (OUT/f'MAP{i:02}.wad').write_bytes(m.compile())
        print(f'MAP{i:02}: {len(m.cells)} cells, {len(m.things)} things, verified lock sequence')

if __name__=='__main__': build()

