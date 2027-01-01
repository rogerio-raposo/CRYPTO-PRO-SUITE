"""CP154 T01–T16 wholly synthetic, no market analysis."""
import unittest
from copy import deepcopy
from synthesis_contract import *

I=dict(asset="FAKE",instrument="FAKEUSDT",venue="FIXTURE",market="SPOT",price_unit="USDT/FAKE",volume_unit="FAKE",
       timeframe="4h",horizon="CTF",source="FIXTURE",source_regime="R1",dataset="ARTIFICIAL",data_version="V1",island="I",operation="STRUCTURE")
def e(id="E1",dim="D1",**kw):
    return dict(evidence_id=id,revision=1,identity=deepcopy(I),synthetic=True,dimension=dim,**{"class":"Derived"},
       meaning="FIXTURE_ASSERTION",source_ref="FIXTURE-"+id,provenance="ARTIFICIAL",method="CANDIDATE",observation_end=90,detected_at=91,
       complete=True,admissible=True,verified=True,availability="AVAILABLE",sufficiency="SUFFICIENT",valid_from=0,valid_until=None,parents=[])|kw
def bind(id,role,target=None):return dict(evidence_id=id,role=role,target=target)
def pred(id="P",state="SATISFIED",eids=None,**kw):
    return dict(predicate_id=id,state=state,verified=True,independent_negative=False,as_of=100,valid_from=0,valid_until=None,evidence_ids=["E1"] if eids is None else eids)|kw
def gate(name,id="E1",state="SATISFIED",**kw):
    return dict(gate_id=name,gate_type="State",state=state,verified=True,independent_negative=False,as_of=100,valid_from=0,valid_until=None,evidence_ids=[id],required_predicates=["P"])|kw
def claim(id="C",value="High",kind="COHERENCE",p=None,g=None,ev=None,**kw):
    return dict(claim_id=id,kind=kind,value=value,confidence=None,dependencies=dict(predicates=["P"] if p is None else p,gates=g or [],evidence=ev or []))|kw
def conflict(id="K",kind="CFT-1",targets=None,eids=None,dec=False,**kw):
    return dict(conflict_id=id,type=kind,targets=["C"] if targets is None else targets,evidence_ids=["E1","E2"] if eids is None else eids,
                decisive=dec,disposition="UNRESOLVED",reason="ARTIFICIAL",detected_at=95,resolution_evidence=[])|kw
def sc(id="A",**kw):
    return dict(scenario_id=id,kind="SCENARIO",identity=deepcopy(I),direction="UP",family=None,competitors=[],claim_refs=[],required_predicates=["P"],
       predicates=[pred()],gates=[],claims=[claim()],bindings=[bind("E1","Premise-Defining","P"),bind("E2","Opposing","C")],conflicts=[])|kw
def snap(*scenarios,ev=None,**kw):
    return dict(schema=SCHEMA,snapshot_id="FIXTURE-1",synthetic=True,profile="CP154",identity=deepcopy(I),as_of=100,assessment_at=110,
        evidence=[e(),e("E2","D5")] if ev is None else ev,scenario_availability="AVAILABLE",scenarios=list(scenarios))|kw
def check(s):return evaluate(s)[0]
def one(s):return check(s)["scenarios"][0]
def c0(s):return one(s)["claim_checks"][0]
def family(f,**kw):
    g=[gate(n,"E3" if (f,n) in D3_GATES else "E1") for n in GATES[f]]
    b=[bind("E1","Premise-Defining","P"),bind("E2","Supporting","C")]+[bind(a["evidence_ids"][0],"Gate Evidence",a["gate_id"]) for a in g]
    return sc(family=f,gates=g,bindings=b,**kw)
def evset():return [e(),e("E2","D5"),e("E3","D3"),e("E4","D4"),e("CTX","CSM_CONTEXT")]
class Cases(unittest.TestCase):
    def test_T01(self):
        s=family("F1");s["bindings"] += [bind("E4","Contextual","C"),bind("E2","Opposing","C")]
        q=one(snap(s,ev=evset()))
        self.assertEqual(set(b["role"] for b in q["scenario"]["bindings"]),ROLES)
        self.assertEqual(q["claim_checks"][0]["admitted_value"],"High");self.assertEqual(q["gate_diagnostic"],"ALL_SUPPLIED_REQUIRED_GATES_SATISFIED")
        self.assertNotIn("Confirmed",str(q));self.assertNotIn("score",str(q))
    def test_T02(self):
        common=sc("I",kind="INTRINSIC",direction=None,claims=[claim("BI","Bullish","BIAS")],bindings=[bind("E1","Premise-Defining","P")])
        a=sc("A",competitors=["B"],claim_refs=["BI"],bindings=[bind("E1","Premise-Defining","P"),bind("E2","Supporting","C")])
        b=sc("B",direction="DOWN",competitors=["A"],claim_refs=["BI"],claims=[claim("CB")],bindings=[bind("E1","Premise-Defining","P"),bind("E2","Opposing","CB")])
        q=check(snap(common,a,b));self.assertEqual([a["scenario"]["scenario_id"] for a in q["scenarios"]],["A","B","I"])
        self.assertEqual(q["scenarios"][2]["claim_checks"][0]["admitted_value"],"Bullish")
        self.assertEqual(q["scenarios"][0]["scenario"]["competitors"],["B"])
        b["claims"][0]["claim_id"]="BI"
        with self.assertRaises(InputError):check(snap(common,a,b))
    def test_T03(self):
        q=one(snap(sc(conflicts=[conflict()])))
        self.assertEqual(q["claim_checks"][0]["admitted_value"],"High");self.assertEqual(q["scenario"]["conflicts"][0]["type"],"CFT-1")
    def test_T04(self):
        a=sc(conflicts=[conflict(kind="CFT-2")]);self.assertEqual(c0(snap(a))["admitted_value"],"High")
        a["conflicts"][0]["decisive"]=True
        q=c0(snap(a));self.assertIsNone(q["admitted_value"]);self.assertEqual(q["disposition"],"WITHHELD_DEPENDENCY_UNAVAILABLE")
    def test_T05(self):
        a=sc(conflicts=[conflict(kind="CFT-3",targets=["P"],dec=True)])
        q=c0(snap(a));self.assertEqual((q["supplied_value"],q["admitted_value"],q["disposition"]),("High",None,"WITHHELD_DECISIVE_CONTRADICTION"))
        a["predicates"]=[pred(state="NOT SATISFIED",eids=["E1"],independent_negative=True)]
        a["conflicts"]=[conflict(kind="CFT-3",targets=["P"],eids=["E2"],dec=True)]
        q=one(snap(a));self.assertEqual(q["premise_checks"][0]["effective_state"],"NOT SATISFIED");self.assertIn("P",q["claim_checks"][0]["negative"])
    def test_T06(self):
        a=family("F1");g=GATES["F1"][0];a["claims"]=[claim(g=[g]),claim("OTHER")];a["conflicts"]=[conflict(kind="CFT-4",targets=[g,"C"],dec=True)]
        q=one(snap(a,ev=evset()));self.assertEqual(q["gate_diagnostic"],"HAS_INDETERMINATE")
        self.assertIsNone(q["claim_checks"][0]["admitted_value"]);self.assertEqual(q["claim_checks"][1]["admitted_value"],"High")
    def test_T07(self):
        a=sc(predicates=[]);q=one(snap(a));self.assertEqual(q["premise_checks"][0]["effective_state"],"INDETERMINATE");self.assertIsNone(q["claim_checks"][0]["admitted_value"])
        a=sc(predicates=[pred(state="NOT SATISFIED")]);q=c0(snap(a));self.assertEqual(q["disposition"],"WITHHELD_PREMISE_NOT_SATISFIED")
        q=c0(snap(sc(),ev=[e(),e("E2","D5"),e("VP","D2",availability="UNAVAILABLE"),e("OB","D4",availability="NOT_EVALUATED")]))
        self.assertEqual(q["admitted_value"],"High")
    def test_T08(self):
        a=family("F1");a["gates"][0]["state"]="NOT SATISFIED"
        es=evset()+[e("S"+str(i),"D5") for i in range(8)]
        a["bindings"] += [bind("S"+str(i),"Supporting","C") for i in range(8)]
        q=one(snap(a,ev=es));self.assertEqual(q["gate_diagnostic"],"HAS_NOT_SATISFIED")
        self.assertEqual([g for g in q["gate_checks"] if g["id"]==a["gates"][0]["gate_id"]][0]["effective_state"],"NOT SATISFIED")
    def test_T09(self):
        a=family("F2");g=GATES["F2"][-1];a["gates"].pop();a["bindings"] += [bind("E4","Supporting","C")]
        q=one(snap(a,ev=evset()));self.assertEqual(q["gate_diagnostic"],"HAS_INDETERMINATE")
        a["gates"].append(gate(g,"E4"));a["bindings"].append(bind("E4","Gate Evidence",g))
        q=one(snap(a,ev=evset()));self.assertIn("D3_BASIS_REQUIRED",[x for x in q["gate_checks"] if x["id"]==g][0]["reasons"])
    def test_T10(self):
        a=family("F4");a["gates"][0]["state"]="NOT SATISFIED";q=one(snap(a,ev=evset()));self.assertEqual(q["gate_diagnostic"],"HAS_NOT_SATISFIED")
        a["gates"][0]["state"]="SATISFIED";q=one(snap(a,ev=evset()));self.assertEqual(q["gate_diagnostic"],"ALL_SUPPLIED_REQUIRED_GATES_SATISFIED");self.assertNotIn("Confirmed",str(q))
    def test_T11(self):
        a=family("F3");a["gates"][0]["valid_until"]=110;self.assertEqual(one(snap(a,ev=evset()))["gate_diagnostic"],"HAS_INDETERMINATE")
        a=family("F3");es=evset();es[0].update(sufficiency="DEGRADED",verified=False)
        self.assertEqual(one(snap(a,ev=es))["gate_diagnostic"],"HAS_INDETERMINATE")
        es[0]["verified"]=True;es[1].update(sufficiency="DEGRADED",verified=False)
        self.assertEqual(one(snap(a,ev=es))["gate_diagnostic"],"ALL_SUPPLIED_REQUIRED_GATES_SATISFIED")
    def test_T12(self):
        q=check(snap(scenario_availability="NOT_EVALUATED"));self.assertEqual(q["scenarios"],[]);self.assertEqual(q["scenario_availability"],"NOT_EVALUATED")
        a=sc(claims=[claim(value="Indeterminate",dependencies=None)]);q=one(snap(a));self.assertEqual(q["gate_diagnostic"],"NOT_EVALUATED");self.assertEqual(q["claim_checks"][0]["admitted_value"],"Indeterminate")
        a["claims"]=[claim(value="High",dependencies=None)];self.assertIsNone(c0(snap(a))["admitted_value"])
        a["claims"]=[claim(value=None,dependencies=None)];self.assertEqual(c0(snap(a))["disposition"],"NOT_EVALUATED")
    def test_T13(self):
        a=family("F1");a["gates"][0]["state"]="NOT SATISFIED";a["bindings"].append(bind("CTX","Contextual","C"));a["claims"][0]["confidence"]="C4"
        for desc in ["FAVORABLE","ADVERSE"]:
            es=evset();es[-1]["meaning"]=desc;q=one(snap(a,ev=es));self.assertEqual(q["gate_diagnostic"],"HAS_NOT_SATISFIED");self.assertEqual(q["claim_checks"][0]["admitted_value"],"High")
        a["claims"][0]["confidence"]="C0";self.assertIsNone(c0(snap(a,ev=evset()))["admitted_value"])
        a["bindings"].append(bind("CTX","Gate Evidence",GATES["F1"][0]))
        with self.assertRaises(InputError):check(snap(a,ev=evset()))
    def test_T14(self):
        es=[e(),e("E2","D5",parents=["E1"]),e("DUP","D4",parents=["E1"])]
        a=sc(bindings=[bind("E1","Premise-Defining","P"),bind("E2","Supporting","C"),bind("DUP","Supporting","C")])
        q=check(snap(a,ev=es));self.assertEqual([z["parents"] for z in q["evidence"] if z["evidence_id"]!="E1"],[["E1"],["E1"]])
        blocked=deepcopy(es);blocked[0]["verified"]=False
        a2=sc(predicates=[pred(eids=["E2"])],bindings=[bind("E2","Premise-Defining","P")])
        self.assertIsNone(c0(snap(a2,ev=blocked))["admitted_value"])
        bad=deepcopy(es);bad[0]["parents"]=["E2"]
        with self.assertRaises(InputError):check(snap(a,ev=bad))
        with self.assertRaises(InputError):check(snap(a,ev=es+[e()]))
        bad=deepcopy(es);bad[0]["identity"]["island"]="OTHER"
        with self.assertRaises(InputError):check(snap(a,ev=bad))
    def test_T15(self):
        a=snap(sc());future=snap(sc(),ev=[e(),e("E2","D5"),e("SECRET")],snapshot_id="FUTURE",as_of=200,assessment_at=210)
        self.assertEqual(evaluate(freeze([future,a],110)),evaluate(a));self.assertNotIn("SECRET",str(evaluate(freeze([future,a],110))))
        for kw in [dict(detected_at=120),dict(observation_end=101,detected_at=105),dict(identity=I|{"horizon":"TTF"}),dict(identity=I|{"source_regime":"NEW"})]:
            with self.assertRaises(InputError):check(snap(sc(),ev=[e(**kw),e("E2","D5")]))
        for kw in [dict(complete=False),dict(valid_until=110)]:
            self.assertIsNone(c0(snap(sc(),ev=[e(**kw),e("E2","D5")]))["admitted_value"])
        with self.assertRaises(InputError):check(snap(sc(conflicts=[conflict(detected_at=120)])))
    def test_T16(self):
        a=family("F2");a["competitors"]=["B"];b=family("F4");b.update(scenario_id="B",competitors=["A"],direction="DOWN",claims=[claim("CB")]);b["bindings"][1]["target"]="CB"
        a["conflicts"]=[conflict(kind="CFT-3",dec=True)]
        original=snap(a,b,ev=evset());q,h=evaluate(original);shuffled=deepcopy(original)
        shuffled["evidence"].reverse();shuffled["scenarios"].reverse()
        for s in shuffled["scenarios"]:s["bindings"].reverse();s["gates"].reverse();s["conflicts"].reverse()
        self.assertEqual(evaluate(shuffled),(q,h))
        later=deepcopy(original);later["snapshot_id"]="FIXTURE-2";later["assessment_at"]=120
        later["evidence"].append(e("RES","D2",detected_at=115,observation_end=100))
        later["scenarios"][0]["bindings"].append(bind("RES","Supporting","C"))
        later["scenarios"][0]["conflicts"][0].update(disposition="RESOLVED",resolution_evidence=["RES"])
        bad=deepcopy(later);bad["scenarios"][0]["conflicts"][0]["resolution_evidence"]=[]
        with self.assertRaises(InputError):evaluate(bad)
        q2,h2=evaluate(later);self.assertNotEqual(h,h2);self.assertIsNone(q["scenarios"][0]["claim_checks"][0]["admitted_value"]);self.assertEqual(q2["scenarios"][0]["claim_checks"][0]["admitted_value"],"High")
        self.assertEqual(evaluate(original),(q,h))
if __name__=="__main__":unittest.main(verbosity=2)
