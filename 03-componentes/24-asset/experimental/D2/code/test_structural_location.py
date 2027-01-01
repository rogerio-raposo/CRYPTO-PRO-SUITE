"""Twenty CP148 synthetic functional cases. No real data or production calls."""
import unittest
from copy import deepcopy
from dataclasses import asdict,replace
from replay import CausalReplay, ReplayError, canonical_json_bytes, dataset_digest
from structural_location import *

D=DURATION["4h"]
I=Identity("FAKEUSDT","FIXTURE","SPOT","FAKE","USDT","USDT/FAKE","4h","ARTIFICIAL","S1","DATA","V1","ISLAND")
P=Profile("D2-CANDIDATE","CP148","C1","F1")

def z(id,l,u,a=None,**kw):
    return dict(zone_id=id,revision=1,identity=asdict(I),horizon="CTF",origin_tf="4h",
      origin_island=I.island,observed_end=0,detected_at=0,valid_from=0,valid_until=None,
      status="ACTIVE",family="R1",hierarchy="Secondary",protected_swing=False,
      subtype="synthetic",construction="EXOGENOUS",method_version="F1",width_provenance="FIXTURE",
      synthetic=True,evidence=["E-"+id],parent_ids=[],flags=[],lower=l,upper=u,anchor=l if a is None else a)|kw

def m(*zones,**kw):
    return dict(map_id="MAP",revision=1,identity=asdict(I),horizon="CTF",as_of=0,
      detected_at=0,status="ACTIVE",evidence=["MAP-E"],coverage_description="synthetic scope only",
      bindings=[],coverage={"UP":COMPLETE,"DOWN":COMPLETE},volume_profile="UNAVAILABLE",zones=list(zones),range=None)|kw

def s(mp,d="UP",roles=None,**kw):
    return dict(scenario_id="SC",direction=d,horizon="CTF",identity=mp["identity"],map_id=mp["map_id"],
      map_revision=mp["revision"],roles={x["zone_id"]:{"role":"CONTRARY","material":True} for x in mp["zones"]} if roles is None else roles)|kw

def r(p=100,n=0,i=I,**kw):
    return dict(open_time_us=n*D,interval_end_us=(n+1)*D,instrument=i.instrument,timeframe=i.timeframe,
       analysis_island_id=i.island,complete=True,p0_admissible=True,open=p,high=p,low=p,close=p,
       data_origin="ARTIFICIAL",evidence_ref="OBS-"+str(n),quality_flags=[])|kw

def run(mp=None,p=100,d="UP",n=0,st=None,sc="AUTO",i=I,**kw):
    if sc=="AUTO":sc=s(mp,d) if mp else None
    return consume(st or State(P),r(p,n,i,**kw),i,(n+1)*D,mp,sc)

def out(*args,**kw):return run(*args,**kw)[1]
def current(*args,**kw):return out(*args,**kw)["current"]
def role(a,b=True):return {"role":a,"material":b}
def conf():return {"time":D,"observation_id":"OBS-0","price":100}

class Cases(unittest.TestCase):
    def test_T01(self):
        q=out(m(z("A",103,110,105)))["positions"][0]
        self.assertEqual((q["position"],q["anchor_distance"],q["edge_distance"],q["width"]),("BELOW","-5","3","7"))
    def test_T02(self):
        for p,pos,contact,ed,ad in [(98,"INSIDE","AT_LOWER","0","-3"),(100,"INSIDE","INTERIOR","0","-1"),(104,"INSIDE","AT_UPPER","0","3"),(105,"ABOVE",None,"1","4")]:
            q=out(m(z("A",98,104,101)),p)["positions"][0]
            self.assertEqual((q["position"],q["contact"],q["edge_distance"],q["anchor_distance"]),(pos,contact,ed,ad))
    def test_T03(self):
        st=State(P)
        for zone in [z("A",110,110),z("A",110,100),z("A",100,110,99),z("A",-1,110),z("A","NaN",110),z("A",100,"Inf")]:
            with self.assertRaises(InputError):run(m(zone),st=st)
        for p in [0,-1,"NaN","Inf",1.1]:
            with self.assertRaises(InputError):run(m(),p,st=st)
        self.assertEqual(st,State(P))
    def test_T04(self):
        rg=dict(range_id="R",identity=asdict(I),horizon="CTF",observed_end=0,detected_at=0,lower=80,upper=120,evidence=["R-E"])
        for p,exp in [(100,"0.500000000000"),(80,"0.000000000000"),(120,"1.000000000000"),(70,"-0.250000000000"),(130,"1.250000000000")]:
            self.assertEqual(out(m(range=rg),p)["range_coordinate"],exp)
        q=out(m());self.assertIsNone(q["range_coordinate"]);self.assertEqual(q["range_reason"],"NO_RANGE_REFERENCE")
    def test_T05(self):
        q=current(m(z("A",110,114,112),z("B",120,125)))
        self.assertEqual((q["room"],q["room_fraction"],q["closest"][0]["zone_id"],q["closest"][0]["boundary"]),("10","0.100000000000","A","110"))
    def test_T06(self):
        q=current(m(z("A",86,90,88),z("B",75,80)),d="DOWN")
        self.assertEqual((q["room"],q["room_fraction"],q["closest"][0]["zone_id"],q["closest"][0]["boundary"]),("10","0.100000000000","A","90"))
    def test_T07(self):
        for d in ["UP","DOWN"]:
            for p in [98,100,104]:
                q=current(m(z("A",98,104)),p,d)
                self.assertEqual(q["room"],"0");self.assertTrue(q["closest"][0]["inside"])
    def test_T08(self):
        for mp,d in [(m(z("A",80,90)),"UP"),(m(z("A",110,120)),"DOWN"),(m(),"UP")]:
            q=current(mp,d=d);self.assertIsNone(q["room"]);self.assertEqual(q["reason"],"NO_REFERENCE_IN_SCOPE")
    def test_T09(self):
        mp=m(z("A",101,103),z("B",110,112),z("C",105,107))
        q=out(mp,sc=s(mp,roles={"A":role("SUPPORTIVE"),"B":role("CONTRARY"),"C":role("CONTRARY",False)}))
        self.assertEqual(q["current"]["room"],"10");self.assertEqual(len(q["positions"]),3)
    def test_T10(self):
        for cov in ["PARTIAL","UNKNOWN"]:
            for l,u,known in [(110,112,"10"),(98,104,"0")]:
                q=current(m(z("A",l,u),coverage={"UP":cov,"DOWN":COMPLETE}))
                self.assertEqual((q["room"],q["reason"],q["known_distance"]),(None,"INCOMPLETE_MAP",known))
        mp=m(z("A",110,112),z("B",103,104));q=current(mp,sc=s(mp,roles={"A":role("CONTRARY"),"B":role("UNRESOLVED",None)}))
        self.assertEqual((q["room"],q["reason"],q["known_distance"]),(None,"UNRESOLVED_REFERENCE","10"))
    def test_T11(self):
        self.assertEqual(current()["reason"],"NO_MAP")
        q=out(m(z("A",110,112)),sc=None);self.assertEqual(q["current"]["reason"],"NO_SCENARIO");self.assertEqual(len(q["positions"]),1)
        with self.assertRaises(InputError):run(m(identity=asdict(replace(I,venue="OTHER"))))
    def test_T12(self):
        mp=m(z("A",105,110),z("B",109,115,family="R2"),z("C",115,118,family="R3"),z("D",119,121))
        q=out(mp,sc=s(mp,roles={"A":role("CONTRARY"),"B":role("SUPPORTIVE"),"C":role("CONTEXT"),"D":role("CONTRARY")}))
        o=q["overlays"];self.assertEqual(len(o),1);self.assertEqual((o[0]["lower"],o[0]["upper"]),("105","118"))
        self.assertEqual([a["zone_id"] for a in o[0]["leaves"]],["A","B","C"]);self.assertEqual(o[0]["leaves"][1]["role"]["role"],"SUPPORTIVE")
        self.assertEqual(len(q["positions"]),4)
    def test_T13(self):
        mp=m(z("A",101,109),z("B",108,113))
        q=out(mp,sc=s(mp,roles={"A":role("SUPPORTIVE"),"B":role("CONTRARY")}))
        self.assertEqual(q["current"]["room"],"8");self.assertEqual(q["overlays"][0]["lower"],"101")
    def test_T14(self):
        q=out(m(z("Z1",110,112),z("Z2",110,115,hierarchy="Primary"),z("Z3",120,125,hierarchy="Primary",protected_swing=True)))
        self.assertEqual(q["current"]["room"],"10");self.assertEqual([x["zone_id"] for x in q["current"]["closest"]],["Z1","Z2"]);self.assertTrue(q["positions"][2]["protected_swing"])
    def test_T15(self):
        q=out(m(z("A",101,102,family="R4",subtype="FIBONACCI"),z("B",110,112,family="R2")),quality_flags=["VOLUME_ONLY"])
        self.assertEqual(q["current"]["room"],"10");self.assertEqual(q["volume_profile"],"UNAVAILABLE");self.assertEqual(q["quality_flags"],["VOLUME_ONLY"])
    def test_T16(self):
        mp=m(z("A",110,112));sc=s(mp,confirmation=conf())
        st,a=run(mp,sc=sc);st,b=run(mp,103,n=1,st=st,sc=sc)
        self.assertEqual((a["initial"]["room"],b["current"]["room"],b["delta"]),("10","7","-3"));self.assertEqual(a["initial"],b["initial"])
        mp2=m(z("A",115,117,revision=2),revision=2,detected_at=3*D,as_of=2*D)
        _,c=run(mp2,103,n=2,st=st,sc=s(mp2,confirmation=conf()))
        self.assertEqual((c["current"]["room"],c["delta"],c["compare_reason"]),("12",None,"NOT_COMPARABLE"));self.assertEqual(c["initial"],a["initial"])
    def test_T17(self):
        mp=m(z("A",110,112));st,a=run(mp);self.assertEqual(a["initial_reason"],"NO_CONFIRMATION")
        _,b=run(mp,103,n=1,st=st,sc=s(mp,confirmation=conf()));self.assertEqual(b["initial_reason"],"CONFIRMATION_NOT_OBSERVED");self.assertIsNone(b["initial"]["room"])
        mp=m(z("A",110,112),coverage={"UP":"PARTIAL","DOWN":COMPLETE});st,a=run(mp,sc=s(mp,confirmation=conf()))
        full=m(z("A",110,112),revision=2,detected_at=2*D);st,b=run(full,103,n=1,st=st,sc=s(full,confirmation=conf()))
        self.assertEqual(b["initial"],a["initial"]);self.assertIsNone(b["initial"]["room"]);self.assertEqual(b["current"]["room"],"7")
        st,_=run(full,103,n=2,st=st,sc=None);_,c=run(full,103,n=3,st=st,sc=s(full,confirmation=conf()));self.assertEqual(c["initial"],a["initial"])
    def test_T18(self):
        mp=m(z("A",110,112,valid_until=2*D));future=m(z("SECRET",103,105,detected_at=3*D),revision=2,detected_at=3*D,as_of=2*D)
        self.assertEqual(map_for([mp,future],D),mp)
        future_zone=m(z("A",110,112),z("SECRET",103,105,detected_at=3*D)); self.assertNotIn("SECRET",str(map_for([future_zone],D)))
        st,a=run(mp);self.assertNotIn("SECRET",str(a));st,b=run(mp,n=1,st=st);self.assertEqual(b["inactive"][0]["zone_id"],"A");self.assertIsNone(b["current"]["room"])
        for zone in [z("X",105,106,origin_tf="1d",origin_island="HT"),z("X",105,106,origin_tf="1d",origin_island="HT",observed_end=D,detected_at=D)]:
            with self.assertRaises(InputError):run(m(zone,bindings=[] if zone["observed_end"]==0 else [["1d","HT"]]))
        self.assertEqual(current(m(z("X",105,106,origin_tf="1d",origin_island="HT"),bindings=[["1d","HT"]]))["room"],"5")
        st0=State(P);self.assertEqual(consume(st0,r(complete=False),I,D,mp,s(mp)),(st0,None))
        with self.assertRaises(InputError):consume(st0,r(p0_admissible=False),I,D,mp,s(mp))
        mp=m(z("A",110,112));st,_=run(mp);st,b=run(mp,n=2,st=st);self.assertTrue(b["boundary"]);self.assertEqual(b["current"]["reason"],"NO_MAP")
        st,b=run(mp,n=3,st=st);self.assertEqual(b["current"]["reason"],"NO_MAP")
        mp2=m(z("A",110,112),revision=2,detected_at=4*D);st,b=run(mp2,n=4,st=st);self.assertEqual(b["current"]["room"],"10")
        with self.assertRaises(InputError):run(mp,n=5,st=st,i=replace(I,source_regime="S2"))
        with self.assertRaises(InputError):run(mp,n=5,st=st)
        with self.assertRaises(InputError):run(m(z("A",111,113),revision=2,detected_at=4*D),n=5,st=st)
    def test_T19(self):
        mp=m(z("B",112,115),z("A",110,112));mp_rev=m(*reversed(mp["zones"]))
        future=m(z("SECRET",105,108,detected_at=5*D),revision=2,detected_at=5*D)
        records=[r(100),r(103,1),r(104,2)]
        def step(rep,st,rev):
            b=rep.next_batch();a=map_for(rev,b.replay_timestamp_us)
            return consume(st,b.records[0],I,b.replay_timestamp_us,a,s(a,confirmation=conf()))
        rep=CausalReplay(records);st,a=step(rep,State(P),[mp])
        env=checkpoint(rep,st);env2=__import__("json").loads(canonical_json_bytes(env))
        def resume(rep2,profile=P,identity=I,sk=st.scenario_key,mk=st.map_key,offset=1,h=env["sha256"]):
            return restore(rep2,env2,profile,identity,sk,mk,offset,h)
        rep2=CausalReplay(records);st2=resume(rep2)
        self.assertEqual(st2,st)
        st,b=step(rep,st,[mp]);st2,b2=step(rep2,st2,[mp_rev,future]);self.assertEqual(canonical_json_bytes(b),canonical_json_bytes(b2));self.assertEqual(st.last_output_hash,st2.last_output_hash)
        st,c=step(rep,st,[mp]);st2,c2=step(rep2,st2,[mp_rev,future]);self.assertEqual(c,c2);self.assertEqual(c["initial"],a["initial"])
        self.assertEqual(out(mp,sc=s(mp,confirmation=conf())),out(mp_rev,sc=s(mp_rev,confirmation=conf())))
        # Expected identities must be independent of serialized payload.
        init=env["body"]["module_state"];sk=tuple(init["scenario_key"]);mk=tuple(init["map_key"])
        for kwargs in [dict(h="wrong"),dict(offset=2),dict(mk=("WRONG",1,"digest")),dict(sk=("WRONG",)),dict(profile=replace(P,code="C2")),dict(identity=replace(I,dataset="OTHER"))]:
            with self.assertRaises(InputError):resume(CausalReplay(records),**({"sk":sk,"mk":mk}|kwargs))
        with self.assertRaises(ReplayError):resume(CausalReplay(records+[r(107,3)]),sk=sk,mk=mk)
        with self.assertRaises(InputError):run(m(z("A",110,112),z("A",110,112)))
    def test_T20(self):
        def rg(l,u):return dict(range_id="R",identity=asdict(I),horizon="CTF",observed_end=0,detected_at=0,lower=l,upper=u,evidence=["R-E"])
        a=out(m(z("A",110,112),range=rg(80,120)));b=out(m(z("A",1100,1120),range=rg(800,1200)),1000)
        self.assertEqual((a["current"]["room"],b["current"]["room"]),("10","100"));self.assertEqual(a["current"]["room_fraction"],b["current"]["room_fraction"]);self.assertEqual(a["range_coordinate"],b["range_coordinate"])
        q=current(m(z("A","100.00000000000001",110)))
        self.assertEqual(q["room"],"0.00000000000001");self.assertEqual(q["room_fraction"],"0.000000000000")
        self.assertEqual(current(m(z("A","100.00000000000001",110)),"100.00000000000001")["room"],"0")
if __name__=="__main__":unittest.main(verbosity=2)
