"""16 focused synthetic groups from CP156; no market inputs."""
import unittest
from copy import deepcopy
from setup_lifecycle_contract import (
    OK, BAD, UNKNOWN, OUT, GATES, D3, IDENTITY, SCOPE,
    compare_identities, compare_history, validate_snapshot,
)


def fixture(family="F1", setup_id="S-A", confirmed=True):
    i = dict(zip(IDENTITY, [setup_id, family, "UP", "4h", "ARTIFICIAL", "M", "I",
                            "SC-"+setup_id, "premise", "confirm-spec", "invalidate-spec",
                            "validity-rule", "resolution-rule", "V-test"]))
    scope = {k: i[k] for k in SCOPE}
    refs = {}
    def add(rid, dimension=None, predicate=None, t=0):
        refs[rid] = dict(scope, artificial=True, setup_ids=[setup_id],
                         scenario_ids=[i["origin_scenario_id"]], event_time=t, available_at=t,
                         dimension=dimension, predicate=predicate)
    for rid in ("premise", "confirm-spec", "invalidate-spec", "validity-rule", "resolution-rule",
                "proof", "reason"):
        add(rid)
    gates = {}
    for j,name in enumerate(GATES[family]):
        rid = "g"+str(j)
        add(rid, "D3" if name in D3 else "D1", name, 3+j)
        gates[name] = dict(state="SATISFIED", verified=True, decisive_degradation=False,
                           valid_from=3+j, valid_until=10, evidence_refs=[rid])
    def ev(eid, parent, a, b, t):
        return dict(scope, artificial=True, setup_id=setup_id, method_version=i["method_version"],
                    event_id=eid, previous_event_id=parent, from_state=a, to_state=b,
                    event_time=t, available_at=t, observation_cut=t, evidence_refs=["proof"], reason_ref="reason")
    events = [ev("E0", None, None, "Watch", 1), ev("E1", "E0", "Watch", "Developing", 2)]
    if confirmed:
        e = ev("E2", "E1", "Developing", "Confirmed", 5)
        e["confirmation"] = dict(window=[3,5], confirmation_event=5, invalidation=False,
                                 lapse=False, critical_ambiguity=False, gates=gates)
        events.append(e)
    snapshot = dict(artificial=True, identity=i, cut=5, state=events[-1]["to_state"],
                    last_event_id=events[-1]["event_id"], evidence_refs=["proof"],
                    timing="Indeterminate", technical_room=None, csm=None, confidence=None,
                    assessment_suspended=False, epistemic="Indeterminate")
    return snapshot, events, refs


def append(s,e,to_state,facts,t=6):
    s,e=deepcopy(s),deepcopy(e)
    prior=e[-1]; new={k:prior[k] for k in SCOPE}
    new.update(artificial=True,setup_id=prior["setup_id"],method_version=prior["method_version"],
               event_id="E"+str(len(e)),previous_event_id=prior["event_id"],from_state=prior["to_state"],
               to_state=to_state,event_time=t,available_at=t,observation_cut=t,evidence_refs=["proof"],
               reason_ref="reason",reason_facts=facts)
    e.append(new);s.update(cut=t,state=to_state,last_event_id=new["event_id"])
    return s,e


class Tests(unittest.TestCase):
    def check(self,s,e,r,expected):
        result=validate_snapshot(s,e,r)
        self.assertEqual(result["diagnostic"],expected,result)
        return result

    def test_T01(self):
        s,e,r=fixture(); original=deepcopy((s,e,r))
        x=self.check(s,e,r,OK)
        self.assertEqual((s,e,r),original)
        self.assertEqual(x["supplied_record"]["snapshot"],s)
        self.assertNotIn("state",x)
        self.assertEqual(len(x["sha256"]),64)
        for key,value in [("market","OTHER"),("setup_ids",["OTHER"]),("available_at",20)]:
            rr=deepcopy(r);rr["premise"][key]=value
            self.check(s,e,rr,UNKNOWN if key=="available_at" else BAD)

    def test_T02(self):
        s,e,r=fixture()
        for k,v in [("family","F2"),("direction","DOWN"),("horizon","1d"),("premise_ref","other"),("method_version","V2")]:
            changed=dict(s["identity"],**{k:v})
            self.assertEqual(compare_identities(s["identity"],changed)["diagnostic"],BAD)
        new,ne,nr=fixture("F2","S-B")
        self.assertEqual(compare_identities(s["identity"],new["identity"])["diagnostic"],OK)
        self.check(new,ne,nr,OK)

    def test_T03(self):
        self.check(dict(artificial=True,object_absent=True),[],{},OK)
        s,e,r=fixture();s["assessment_suspended"]=True
        self.assertTrue(self.check(s,e,r,OK)["supplied_record"]["snapshot"]["assessment_suspended"])
        for label in ("No Setup","Indeterminate","Assessment Suspended"):
            self.check(dict(s,state=label),e,r,BAD)
        self.check(dict(s,object_absent=True),e,r,BAD)
        self.check(s,[],r,UNKNOWN)

    def test_T04(self):
        s,e,r=fixture("F1")
        self.check(s,e,r,OK)
        gate=e[-1]["confirmation"]["gates"]["Trend Integrity Preserved"]
        gate["state"]="NOT SATISFIED";s["confidence"]="C-test";s["csm"]="supportive"
        self.check(s,e,r,BAD)

    def test_T05(self):
        s,e,r=fixture("F2"); self.check(s,e,r,OK)
        name=GATES["F2"][-1];g=e[-1]["confirmation"]["gates"]
        saved=g.pop(name);self.check(s,e,r,UNKNOWN)
        g[name]=saved;saved["state"]="NOT SATISFIED";self.check(s,e,r,BAD)
        saved["state"]="SATISFIED";r["g2"]["predicate"]="Breach";self.check(s,e,r,UNKNOWN)

    def test_T06(self):
        s,e,r=fixture("F3");self.check(s,e,r,OK)
        del e[-1]["confirmation"]["gates"]["Transition Resolved"]
        self.check(s,e,r,UNKNOWN)

    def test_T07(self):
        s,e,r=fixture("F4");self.check(s,e,r,OK)
        s2,e2,r2=fixture("F2","S-B");self.check(s2,e2,r2,OK)
        self.assertNotEqual(s["identity"]["setup_id"],s2["identity"]["setup_id"])
        e[-1]["confirmation"]["gates"][GATES["F4"][-1]]["state"]="INDETERMINATE"
        self.check(s,e,r,UNKNOWN);self.check(s2,e2,r2,OK)

    def test_T08(self):
        s,e,r=fixture();self.check(s,e,r,OK)
        for flag in ("invalidation","lapse","critical_ambiguity"):
            ee=deepcopy(e);ee[-1]["confirmation"][flag]=True
            self.check(s,ee,r,UNKNOWN if flag=="critical_ambiguity" else BAD)

    def test_T09(self):
        s,e,r=fixture()
        for mutation in ("expired","nonoverlap","window","future","same_time","not_first"):
            ee,rr=deepcopy(e),deepcopy(r);c=ee[-1]["confirmation"];g=c["gates"]
            if mutation=="expired":g[GATES["F1"][0]]["valid_until"]=4
            elif mutation=="nonoverlap":g[GATES["F1"][0]]["valid_until"]=3;g[GATES["F1"][1]]["valid_from"]=4
            elif mutation=="window":del c["window"]
            elif mutation=="future":rr["g2"]["available_at"]=6
            elif mutation=="same_time":ee[-1].update(event_time=2,available_at=2,observation_cut=2)
            else:g[GATES["F1"][-1]]["valid_from"]=4
            self.check(s,ee,rr,UNKNOWN if mutation in {"window","future","same_time"} else BAD)

    def test_T10(self):
        s,e,r=fixture();s["confidence"]="HIGH";s["csm"]="supportive";s["optional_degradation"]=True
        self.check(s,e,r,OK)
        e[-1]["confirmation"]["gates"][GATES["F1"][0]]["decisive_degradation"]=True
        self.check(s,e,r,UNKNOWN)
        e[-1]["confirmation"]["gates"][GATES["F1"][0]]["decisive_degradation"]=False
        for dimension in ("CSM","Confidence"):
            rr=deepcopy(r);rr["g0"]["dimension"]=dimension
            self.check(s,e,rr,UNKNOWN)

    def test_T11(self):
        s,e,r=fixture(confirmed=False)
        for state in ("Watch","Developing"):
            ee=e[:1] if state=="Watch" else e
            ss=dict(s,state=state,last_event_id=ee[-1]["event_id"])
            ss,ee=append(ss,ee,"Lapsed",dict(relevance_lost=True,no_falsification=True))
            self.check(ss,ee,r,OK)
        s,e,r=fixture();s,e=append(s,e,"Lapsed",dict(relevance_lost=True,no_falsification=True))
        self.check(s,e,r,BAD)

    def test_T12(self):
        s,e,r=fixture();s,e=append(s,e,"Resolved",dict(technical_function_fulfilled=True));self.check(s,e,r,OK)
        s,e,r=fixture(confirmed=False);s,e=append(s,e,"Resolved",dict(technical_function_fulfilled=True));self.check(s,e,r,BAD)

    def test_T13(self):
        s,e,r=fixture();s,e=append(s,e,"Extended",dict(thesis_valid=True,timing_deteriorated=True))
        self.check(s,e,r,OK)
        ss,ee=append(s,e,"Confirmed",{},7);self.check(ss,ee,r,BAD)
        new,ne,nr=fixture(setup_id="S-NEW");self.check(new,ne,nr,OK)
        self.assertEqual(compare_identities(s["identity"],new["identity"])["diagnostic"],OK)

    def test_T14(self):
        for terminal,facts,confirmed in [
            ("Invalidated",dict(premise_falsified=True),True),
            ("Resolved",dict(technical_function_fulfilled=True),True),
            ("Lapsed",dict(relevance_lost=True,no_falsification=True),False)]:
            s,e,r=fixture(confirmed=confirmed);s,e=append(s,e,terminal,facts)
            old=self.check(s,e,r,OK)
            ss,ee=append(s,e,"Watch",{},7);self.check(ss,ee,r,BAD)
            self.assertEqual(self.check(s,e,r,OK)["sha256"],old["sha256"])
            self.assertEqual(compare_identities(s["identity"],dict(s["identity"],direction="DOWN"))["diagnostic"],BAD)
            restart,re,rr=fixture(confirmed=confirmed)
            restart["cut"]=8
            self.assertEqual(compare_history(s,e,restart,re,rr)["diagnostic"],BAD)

    def test_T15(self):
        s,e,r=fixture()
        self.check(s,e+[deepcopy(e[-1])],r,BAD)
        for changes,expected in [
            ({"previous_event_id":"MISSING"},UNKNOWN),
            ({"setup_id":"OTHER"},BAD),
            ({"available_at":6,"observation_cut":6},UNKNOWN),
            ({"event_time":2,"available_at":2,"observation_cut":2},UNKNOWN),
            ({"island":"OTHER"},BAD)]:
            ee=deepcopy(e);ee[-1].update(changes);self.check(s,ee,r,expected)
        ee=deepcopy(e);other=deepcopy(ee[-1]);other["event_id"]="OTHER";ee.append(other)
        self.check(s,ee,r,UNKNOWN)

    def test_T16(self):
        s,e,r=fixture();old=self.check(s,e,r,OK)
        ss,ee=append(s,e,"Extended",dict(thesis_valid=True,timing_deteriorated=True))
        result=compare_history(s,list(reversed(e)),ss,list(reversed(ee)),r)
        self.assertEqual(result["diagnostic"],OK);self.assertEqual(result["earlier_sha256"],old["sha256"])
        self.assertEqual(self.check(s,list(reversed(e)),r,OK)["sha256"],old["sha256"])
        altered=deepcopy(ee);altered[0]["evidence_refs"]=["reason"]
        self.assertEqual(compare_history(s,e,ss,altered,r)["diagnostic"],BAD)
        self.check(s,[],r,UNKNOWN)
        self.check(s,ee,r,UNKNOWN)


if __name__ == "__main__":
    unittest.main(verbosity=2)
