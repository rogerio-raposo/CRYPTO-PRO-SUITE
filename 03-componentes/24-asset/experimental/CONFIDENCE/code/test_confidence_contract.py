"""T01–T12 CP158 synthetic record consistency. No real data."""
import unittest
from copy import deepcopy
from confidence_contract import OK, BAD, UNKNOWN, LEVELS, COMPONENTS, validate_snapshot

SCOPE = dict(asset="ARTIFICIAL", market="M", horizon="4h", source="CAN", island="I", operation="OP")


def evidence(eid, claims=("A",), predicate="Price", cls="Observed", parents=(), **kw):
    e = dict(evidence_id=eid, revision="r1", artificial=True, scope=deepcopy(SCOPE),
             claim_ids=list(claims), predicate=predicate, evidence_class=cls, role="Supporting",
             parents=list(parents), provenance="artificial-source", observed_at=1, available_at=2,
             valid_from=2, valid_until=20, verified=True, admissible=True)
    e.update(kw)
    return e


def claim(cid="A", level="C2", kind="Intrinsic", **kw):
    c = dict(claim_id=cid, kind=kind, scope=deepcopy(SCOPE), method_profile="ART",
             supplied_level=level, level_name=LEVELS[level], confidence_availability="AVAILABLE",
             classification_kind="SUBSTANTIVE", classification_availability="AVAILABLE",
             supplied_value="Bullish", prior_disposition="ADMITTED", local_sufficiency="SUFFICIENT",
             evidence_refs=["E"], conflict_refs=[], dependencies=[dict(evidence_id="E", decisive=True)],
             components=[dict(component_code=k, availability="NOT_EVALUATED", reason="not assessed")
                         for k in sorted(COMPONENTS)],
             bottlenecks=[], limitations=[], independent_pairs=[])
    c.update(kw)
    return c


def fixture():
    return dict(artificial=True, scope=deepcopy(SCOPE), cut=10, claims=[claim()],
                evidence=[evidence("E")], conflicts=[], global_sufficiency="SUFFICIENT")


def result(s, cid="A"):
    return next(r for r in validate_snapshot(s)["claim_results"] if r["supplied_claim"]["claim_id"] == cid)


def conflict(cid, typ, decisive, claims=("A",), **kw):
    c = dict(conflict_id=cid, type=typ, decisive=decisive, resolved=False, claim_ids=list(claims), evidence_refs=["E"])
    c.update(kw)
    return c


class Tests(unittest.TestCase):
    def check(self,s,status,admitted,cid="A"):
        r=result(s,cid)
        self.assertEqual(r["diagnostic"],status,r)
        self.assertEqual(r["admitted_supplied_value"],admitted,r)
        return r

    def test_T01(self):
        s=fixture();s["claims"].append(claim("B","C4"));s["evidence"][0]["claim_ids"]=["A","B"]
        self.assertEqual(self.check(s,OK,"Bullish")["supplied_claim"]["supplied_level"],"C2")
        self.assertEqual(self.check(s,OK,"Bullish","B")["supplied_claim"]["supplied_level"],"C4")
        self.assertNotIn("global_confidence",validate_snapshot(s))

    def test_T02(self):
        s=fixture();c=s["claims"][0]
        self.assertEqual(len(c["components"]),6)
        for level in LEVELS:
            c.update(supplied_level=level,level_name=LEVELS[level])
            self.check(s,UNKNOWN if level=="C0" else OK,None if level=="C0" else "Bullish")
        c.update(supplied_level="C6",level_name="Invalid")
        self.check(s,BAD,None)
        c.update(supplied_level="C2",level_name="High")
        self.check(s,BAD,None)
        c.update(supplied_level="C2",level_name="Moderate")
        c["components"].pop()
        self.assertIn("C6: not supplied",self.check(s,OK,"Bullish")["limitations"])
        c["components"].append(dict(component_code="C0",availability="NOT_EVALUATED",reason="x"))
        self.check(s,BAD,None)

    def test_T03(self):
        s=fixture();c=s["claims"][0]
        c.update(supplied_level=None,level_name=None,confidence_availability="NOT_EVALUATED",confidence_reason="none")
        self.assertIsNone(self.check(s,UNKNOWN,None)["supplied_claim"]["supplied_level"])
        c.update(supplied_level="C0",level_name="Insufficient",confidence_availability="AVAILABLE")
        self.assertEqual(self.check(s,UNKNOWN,None)["supplied_claim"]["supplied_level"],"C0")
        c.update(classification_kind="EPISTEMIC",supplied_value="Indeterminate")
        r=result(s);self.assertEqual(r["admitted_supplied_value"],"Indeterminate")
        c.update(classification_kind="ABSENT",classification_availability="UNAVAILABLE",supplied_value=None)
        self.check(s,UNKNOWN,None)

    def test_T04(self):
        s=fixture();s["evidence"][0]["provenance"]="fallback:artificial"
        self.check(s,OK,"Bullish")
        for edits,expected in [
            (dict(available_at=11),UNKNOWN),(dict(valid_until=9),UNKNOWN),
            (dict(scope=dict(SCOPE,horizon="1d")),BAD),
            (dict(parents=["MISSING"]),UNKNOWN),(dict(parents=["E"]),BAD),
            (dict(provenance=None),UNKNOWN)]:
            ss=deepcopy(s);ss["evidence"][0].update(edits);self.check(ss,expected,None)
        ss=deepcopy(s);ss["evidence"][0]["parents"]=["P"];ss["evidence"].append(evidence("P",available_at=3))
        self.check(ss,BAD,None)

    def test_T05(self):
        s=fixture();c=s["claims"][0]
        self.check(s,OK,"Bullish")
        c.update(local_sufficiency="DEGRADED",supplied_level="C1",level_name="Low")
        self.check(s,OK,"Bullish")
        c.update(supplied_level="C4",level_name="Very High");self.check(s,OK,"Bullish")
        s["global_sufficiency"]="INSUFFICIENT";self.check(s,OK,"Bullish")
        c["local_sufficiency"]="INSUFFICIENT";self.check(s,UNKNOWN,None)

    def test_T06(self):
        s=fixture();c=s["claims"][0]
        s["evidence"].append(evidence("P",predicate="Liquidity Proxy",cls="Proxy",parents=["E"]))
        c["evidence_refs"].append("P")
        c["dependencies"].append(dict(evidence_id="P",decisive=True,predicate="Liquidity Proxy"))
        copy=deepcopy(s);self.check(s,OK,"Bullish");self.assertEqual(s,copy)
        c["dependencies"][-1]["predicate"]="Observed Liquidity"
        self.check(s,BAD,None)
        self.assertEqual(s["evidence"][-1]["evidence_class"],"Proxy")
        c["dependencies"][-1].update(predicate="Liquidity Proxy",evidence_class="Observed")
        self.check(s,BAD,None)
        c["dependencies"][-1]["evidence_class"]="Proxy"
        self.check(s,OK,"Bullish")

    def test_T07(self):
        s=fixture();c=s["claims"][0]
        s["evidence"].append(evidence("P",parents=["E"]))
        c["evidence_refs"].append("P")
        c["independent_pairs"]=[["E","P"]]
        self.check(s,BAD,None)
        c["independent_pairs"]=[];self.check(s,OK,"Bullish")
        s["evidence"][-1]["parents"]=[];c["independent_pairs"]=[["E","P"]]
        self.assertIn("independence supplied, not authenticated: E/P",self.check(s,OK,"Bullish")["limitations"])

    def test_T08(self):
        s=fixture();s["claims"].append(claim("B","C1"));s["evidence"][0]["claim_ids"]=["A","B"]
        c=s["claims"][0];c["conflict_refs"]=["X"]
        for typ,decisive,expected in [("CFT-1",False,OK),("CFT-2",False,OK),("CFT-3",True,UNKNOWN),("CFT-4",True,UNKNOWN)]:
            s["conflicts"]=[conflict("X",typ,decisive)]
            r=self.check(s,expected,"Bullish" if expected==OK else None)
            self.assertEqual(r["supplied_claim"]["supplied_level"],"C2")
            self.check(s,OK,"Bullish","B")
        c["conflict_refs"]=[];self.check(s,UNKNOWN,None)
        c["conflict_refs"]=["X"];s["conflicts"][0].update(resolved=True,resolution_ref="MISSING")
        self.check(s,UNKNOWN,None)

    def test_T09(self):
        s=fixture();c=s["claims"][0];c["evidence_refs"].append("MISSING")
        c["dependencies"].append(dict(evidence_id="MISSING",decisive=False))
        c["bottlenecks"]=["declared-bottleneck"]
        r=self.check(s,OK,"Bullish");self.assertEqual(r["supplied_claim"]["bottlenecks"],["declared-bottleneck"])
        c["dependencies"][-1]["decisive"]=True;self.check(s,UNKNOWN,None)

    def test_T10(self):
        s=fixture();c=s["claims"][0];c.update(kind="Setup",setup_id="S",lifecycle="Confirmed",supplied_level="C4",level_name="Very High",prior_disposition="WITHHELD",hard_gate_failed=True)
        upstream=dict(SCOPE,asset="SYSTEM",market="ROT")
        s["evidence"].append(evidence("CS",claims=("A","B"),scope=upstream,role="Contextual"))
        c["upstream_scope"]=upstream;c["evidence_refs"].append("CS")
        b=claim("B","C4",kind="CSM",scope=upstream,upstream_scope=upstream,evidence_refs=["CS"],dependencies=[dict(evidence_id="CS",decisive=True)],supplied_value="Aligned")
        s["claims"].append(b)
        self.check(s,UNKNOWN,None);self.check(s,OK,"Aligned","B")
        c.update(supplied_level="C1",level_name="Low",prior_disposition="ADMITTED",hard_gate_failed=False)
        self.assertEqual(self.check(s,OK,"Bullish")["supplied_claim"]["lifecycle"],"Confirmed")
        c["dependencies"].append(dict(evidence_id="CS",decisive=True));self.check(s,UNKNOWN,None)
        c["dependencies"].pop()
        s["evidence"][0]["parents"]=["CS"]
        self.check(s,BAD,None)
        self.check(s,OK,"Aligned","B")

    def test_T11(self):
        s=fixture();c=s["claims"][0];c["method_maturity"]="P0 PASS"
        c6=next(x for x in c["components"] if x["component_code"]=="C6")
        c6.update(availability="AVAILABLE",evidence_refs=["E"])
        self.assertTrue(any("C6: classification stability not supplied" in x for x in self.check(s,OK,"Bullish")["limitations"]))
        s["evidence"].append(evidence("ST",predicate="Classification Stability",validation_scope="CLASSIFICATION"))
        c6["evidence_refs"]=["ST"]
        self.assertFalse(any("C6: classification stability not supplied" in x for x in self.check(s,OK,"Bullish")["limitations"]))

    def test_T12(self):
        s=fixture();s["claims"].append(claim("B","C1"));s["evidence"][0]["claim_ids"]=["A","B"]
        old=deepcopy(s);a=validate_snapshot(s)
        reordered=deepcopy(s);reordered["claims"].reverse();reordered["evidence"][0]["claim_ids"].reverse()
        for c in reordered["claims"]:c["components"].reverse()
        self.assertEqual(validate_snapshot(reordered),a)
        later=deepcopy(s);later["cut"]=11;later["claims"][0].update(supplied_level="C0",level_name="Insufficient")
        r=self.check(later,UNKNOWN,None)
        self.assertEqual(r["supplied_claim"]["supplied_value"],"Bullish")
        self.assertEqual(s,old);self.assertEqual(validate_snapshot(s),a)
        self.assertNotEqual(validate_snapshot(later)["supplied_snapshot_sha256"],a["supplied_snapshot_sha256"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
