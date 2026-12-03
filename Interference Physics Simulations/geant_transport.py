"""Geant4 FTFP_BERT transport. Run serially in its own process."""
import json
import os
from pathlib import Path
import sys

import numpy as np
from field import fill
from transport import ROOT, scene


def geometry(config):
    solids, dies = scene(config)
    pitch = config.get('transport_pitch_mm', 2.)
    edges = []
    for axis in range(3):
        bounds = [(s.lo[axis], s.hi[axis]) for s in solids+dies]
        low, high = np.min(bounds), np.max(bounds)
        critical = [v for s in solids+dies if s.channel is not None or s.material=='FR4' or
                    (axis == 2 and s.material in ('glass','HDPE','PP','FR4'))
                    for v in (s.lo[axis],s.hi[axis])]
        edges.append(np.unique(np.round([*np.arange(low,high,pitch),high,*critical],6)))
    axes = [(a[:-1]+a[1:])/2 for a in edges]
    names = list(dict.fromkeys(s.material for s in solids))
    names += ['die'+str(i) for i in range(8)]
    labels = np.zeros(tuple(map(len,axes)),dtype=np.uint8)
    for s in solids+dies:
        name = s.material if s.channel is None else 'die'+str(s.channel)
        fill(s,axes,labels,names.index(name)+1,False)
    # Merge x runs into rectangles along y, then boxes along z.
    levels = {}
    for k in range(len(axes[2])):
        slab = {}
        for j in range(len(axes[1])):
            row = labels[:,j,k]
            cuts = np.r_[0,np.flatnonzero(np.diff(row))+1,len(row)]
            for i,h in zip(cuts[:-1],cuts[1:]):
                if row[i]:
                    spans = slab.setdefault((int(row[i]),i,h),[])
                    if spans and spans[-1][1] == j: spans[-1][1]=j+1
                    else: spans.append([j,j+1])
        for key,spans in slab.items():
            for j,l in spans:
                depths=levels.setdefault((*key,j,l),[])
                if depths and depths[-1][1] == k: depths[-1][1]=k+1
                else: depths.append([k,k+1])
    for (value,i,h,j,l),depths in levels.items():
        for k,m in depths:
            yield names[value-1], np.array([edges[0][i],edges[1][j],edges[2][k]]), np.array([edges[0][h],edges[1][l],edges[2][m]])


def main(config, result):
    base = ROOT/'.tools/physics'
    os.environ['GEANT4_DATA_DIR']=str(base/'data')
    sys.path.insert(0,str(base/'geant4'))
    import geant4_pybind as g
    c=json.loads(Path(config).read_text())
    rng=np.random.default_rng(np.random.SeedSequence(c['seed']).spawn(2)[0])
    g.G4Random.setTheSeed(int(rng.integers(1,2147483647)))
    shell=110+c['surrounding_al_g_cm2']*10/2.70
    center=np.array([63.,0.,17.])
    n=int(rng.poisson(c['intensity_per_cm2_sr_s']*4*np.pi**2*(shell/10)**2*c['seconds']))
    times=np.sort(rng.uniform(0,c['seconds'],n))
    deposits={}
    records={}
    incident=[]
    secondary={}
    materials={'polymer':'V6 PETG proxy','HDPE':'G4_POLYETHYLENE',
               'PP':'G4_POLYPROPYLENE','steel':'G4_STAINLESS-STEEL','ceramic':'G4_ALUMINUM_OXIDE',
               'Cu':'G4_Cu','solder':'G4_Sn','FR4':'V6 FR4','glass':'G4_Pyrex_Glass','Al':'G4_Al'}
    boxes=list(geometry(c))
    _,dies=scene(c)
    for die in dies:
        volume=sum(np.prod(hi-lo) for name,lo,hi in boxes if name=='die'+str(die.channel))
        if not np.isclose(volume,np.prod(die.hi-die.lo),rtol=1e-4):
            raise ValueError(f'Lost active volume on channel {die.channel}')
    class Detector(g.G4VUserDetectorConstruction):
        def Construct(self):
            nist=g.G4NistManager.Instance()
            fr4=g.G4Material('V6 FR4',1.85*g.g/g.cm3,2)
            fr4.AddMaterial(nist.FindOrBuildMaterial('G4_SILICON_DIOXIDE'),.60)
            fr4.AddMaterial(nist.FindOrBuildMaterial('G4_POLYSTYRENE'),.40)
            pet=nist.BuildMaterialWithNewDensity('V6 PETG proxy','G4_MYLAR',1.27*g.g/g.cm3)
            custom={'V6 FR4':fr4,'V6 PETG proxy':pet}
            v=g.G4ThreeVector
            def logical(solid,mat,name):
                material=custom.get(mat) or nist.FindOrBuildMaterial(mat)
                if material is None: raise ValueError(mat)
                return g.G4LogicalVolume(solid,material,name)
            def place(logical,name,loc,mother,idx):
                return g.G4PVPlacement(None,v(*loc),logical,name,mother,False,idx)
            world=logical(g.G4Box('space',400,400,400),'G4_AIR','world')
            pv=place(world,'world',[0,0,0],None,0)
            if shell>110:
                shield=logical(g.G4Sphere('shield',110,shell,0,2*np.pi,0,np.pi),'G4_Al','shield')
                place(shield,'shield',center,world,0)
            for idx,(name,lo,hi) in enumerate(boxes):
                if max(np.linalg.norm(np.maximum(abs(lo-center),abs(hi-center))),0)>=110:
                    raise ValueError('Material outside shielding volume')
                mat='G4_Si' if name.startswith('die') else materials[name]
                lv=logical(g.G4Box(name,*((hi-lo)/2)),mat,name)
                place(lv,name,(hi+lo)/2,world,idx)
            return pv
    class Generator(g.G4VUserPrimaryGeneratorAction):
        def __init__(self):
            super().__init__()
            self.gun=g.G4ParticleGun(1)
        def GeneratePrimaries(self,event):
            i=event.GetEventID()
            d=rng.normal(size=3); d/=np.linalg.norm(d)
            u=np.cross(d,[0,0,1]); u/=np.linalg.norm(u)
            angle=rng.uniform(0,2*np.pi)
            origin=center-(shell+1)*d+shell*np.sqrt(rng.random())*(np.cos(angle)*u+np.sin(angle)*np.cross(d,u))
            name,z,a,_=c['species'][rng.choice(len(c['species']),p=[row[3] for row in c['species']])]
            lo,hi=c['energy_MeV_per_nucleon']; ex=1-c['spectral_index']
            e=(lo**ex+rng.random()*(hi**ex-lo**ex))**(1/ex)
            particle=(g.G4ParticleTable.GetParticleTable().FindParticle('proton') if (z,a)==(1,1)
                      else g.G4IonTable.GetIonTable().GetIon(z,a,0.))
            self.gun.SetParticleDefinition(particle)
            self.gun.SetParticleEnergy(e*a)
            self.gun.SetParticlePosition(g.G4ThreeVector(*origin))
            self.gun.SetParticleMomentumDirection(g.G4ThreeVector(*d))
            self.gun.GeneratePrimaryVertex(event)
            records[i]=(name,e)
            incident.append([i,times[i],name,e,*d,*origin])
    class Score(g.G4UserSteppingAction):
        def UserSteppingAction(self,step):
            name=step.GetPreStepPoint().GetTouchable().GetVolume().GetName()
            if not name.startswith('die'): return
            edep=step.GetTotalEnergyDeposit()-step.GetNonIonizingEnergyDeposit()
            if edep<=0: return
            i=manager.GetCurrentEvent().GetEventID()
            row=deposits.setdefault((i,int(name[3:])),[0.,0.])
            if step.GetTrack().GetParentID()!=0:
                secondary[i,int(name[3:])]=secondary.get((i,int(name[3:])),0.)+edep
            row[0]+=step.GetStepLength()
            row[1]+=edep
    manager=g.G4RunManagerFactory.CreateRunManager(g.G4RunManagerType.Serial)
    manager.SetUserInitialization(Detector())
    physics=g.FTFP_BERT()
    physics.SetDefaultCutValue(.01)
    manager.SetUserInitialization(physics)
    manager.SetUserAction(Generator())
    manager.SetUserAction(Score())
    manager.Initialize()
    if n: manager.BeamOn(n)
    truth=[]
    for (i,ch),(length,energy) in sorted(deposits.items()):
        name,e=records[i]
        truth.append([i,times[i],name,e,ch,length,energy,energy*1e6/3.6*1.602176634e-4*c['collection_fraction'][ch%2]])
    if len(records)!=n: raise RuntimeError('Geant4 run ended early')
    Path(result).write_text(json.dumps(dict(primaries=n,truth=truth,material_boxes=len(boxes),version=g.G4Version,incident=incident,secondary=[[i,ch,e] for (i,ch),e in sorted(secondary.items())])))
    # The macOS wheel double deletes the physics list at interpreter shutdown.
    # This worker owns no persistent resources once the checked result is closed.
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)

if __name__=='__main__': main(*sys.argv[1:])
