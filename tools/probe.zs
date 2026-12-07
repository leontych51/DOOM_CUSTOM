version "4.10"
class RedlineTestStats : DoomStatusScreen
{
    override void OnTick()
    {
        if(ticks%12==0) nextStage();
        Super.OnTick();
    }
}
class RedlineProbe : EventHandler
{
    ui int frames;
    ui double epoch;
    Actor blastTarget;
    override void WorldLoaded(WorldEvent e)
    {
        console.printf("QA ENTER %s",level.MapName);
    }
    override void RenderOverlay(RenderEvent e)
    {
        double now=MSTimeF();
        if(epoch==0) epoch=now;
        frames++;
        if(now-epoch>=2000)
        {
            console.printf("QA FPS %.1f",1000.0*frames/(now-epoch));
            epoch=now;
            frames=0;
        }
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let p=players[e.Player].mo;
        if (!p) return;
        if(e.Name=="position")
        {
            vector2 xy=(e.Args[0], e.Args[1]);
            double z=level.PointInSector(xy).floorplane.ZatPoint(xy);
            p.SetOrigin((xy.x-1,xy.y,z),false);
            p.TryMove(xy,1);
            p.angle=e.Args[2];
        }
        if(e.Name=="activate")
        {
            let ln=level.lines[e.Args[0]];
            bool ok=ln.Activate(p,0,SPAC_Use);
            console.printf("QA line %d activation %d",e.Args[0],int(ok));
        }
        if(e.Name=="ceiling" || e.Name=="lift")
        {
            let s=level.lines[e.Args[0]].backsector;
            double height=(e.Name=="lift") ? s.floorplane.ZatPoint((0,0)) : s.ceilingplane.ZatPoint((0,0));
            bool ok=height>=e.Args[1] && height<=e.Args[2];
            console.printf("QA %s %s height %.2f",ok ? "PASS" : "FAIL",e.Name,height);
        }
        if(e.Name=="key")
        {
            class<Inventory> key='BlueCard';
            if(e.Args[0]==6) key='YellowCard';
            if(e.Args[0]==13) key='RedCard';
            if(e.Args[0]==38) key='RedSkull';
            console.printf("QA %s pickup %s",p.FindInventory(key) ? "PASS" : "FAIL",key.GetClassName());
        }
        if(e.Name=="secret")
            console.printf("QA %s secret",level.found_secrets>0 ? "PASS" : "FAIL");
        if(e.Name=="boss")
        {
            let it=ThinkerIterator.Create("CoreCustodian");
            let b=Actor(it.Next());
            if(b) b.DamageMobj(p,p,100000,'Normal',DMG_FORCED);
        }
        if(e.Name=="collectskull")
        {
            let it=ThinkerIterator.Create("RedSkull");
            let item=Actor(it.Next());
            if(item) { p.SetOrigin(item.pos,false); p.TryMove(item.pos.xy,1); }
        }
        if(e.Name=="status")
            console.printf("QA chapter %d kills %d secrets %d weapon %s",level.levelnum,level.killed_monsters,
                           level.found_secrets,p.player.ReadyWeapon ? p.player.ReadyWeapon.GetClassName() : 'None');
        if(e.Name=="ammo" && p.player.ReadyWeapon)
        {
            let gun=p.player.ReadyWeapon;
            console.printf("QA LOAD %s %d",gun.GetClassName(),gun.Ammo1 ? gun.Ammo1.Amount : -1);
        }
        if(e.Name=="contact")
        {
            let it=ThinkerIterator.Create("CoreCustodian");
            let boss=Actor(it.Next());
            console.printf("QA %s boss pursuit",boss && boss.target==p ? "PASS" : "FAIL");
        }
        if(e.Name=="injure") p.DamageMobj(null,null,35,'Normal');
        if(e.Name=="vitals")
        {
            let armor=p.FindInventory('BasicArmor');
            console.printf("QA VITALS health %d armor %d",p.health,armor ? armor.Amount : 0);
        }
        if(e.Name=="blast")
        {
            let it=ThinkerIterator.Create("ExplosiveBarrel");
            let barrel=Actor(it.Next());
            if(barrel)
            {
                blastTarget=Actor.Spawn("DoomImp",barrel.pos+(34,0,0));
                barrel.DamageMobj(p,p,200,'Normal');
            }
        }
        if(e.Name=="blastcheck")
            console.printf("QA %s barrel splash",blastTarget && blastTarget.health<60 ? "PASS" : "FAIL");
        if(e.Name=="wall")
        {
            vector2 xy=(e.Args[0],e.Args[1]);
            bool moved=p.TryMove(xy,0);
            console.printf("QA %s solid wall",moved ? "FAIL" : "PASS");
        }
    }
}
