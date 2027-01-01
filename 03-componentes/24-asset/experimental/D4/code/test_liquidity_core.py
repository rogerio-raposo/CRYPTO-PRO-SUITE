"""CP150 T01–T20: artificial geometry only."""
import unittest
from copy import deepcopy
from dataclasses import asdict,replace
import json
from replay import CausalReplay,ReplayError,canonical_json_bytes
from liquidity_core import *

D=DURATION["4h"]
I=Identity("FAKEUSDT","FIXTURE","SPOT","FAKE","USDT","USDT/FAKE","4h","ARTIFICIAL","S1","DATA","V1","ISLAND")
P=Profile("D4-CANDIDATE","CP150","C1","F1")

def zone(id="U",side="UPPER",lower=100,upper=102,anchor=101,**kw):
    return dict(zone_id=id,revision=1,map_id="MAP",map_revision=1,identity=asdict(I),horizon="CTF",
                synthetic=True,**{"class":"Proxy"},derivation="EXOGENOUS",width_provenance="FIXTURE",
                subtype="PRIOR_HIGH" if side=="UPPER" else "PRIOR_LOW",side=side,lower=lower,upper=upper,anchor=anchor,
                observed_end=0,detected_at=0,valid_from=0,valid_until=None,status="ACTIVE",evidence=["E-"+id],parent_ids=[])|kw

def low(**kw):return zone("L","LOWER",98,100,99,**kw)
def mp(*zones,**kw):
    return dict(map_id="MAP",revision=1,identity=asdict(I),horizon="CTF",as_of=0,detected_at=0,status="ACTIVE",
                coverage=COMPLETE,coverage_description="fixture scope only",evidence=["MAP-E"],zones=list(zones))|kw

def rec(n=1,o=101,h=103,l=100,c=101,i=I,**kw):
    return dict(open_time_us=n*D,interval_end_us=(n+1)*D,instrument=i.instrument,timeframe=i.timeframe,
                 analysis_island_id=i.island,complete=True,p0_admissible=True,open=o,high=h,low=l,close=c,
                 data_origin="ARTIFICIAL",evidence_ref="OBS-"+str(n),quality_flags=[])|kw

def state(prev=101,n=0,i=I):
    return consume(State(P),rec(n,prev,prev,prev,prev,i),i,(n+1)*D)[0]

def run(m=None,st=None,n=1,o=101,h=103,l=100,c=101,i=I,w=(),late=(),**kw):
    return consume(st if st is not None else state(i=i),rec(n,o,h,l,c,i,**kw),i,(n+1)*D,m,w,late)

def out(*args,**kw):return run(*args,**kw)[1]
def leaf(*args,**kw):return out(*args,**kw)["leaves"][0]

class Cases(unittest.TestCase):
    def test_T01(self):
        q=leaf(mp(zone()))
        self.assertEqual((q["p"],q["x"],q["q"],q["sweep_candidate"],q["close_relation"]),("1","1","-1",True,"INSIDE_ZONE"))
        self.assertEqual((q["liquidity_class"],q["geometry_class"]),("Proxy","Derived"))
        a=out(mp(zone()));self.assertEqual(a["observed_liquidity"],"NOT_EVALUATED");self.assertEqual(a["price_evidence_class"],"Observed")
    def test_T02(self):
        q=leaf(mp(low()),st=state(99),o=99,h=100,l=97,c=99)
        self.assertEqual((q["p"],q["x"],q["q"],q["sweep_candidate"],q["close_relation"]),("1","1","-1",True,"INSIDE_ZONE"))
    def test_T03(self):
        for h,b in [("101.5","NO_BREACH"),(102,"TOUCH_OUTER")]:
            q=leaf(mp(zone()),h=h);self.assertEqual((q["p"],q["breach"],q["sweep_candidate"]),("0",b,False))
    def test_T04(self):
        for l,b in [(98,"TOUCH_OUTER"),("98.00000000000001","NO_BREACH")]:
            q=leaf(mp(low()),st=state(99),o=99,h=100,l=l,c=99);self.assertEqual((q["breach"],q["p"]),(b,"0"))
    def test_T05(self):
        q=leaf(mp(zone()),h=105,c=103);self.assertEqual((q["breach"],q["close_relation"],q["sweep_candidate"]),("BREACH_GEOMETRY","CLOSE_BEYOND",False))
    def test_T06(self):
        for c,label in [(102,"AT_OUTER"),(100,"AT_PROXIMAL"),(99,"PAST_PROXIMAL")]:
            q=leaf(mp(zone()),h=103,l=99,c=c);self.assertEqual(q["close_relation"],label);self.assertTrue(q["sweep_candidate"])
    def test_T07(self):
        for c,label,sweep in [(97,"CLOSE_BEYOND",False),(98,"AT_OUTER",True),(101,"PAST_PROXIMAL",True)]:
            q=leaf(mp(low()),st=state(99),o=99,h=101,l=95,c=c);self.assertEqual((q["close_relation"],q["sweep_candidate"]),(label,sweep))
    def test_T08(self):
        q=out(mp(zone()),o=103,h=104,c=101)
        self.assertEqual(q["leaves"][0]["reasons"],["START_BEYOND"]);self.assertFalse(q["leaves"][0]["sweep_candidate"]);self.assertEqual(q["displacement"]["open_jump"],"2")
    def test_T09(self):
        for o,reasons in [(101,["PRIOR_BEYOND"]),(103,["START_BEYOND","PRIOR_BEYOND"])]:
            q=leaf(mp(zone()),st=state(103),o=o,h=104,c=101)
            self.assertEqual(q["reasons"],reasons);self.assertFalse(q["sweep_candidate"])
    def test_T10(self):
        q=out(mp(zone()),st=State(P))
        self.assertIsNone(q["leaves"][0]["sweep_candidate"]);self.assertEqual(q["leaves"][0]["reasons"],["NO_CONTIGUOUS_PREDECESSOR"])
        self.assertEqual(q["displacement"]["body"],"0");self.assertIsNone(q["displacement"]["close_displacement"])
    def test_T11(self):
        q=out(mp(zone(),low()),st=state(100),o=100,h=104,l=96,c=100)
        self.assertTrue(q["two_sided_geometry"]);self.assertEqual(q["intrabar_order"],"UNKNOWN");self.assertTrue(all(z["sweep_candidate"] for z in q["leaves"]))
    def test_T12(self):
        a,b=zone("A"),zone("B",subtype="EQUAL_HIGHS")
        q=out(mp(a,b));self.assertEqual(q,out(mp(b,a)));self.assertEqual([x["zone_id"] for x in q["leaves"]],["A","B"])
        self.assertNotEqual(q["leaves"][0]["evidence"],q["leaves"][1]["evidence"])
    def test_T13(self):
        prior=mp(zone(detected_at=D,observed_end=D),detected_at=D,as_of=D)
        late=mp(zone("LATE",detected_at=D+1,map_revision=2),revision=2,detected_at=D+1,as_of=D)
        future=mp(zone("SECRET",detected_at=3*D,map_revision=3),revision=3,detected_at=3*D,as_of=2*D)
        a,w,late_meta=visible_map([prior],D,2*D);self.assertTrue(leaf(a,w=w)["sweep_candidate"])
        a,w,late_meta=visible_map([late],D,2*D);self.assertIsNone(a);self.assertEqual(out(a,w=w,late=late_meta)["map_reason"],"NO_MAP");self.assertEqual(out(a,w=w,late=late_meta)["late_references"][0]["zone_id"],"LATE")
        a,w,late_meta=visible_map([prior,future],D,2*D);self.assertEqual(out(a,w=w,late=late_meta),out(prior));self.assertNotIn("SECRET",str(out(a,w=w)))
        with self.assertRaises(InputError):run(late)
    def test_T14(self):
        q=out(mp(zone(valid_until=2*D)));self.assertEqual(q["inactive"][0]["reason"],"NOT_ACTIVE_THROUGH_CLOSE")
        prior=mp(zone()); changed=mp(zone(map_revision=2,revision=2,upper=105),revision=2,detected_at=D+1)
        a,w,late_meta=visible_map([prior,changed],D,2*D);q=out(a,w=w);self.assertEqual(q["inactive"][0]["reason"],"WITHDRAWN_WITHIN_CANDLE")
        same=mp(zone(map_revision=2),revision=2,detected_at=D+1)
        a,w,late_meta=visible_map([prior,same],D,2*D);self.assertEqual(w,());self.assertTrue(leaf(a,w=w)["sweep_candidate"])
        retired=mp(revision=2,detected_at=D+1,status="RETIRED")
        a,w,late_meta=visible_map([prior,retired],D,2*D);self.assertEqual(w,("U",))
    def test_T15(self):
        self.assertEqual(out()["map_reason"],"NO_MAP");self.assertEqual(out(mp())["map_reason"],"NO_SUPPLIED_REFERENCE")
        for cov in ["PARTIAL","UNKNOWN"]:
            q=out(mp(zone(),coverage=cov));self.assertEqual(q["coverage"],cov);self.assertTrue(q["leaves"][0]["sweep_candidate"])
            self.assertEqual(q["observed_liquidity"],"NOT_EVALUATED")
    def test_T16(self):
        st=state()
        for z in [zone(upper=100),zone(anchor=103),zone(lower="NaN"),zone(subtype="PRIOR_LOW"),zone(identity=asdict(replace(I,timeframe="1d"))),zone(identity=asdict(replace(I,island="OTHER")))]:
            with self.assertRaises(InputError):run(mp(z),st=st)
        with self.assertRaises(InputError):run(mp(zone(),zone()),st=st)
        with self.assertRaises(InputError):run(mp(identity=asdict(replace(I,venue="OTHER"))),st=st)
        st1,_=run(mp(zone()),st=st)
        with self.assertRaises(InputError):run(mp(zone(upper=105)),st=st1,n=2)
        self.assertEqual(st,state())
    def test_T17(self):
        m=mp(zone());st,_=run(m)
        st,q=run(m,st=st,n=3);self.assertTrue(q["boundary"]);self.assertEqual(q["map_reason"],"NO_MAP");self.assertIsNone(q["displacement"]["close_displacement"])
        new=mp(zone(map_revision=2),revision=2,detected_at=3*D);st,q=run(new,st=st,n=4);self.assertTrue(q["leaves"][0]["sweep_candidate"])
        with self.assertRaises(InputError):run(m,st=st,n=5)
        i2=replace(I,source_regime="S2",island="NEW")
        with self.assertRaises(InputError):run(new,st=st,n=5,i=i2)
        fresh=mp(zone(map_revision=3,identity=asdict(i2)),revision=3,identity=asdict(i2),detected_at=5*D)
        _,q=run(fresh,st=st,n=5,i=i2);self.assertTrue(q["boundary"]);self.assertIsNone(q["leaves"][0]["sweep_candidate"])
        with self.assertRaises(InputError):run(new,st=st,n=5,p0_admissible=False)
        self.assertEqual(run(new,st=st,n=5,complete=False),(st,None))
        q=out(mp(zone()),quality_flags=["VOLUME_ONLY"]);self.assertEqual(q["quality_flags"],["VOLUME_ONLY"])
        with self.assertRaises(InputError):run(mp(zone()),o=104,h=103)
    def test_T18(self):
        a=out(st=state(99),o=100,h=104,l=99,c=102)["displacement"]
        self.assertEqual((a["body"],a["body_fraction"],a["close_displacement"],a["open_jump"]),("2","0.400000000000","3","1"))
        for h,l,expected in [(102,100,"0.000000000000"),(101,101,None)]:
            q=out(o=101,h=h,l=l,c=101)["displacement"];self.assertEqual(q["body"],"0");self.assertEqual(q["body_fraction"],expected)
    def test_T19(self):
        records=[rec(0,101,101,101,101),rec(1),rec(2)]
        a=mp(zone("A"),zone("B"));b=mp(*reversed(a["zones"]))
        future=mp(zone("SECRET",map_revision=2,detected_at=4*D),revision=2,detected_at=4*D)
        def step(rep,st,ms):
            batch=rep.next_batch();rr=batch.records[0];m,w,late=visible_map(ms,rr["open_time_us"],rr["interval_end_us"])
            return consume(st,rr,I,batch.replay_timestamp_us,m,w,late)
        rep=CausalReplay(records);st,q=step(rep,State(P),[a]);st,q=step(rep,st,[a])
        env=checkpoint(rep,st);env=json.loads(canonical_json_bytes(env));rep2=CausalReplay(records)
        st2=restore(rep2,env,P,I,st.map_key,2,env["sha256"]);self.assertEqual(st2,st)
        st3,x=step(rep,st,[a]);st4,y=step(rep2,st2,[b,future]);self.assertEqual(canonical_json_bytes(x),canonical_json_bytes(y));self.assertEqual(st3,st4)
        for p,i,m,k,h in [(P,I,st.map_key,1,env["sha256"]),(P,I,st.map_key,2,"wrong"),(replace(P,code="C2"),I,st.map_key,2,env["sha256"]),(P,replace(I,island="OTHER"),st.map_key,2,env["sha256"]),(P,I,("wrong",1,"hash"),2,env["sha256"])]:
            with self.assertRaises(InputError):restore(CausalReplay(records),env,p,i,m,k,h)
        with self.assertRaises(ReplayError):restore(CausalReplay(records+[rec(3)]),env,P,I,st.map_key,2,env["sha256"])
    def test_T20(self):
        a=leaf(mp(zone()));b=leaf(mp(zone(lower=1000,upper=1020,anchor=1010)),st=state(1010),o=1010,h=1030,l=1000,c=1010)
        self.assertEqual((a["p"],b["p"]),("1","10"));self.assertEqual(a["penetration_fraction"],b["penetration_fraction"])
        q=leaf(mp(zone()),h="102.00000000000001",c=102);self.assertEqual(q["p"],"0.00000000000001");self.assertEqual(q["penetration_fraction"],"0.000000000000");self.assertTrue(q["sweep_candidate"])
        self.assertFalse(leaf(mp(zone()),h=102,c=102)["sweep_candidate"])

if __name__=="__main__":unittest.main(verbosity=2)
