"""CP152 T01–T12 artificial transport consistency, no analytic code."""
import unittest
from copy import deepcopy
import json
from output_contract import *

def av(v,reason="SUPPLIED"):return {"availability":"AVAILABLE","reason":reason,"value":v}
def na(reason="NOT_EVALUATED",availability="NOT_EVALUATED"):return {"availability":availability,"reason":reason,"value":None}
I=dict(canonical_market_id="FIXTURE-MARKET",venue="FIXTURE",market_type="SPOT",instrument="FAKEUSDT",base="FAKE",quote="USDT",
       price_unit="USDT/FAKE",volume_unit="FAKE",timeframe="4h",dataset="FIXTURE-DATA",data_version="V1",source="FIXTURE",source_regime="R1",island="ISLAND")

def ev(id="P",klass="Observed",origin="ARTIFICIAL_PRICE",parents=None):
    return dict(id=id,identity=deepcopy(I),horizon="CTF",observation_end=100,available_at=101,
                **{"class":klass},origin=origin,parents=parents or [])
def claim(id="D4-GEOM",subject="D4_PROXY",reading=None,klass="Proxy",evidence=None,**kw):
    return dict(claim_id=id,subject=subject,horizon="CTF",operation="STRUCTURE",as_of=100,
       reading=av("0") if reading is None else reading,unit="USDT/FAKE",evidence_ids=["P","X"] if evidence is None else evidence,
       evidence_class=klass,roles={},conflicts=[],confidence=na(),limitations=["ARTIFICIAL_REFERENCE"])|kw
def fixture():
    return {"schema":SCHEMA,"snapshot_id":"FIXTURE-1","synthetic":True,
      "O1":dict(analysis_id="A1",asset="FAKE",instrument="FAKEUSDT",horizon="CTF",operation="STRUCTURE",
         assessment_at=110,data_as_of=100,published_at=111,identity=deepcopy(I),method_validation=[
             dict(scope="D1-002",status="INCONCLUSIVE",evidence_ref="CP133",restriction="NO_LOCK"),
             dict(scope="D4 isolated",status="TECHNICAL_SYNTHETIC_PASS",evidence_ref="CP151",restriction="NO_REAL_USE")],
         profile="WORKING-FIXTURE",evidence=[ev(),ev("X","Derived","ARTIFICIAL_GEOMETRY",["P"])],
         canonical=dict(effective_from=0,effective_until=None,policy="CANDIDATE",validation_venues=["FIXTURE"],
            fallback="CANONICAL",fallback_reason="FIXTURE",source_boundary=None,gap_class="NONE",gap_flags=[],repair=None,anomaly_flags=[]),
         previous_snapshot_id=None,revision_reason=None),
      "O2":av([claim()]),"O3":na(),"O4":na(),"O5":na(),
      "O6":dict(global_sufficiency=na(),dimensions={k:na() for k in DIMS},necessary_conditions={k:None for k in CONDITIONS},
         d3_baseline_valid=None,d3_degraded_scoped=None,freshness=[],limitations=["SYNTHETIC_ONLY","NO_REAL_MARKET_CONCLUSION"])}
def setup_item(**kw):
    return dict(setup_id="SET1",family="F1",direction="UP",horizon="CTF",origin_scenario_id="SC1",premise="SYNTHETIC",
       method="WORKING",confirmation_spec="CONFIRM-FIXTURE",invalidation_spec="INVALIDATE-FIXTURE",validity_rule="VALID-FIXTURE",
       resolution_rule="RESOLVE-FIXTURE",current_assessment="ASSESSED",lifecycle="Confirmed",last_assessed_at=100,
       evidence_ids=["P"],timing=na(),room=na(),csm_ref=na(),confidence=na())|kw
def setups(items,active="ACTIVE",coverage="EVALUATED_SCOPE",events=None,reason="SUPPLIED"):
    return av(dict(coverage=coverage,active_assessment=active,items=items,transition_log=events or []),reason)
def next_(x):
    y=deepcopy(x);y["snapshot_id"]="FIXTURE-2";o=y["O1"];o["previous_snapshot_id"]=x["snapshot_id"];o["revision_reason"]="SUPPLIED_NEW_ASSESSMENT";o["assessment_at"]=120;o["published_at"]=121;return y
def sufficient(x):
    a=x["O6"];a["global_sufficiency"]=av("SUFFICIENT")
    a["necessary_conditions"]={k:True for k in CONDITIONS}
    for k in ("D1","D2","D3","D5"):a["dimensions"][k]=av("SUFFICIENT")
    a["d3_baseline_valid"]=True

class Cases(unittest.TestCase):
    def test_T01(self):
        x=fixture();x["O3"]=av([claim("CSM","CSM",av("Aligned"),"Derived")]);x["O4"]=av([claim("SC","SCENARIO",av("UP"),"Derived")]);x["O5"]=setups([setup_item()])
        s=build(x);m=representations(s)
        self.assertEqual(m["structured"],s.data());self.assertIn(s.digest,m["human"]);self.assertEqual(m["content_digest"],s.digest)
        for k,label in LABELS.items():self.assertIn(k+" — "+label,m["human"]);self.assertIn(json.dumps(s.data()[k],ensure_ascii=False,sort_keys=True,indent=2),m["human"])
        self.assertTrue(check_representations(s,m));self.assertEqual(x["O1"]["evidence"][0]["id"],"P")
    def test_T02(self):
        x=fixture();x["O2"]=na();s=build(x).data()
        self.assertEqual(s["O1"]["method_validation"][0]["status"],"INCONCLUSIVE")
        self.assertIsNone(s["O6"]["global_sufficiency"]["value"]);self.assertIsNone(s["O2"]["value"]);self.assertIsNone(s["O5"]["value"])
    def test_T03(self):
        x=fixture();x["O2"]=av([claim(),claim("MISSING",reading=na("NO_REFERENCE","UNAVAILABLE"),evidence=[])])
        x["O5"]=setups([],"NO_ACTIVE_SETUP",reason="NO_SETUP");s=build(x).data()
        self.assertEqual(s["O2"]["value"][0]["reading"]["value"],"0");self.assertIsNone(s["O2"]["value"][1]["reading"]["value"])
        self.assertEqual(s["O5"]["value"]["items"],[]);self.assertIsNone(s["O3"]["value"])
        x["O2"]["value"][0]["reading"]=av(None)
        with self.assertRaises(InputError):build(x)
    def test_T04(self):
        x=fixture();sufficient(x);x["O6"]["dimensions"]["D2"]=av("INSUFFICIENT")
        with self.assertRaises(InputError):build(x)
        x=fixture();sufficient(x);x["O6"]["necessary_conditions"]["freshness_acceptable"]=None
        with self.assertRaises(InputError):build(x)
        x=fixture();sufficient(x);x["O6"]["dimensions"]["D3"]=na()
        with self.assertRaises(InputError):build(x)
        x=fixture();sufficient(x);x["O1"]["canonical"].update(fallback="NON_EQUIVALENT_USABLE")
        with self.assertRaises(InputError):build(x)
        x=fixture();sufficient(x);x["O6"]["freshness"]=[dict(operation="STRUCTURE",horizon="CTF",observation_end=100,ingested_at=105,last_successful_update=106,status="STALE",policy="FIXTURE",reason="SUPPLIED")]
        with self.assertRaises(InputError):build(x)
        # Positive hypothetical fixture only, never emitted in actual production.
        x=fixture();sufficient(x);self.assertTrue(build(x).data()["synthetic"])
    def test_T05(self):
        x=fixture();d=x["O6"]["dimensions"];d["D3"]=av("DEGRADED");d["D4_PROXY"]=av("SUFFICIENT");d["D4_OBSERVED"]=av("INSUFFICIENT");d["D2_VOLUME_PROFILE"]=av("INSUFFICIENT")
        x["O6"]["d3_degraded_scoped"]=True;s=build(x).data()["O6"]
        self.assertEqual(s["dimensions"]["D4_PROXY"]["value"],"SUFFICIENT");self.assertEqual(s["dimensions"]["D4_OBSERVED"]["value"],"INSUFFICIENT");self.assertIsNone(s["global_sufficiency"]["value"])
    def test_T06(self):
        x=fixture();x["O6"]["freshness"]=[
        dict(operation="HISTORICAL",horizon="CTF",observation_end=100,ingested_at=105,last_successful_update=106,status="ACCEPTABLE",policy="FIXTURE",reason="SUPPLIED"),
        dict(operation="TACTICAL",horizon="TTF",observation_end=100,ingested_at=105,last_successful_update=106,status="STALE",policy="FIXTURE",reason="SUPPLIED")]
        s=build(x).data()["O6"]["freshness"];self.assertEqual([v["status"] for v in s],["ACCEPTABLE","STALE"]);self.assertEqual(s[0]["observation_end"],100);self.assertEqual(s[0]["ingested_at"],105)
    def test_T07(self):
        for fallback,st in [("NON_EQUIVALENT_USABLE","DEGRADED"),("INCOMPATIBLE","SUSPENDED")]:
            x=fixture();o=x["O1"]["canonical"];o.update(fallback=fallback,fallback_reason="FIXTURE_SOURCE_LOSS",source_boundary=90,gap_class="MATERIAL",gap_flags=["GAP"],anomaly_flags=["VENUE_ANOMALY"])
            x["O6"]["global_sufficiency"]=av(st);s=build(x).data()
            self.assertEqual(s["O1"]["canonical"],o);self.assertEqual(s["O6"]["global_sufficiency"]["value"],st);self.assertIsNone(s["O5"]["value"])
    def test_T08(self):
        x=fixture();x["O5"]=setups([setup_item()]);p=build(x)
        y=next_(x);y["O5"]=setups([setup_item(current_assessment="SUSPENDED")],"INDETERMINATE","KNOWN_PARTIAL");y["O6"]["global_sufficiency"]=av("SUSPENDED")
        s=build(y,p).data();a=s["O5"]["value"]["items"][0]
        self.assertEqual((a["lifecycle"],a["current_assessment"],a["last_assessed_at"]),("Confirmed","SUSPENDED",100))
        bad=deepcopy(y);bad["O5"]=na("SUSPENDED","UNAVAILABLE")
        with self.assertRaises(InputError):build(bad,p)
        y["O5"]["value"]["items"][0]["lifecycle"]="Invalidated"
        with self.assertRaises(InputError):build(y,p)
    def test_T09(self):
        x=fixture();x["O5"]=setups([],"NO_ACTIVE_SETUP",reason="NO_SETUP");self.assertEqual(build(x).data()["O5"]["value"]["items"],[])
        x["O5"]=na("INDETERMINATE","UNAVAILABLE");self.assertIsNone(build(x).data()["O5"]["value"])
        x["O5"]=setups([setup_item(lifecycle="Resolved")],"NO_ACTIVE_SETUP");self.assertEqual(build(x).data()["O5"]["value"]["items"][0]["lifecycle"],"Resolved")
        x["O5"]=na("NO_SETUP","UNAVAILABLE")
        with self.assertRaises(InputError):build(x)
        x["O5"]=setups([],"NO_ACTIVE_SETUP","KNOWN_PARTIAL")
        with self.assertRaises(InputError):build(x)
    def test_T10(self):
        x=fixture();x["O2"]["value"][0].update(roles={"P":"Opposing","X":"Contextual"},conflicts=["CFT-2"])
        a=build(x).data();self.assertIsNone(a["O3"]["value"])
        x["O3"]=av([claim("CSM","CSM_ALIGNMENT",av("Conflicting"),"Derived")]);b=build(x).data()
        self.assertEqual(a["O2"],b["O2"]);self.assertEqual(b["O2"]["value"][0]["roles"]["P"],"Opposing")
        x["O2"]["value"][0]["subject"]="D4_OBSERVED";x["O2"]["value"][0]["evidence_class"]="Observed"
        with self.assertRaises(InputError):build(x)
    def test_T11(self):
        for mutate in [lambda x:x["O1"]["evidence"][0].update(available_at=120),lambda x:x["O1"]["evidence"][0]["identity"].update(venue="OTHER"),
                       lambda x:x["O1"]["evidence"][0].update(horizon="TTF"),lambda x:x["O2"]["value"][0].update(as_of=99),lambda x:x.update(synthetic=False)]:
            x=fixture();mutate(x)
            with self.assertRaises(InputError):build(x)
        s=build(fixture());msg=representations(s);msg["human"]+="Buy"
        with self.assertRaises(InputError):check_representations(s,msg)
    def test_T12(self):
        x=fixture();events=[dict(event_id="E1",setup_id="SET1",**{"from":"Watch","to":"Developing"},at=90,evidence_ids=["P"]),dict(event_id="E2",setup_id="SET1",**{"from":"Developing","to":"Confirmed"},at=100,evidence_ids=["P"])]
        x["O5"]=setups([setup_item()],events=events);x["O2"]["value"][0]["confidence"]=av("C2")
        s=build(x);copy=deepcopy(x);copy["O1"]["evidence"].reverse();copy["O1"]["method_validation"].reverse();copy["O2"]["value"][0]["evidence_ids"].reverse();copy["O6"]["limitations"].reverse()
        self.assertEqual(s.digest,build(copy).digest);self.assertEqual(s.digest,build(json.loads(s.payload)).digest)
        y=next_(x);z=build(y,s);self.assertNotEqual(s.digest,z.digest);self.assertEqual(s.data()["O5"]["value"]["transition_log"],z.data()["O5"]["value"]["transition_log"])
        y["O5"]["value"]["transition_log"].reverse()
        with self.assertRaises(InputError):build(y,s)
        x["O2"]["value"][0]["confidence"]=av("C0")
        with self.assertRaises(InputError):build(x)
if __name__=="__main__":unittest.main(verbosity=2)
