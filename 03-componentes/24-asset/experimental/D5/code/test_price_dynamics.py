"""CP146 cases T01–T20; fictional candles only. Original P0 replay."""
import copy
import json
import sys
import unittest
from dataclasses import replace
from fractions import Fraction
from decimal import localcontext
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"P0"/"code"))
from replay import CausalReplay, ReplayError, canonical_json_bytes, sha256_bytes
from price_dynamics import (State, Identity, Profile, InputError, DURATIONS, exact,
    decimal_string, ratio_string, consume, checkpoint, restore_checkpoint)

I=Identity("SYNTH","VENUE","SPOT","BASE","QUOTE","QUOTE/BASE","4h","SRC","S1","FIXTURE","V1")
P=Profile(3,3,"SYNTH-CP146","CANDIDATE","CP147","N3-W3")
D=DURATIONS[I.timeframe]


def candle(index,close,previous=100,identity=I,**changes):
    d=DURATIONS[identity.timeframe]
    o,c=exact(previous),exact(close)
    out=dict(open_time_us=index*d,interval_end_us=(index+1)*d,
        instrument=identity.instrument,timeframe=identity.timeframe,analysis_island_id="I1",
        complete=True,p0_admissible=True,data_origin="DERIVED",evidence_ref=f"SYNTH-{index}",
        quality_flags=[],open=decimal_string(o),high=decimal_string(max(o,c)+1),
        low=decimal_string(min(o,c)-1),close=decimal_string(c))
    return out | changes


def process(s,r,identity=I,t=None):
    return consume(s,r,identity,r["interval_end_us"] if t is None else t)


def rows(closes,*,identity=I,scale=1,start=0):
    out=[]
    prev=100
    for j,c in enumerate(closes):
        row=candle(start+j,c,prev,identity)
        for k in ("open","high","low","close"):
            row[k]=decimal_string(exact(row[k])*scale)
        out.append(row)
        prev=c
    return out


def run(records,profile=P,identity=I):
    s=State(profile)
    outs=[]
    for r in records:
        s,o=process(s,r,identity)
        if o is not None:
            outs.append(o)
    return s,outs


def fixture(move=(102,104,106)):
    return rows([100]*4+list(move))


class Cases(unittest.TestCase):
    def check(self,out,**expected):
        for key,val in expected.items():
            self.assertEqual(out[key],val,key)

    def core(self,out,d,m,r,rate,direction,b,imp,path,e):
        self.check(out,displacement=d,magnitude=m,**{"return":r},rate=rate,direction=direction,
            baseline=b,impulse=imp,path=path,efficiency=e,movement_reason="OK")
        self.assertEqual(out["impulse_reason"],"OK" if imp is not None else "ZERO_BASELINE")
        self.assertEqual(out["efficiency_reason"],"OK" if e is not None else "ZERO_PATH")
        self.assertEqual(out["baseline_reason"],"OK")

    def test_T01_warmup(self):
        s,o=run(rows([100]*3))
        for j,v in enumerate(o):
            self.check(v,movement_reason="MOVEMENT_WARMUP",baseline_reason="BASELINE_WARMUP",
                efficiency_reason="MOVEMENT_WARMUP",anchor_close=None,direction=None,
                displacement=None,magnitude=None,**{"return":None},rate=None,path=None,
                efficiency=None,impulse=None,contiguous_count=j+1,tr=None if j==0 else "2")
        self.assertEqual(o[0]["tr_reason"],"TR_NO_PREV_CLOSE")
        self.assertEqual(o[1]["tr_reason"],"OK")

    def test_T02_partial_groups(self):
        o=run(rows([100]*4))[1][-1]
        self.check(o,displacement="0",magnitude="0",direction="FLAT",**{"return":"0.000000000000"},
            rate="0.000000000000",path="0",efficiency=None,efficiency_reason="ZERO_PATH",
            baseline=None,impulse=None,baseline_reason="BASELINE_WARMUP",
            impulse_reason="BASELINE_WARMUP",anchor_end_us=D)

    def test_T03_up(self):
        s,out=run(fixture());o=out[-1]
        self.core(o,"6","6","0.060000000000","0.020000000000","UP","2","3.000000000000","6","1.000000000000")
        self.check(o,anchor_close="100",current_close="106",baseline_fraction="0.020000000000",
            anchor_end_us=4*D,interval_end_us=7*D,replay_timestamp_us=7*D,
            baseline_evidence=[f"SYNTH-{j}" for j in range(4)],
            window_evidence=[f"SYNTH-{j}" for j in range(3,7)])
        self.assertEqual(len(s.history),7)
        self.assertEqual(o["identity"],s.snapshot()["identity"])

    def test_T04_down(self):
        self.core(run(fixture((98,96,94)))[1][-1],"-6","6","-0.060000000000","-0.020000000000",
            "DOWN","2","3.000000000000","6","1.000000000000")

    def test_T05_efficiency(self):
        self.core(run(fixture((104,102,106)))[1][-1],"6","6","0.060000000000","0.020000000000",
            "UP","2","3.000000000000","10","0.600000000000")

    def test_T06_round_trip(self):
        self.core(run(fixture((102,98,100)))[1][-1],"0","0","0.000000000000","0.000000000000",
            "FLAT","2","0.000000000000","8","0.000000000000")

    def test_T07_flat_closes(self):
        r=fixture((100,100,100))
        r[5].update(high="110",low="90")
        self.core(run(r)[1][-1],"0","0","0.000000000000","0.000000000000","FLAT","2",
            "0.000000000000","0",None)

    def test_T08_zero_baseline(self):
        for move,eff in [((102,104,106),"1.000000000000"),((100,100,100),None)]:
            with self.subTest(move=move):
                r=fixture(move)
                for b in r[:4]:
                    b.update(high="100",low="100",open="100",close="100")
                o=run(r)[1][-1]
                self.check(o,baseline="0",baseline_fraction="0.000000000000",impulse=None,
                    baseline_reason="OK",impulse_reason="ZERO_BASELINE",efficiency=eff,
                    efficiency_reason="OK" if eff else "ZERO_PATH",movement_reason="OK")

    def test_T09_extreme_baseline(self):
        r=fixture()
        r[3].update(high="110",low="90",quality_flags=["EXTREME"])
        s,o=run(r)
        self.check(o[-1],baseline="2",impulse="3.000000000000",window_quality_flags=["EXTREME"])
        self.assertEqual(s.history[3].flags,("EXTREME",))
        mean=Fraction(sum([2,2,20]),3)
        self.assertEqual(mean,8)
        self.assertEqual(ratio_string(6/mean),"0.750000000000")

    def test_T10_no_self_normalization(self):
        self.check(run(fixture((120,140,160)))[1][-1],baseline="2",displacement="60",
            impulse="30.000000000000",tr="22")

    def test_T11_scale(self):
        other=replace(I,instrument="SYNTH-SCALED",dataset="FIXTURE-SCALED")
        o=run(rows([100]*4+[102,104,106],identity=other,scale=10),identity=other)[1][-1]
        self.core(o,"60","60","0.060000000000","0.020000000000","UP","20","3.000000000000","60","1.000000000000")
        self.check(o,baseline_fraction="0.020000000000")

    def test_T12_duration(self):
        p=replace(P,n=6,parameter="N6-W3")
        o=run(rows([100]*4+list(range(101,107))),profile=p)[1][-1]
        self.core(o,"6","6","0.060000000000","0.010000000000","UP","2","3.000000000000","6","1.000000000000")
        self.assertEqual(o["profile"]["n"],6)

    def test_T13_even_volatility(self):
        p=replace(P,w=4,parameter="N3-W4")
        r=rows([100]*5+[102,104,106])
        for j,width in enumerate([2,4,6,8],1):
            r[j].update(high=str(100+width//2),low=str(100-width//2))
        with localcontext() as ctx:
            ctx.prec=2
            self.check(run(r,profile=p)[1][-1],baseline="5",impulse="1.200000000000",
                path="6",efficiency="1.000000000000")

    def test_T14_true_range(self):
        s,_=run(rows([100]))
        s,o=process(s,candle(1,106,105,open="105",high="107",low="104"))
        self.check(o,tr="7",tr_reason="OK",tr_predecessor_evidence="SYNTH-0",tr_predecessor_end_us=D)
        s,o=process(s,candle(2,106,106,analysis_island_id="I2"))
        self.check(o,tr=None,tr_reason="TR_NO_PREV_CLOSE",tr_predecessor_evidence=None)

    def test_T15_resets(self):
        before,_=run(fixture())
        variants=[(8,I,{},"GAP"),(7,I,{"analysis_island_id":"I2"},"ISLAND"),
                  (7,I,{"explicit_gap":True},"GAP"),(7,replace(I,source="OTHER"),{},"IDENTITY"),
                  (7,replace(I,source_segment="S2"),{},"IDENTITY"),
                  (7,replace(I,quote="Q2",price_unit="Q2/BASE"),{},"IDENTITY"),
                  (2,replace(I,timeframe="1d"),{},"IDENTITY")]
        for idx,ident,ch,cause in variants:
            with self.subTest(cause=cause,identity=ident):
                s,o=process(before,candle(idx,100,100,ident,**ch),ident)
                self.assertIn(cause,o["reset_causes"])
                self.check(o,tr=None,baseline=None,efficiency=None,contiguous_count=1,
                    segment=2,movement_reason="MOVEMENT_WARMUP")
                self.assertEqual(len(s.history),1)
                island={"analysis_island_id":ch["analysis_island_id"]} if "analysis_island_id" in ch else {}
                for j in range(idx+1,idx+7):
                    s,o=process(s,candle(j,100,100,ident,**island),ident)
                    if j<idx+6:
                        self.assertIsNone(o["baseline"])
                self.check(o,baseline="2",impulse="0.000000000000",contiguous_count=7)
                self.assertEqual(len(s.history),7)

    def test_T16_incomplete_future(self):
        r=fixture()
        s,_=run(r[:-1])
        self.assertEqual(process(s,r[-1]|{"complete":False}),(s,None))
        self.assertEqual(process(s,r[-1],t=7*D-1),(s,None))
        self.check(process(s,r[-1])[1],impulse="3.000000000000",efficiency="1.000000000000")

    def test_T17_fail_closed(self):
        s,_=run(fixture())
        good=candle(7,108,106)
        changes=[{"open_time_us":6*D,"interval_end_us":7*D},{"open_time_us":5*D,"interval_end_us":6*D},
            {"open_time_us":7*D+1},{"instrument":"OTHER"},{"close":"NaN"},{"close":"Infinity"},
            {"close":"0"},{"close":"1_08"},{"close":" 108"},{"low":"-1"},{"high":"100"},{"low":"109"},{"close":1.1},
            {"p0_admissible":False},{"analysis_island_id":""},{"evidence_ref":""},
            {"quality_flags":None}]
        for c in changes:
            with self.subTest(c=c):
                before=s.snapshot()
                with self.assertRaises(InputError):
                    process(s,good|c)
                self.assertEqual(s.snapshot(),before)
        with self.assertRaises(InputError): replace(I,source="")
        with self.assertRaises(InputError): replace(I,price_unit="WRONG")
        new,o=process(s,good|{"analysis_island_id":"RECONCILED"})
        self.check(o,tr=None,baseline=None,contiguous_count=1)
        self.assertEqual(len(new.history),1)

    def test_T18_price_only(self):
        r=fixture()
        a=run(r)[1][-1]
        r[-1].update(volume=None,quote_volume=None,quality_flags=["VOLUME_MISSING","PRICE_FLAG"])
        b=run(r)[1][-1]
        for k in ("displacement","magnitude","return","rate","direction","tr","baseline","impulse","path","efficiency"):
            self.assertEqual(a[k],b[k])
        self.check(b,quality_flags=["PRICE_FLAG","VOLUME_MISSING"],
            evidence_ref="SYNTH-6",p0_admissible=True)
        s,_=run(r[:-1])
        with self.assertRaises(InputError):
            process(s,r[-1]|{"p0_admissible":False})

    def test_T19_original_replay_restart(self):
        records=fixture()+[candle(7,110,106),candle(8,109,110)]
        def replay_run(data,restart=False):
            rp=CausalReplay(data);s=State(P);out=[]
            while (batch:=rp.next_batch()) is not None:
                for r in batch.records:
                    s,o=process(s,r,t=batch.replay_timestamp_us)
                    if o is not None: out.append(o)
                if restart and rp.next_batch_index==5:
                    env=json.loads(canonical_json_bytes(checkpoint(rp,s)))
                    h=env["sha256"]
                    for profile,identity,offset in [(replace(P,n=4),I,5),(P,replace(I,venue="OTHER"),5),(P,I,4)]:
                        with self.assertRaises(InputError):
                            restore_checkpoint(CausalReplay(data),env,profile,identity,offset,h)
                    with self.assertRaises(ReplayError):
                        restore_checkpoint(CausalReplay(data+[candle(9,200,109)]),env,P,I,5,h)
                    corrupted=copy.deepcopy(env);corrupted["body"]["next_batch_index"]=4
                    with self.assertRaises(InputError):
                        restore_checkpoint(CausalReplay(data),corrupted,P,I,5,h)
                    wrong=copy.deepcopy(env)
                    wrong["body"]["next_batch_index"]=4
                    wrong["sha256"]=sha256_bytes(canonical_json_bytes(wrong["body"]))
                    with self.assertRaises(ReplayError):
                        restore_checkpoint(CausalReplay(data),wrong,P,I,4,wrong["sha256"])
                    rp=CausalReplay(data)
                    s=restore_checkpoint(rp,env,P,I,5,h)
                    self.assertEqual(canonical_json_bytes(checkpoint(rp,s)),canonical_json_bytes(env))
            self.assertLessEqual(len(s.history),P.n+P.w+1)
            return canonical_json_bytes(out),out
        first,outputs=replay_run(records)
        self.assertEqual(first,replay_run(records)[0])
        self.assertEqual(first,replay_run(records,True)[0])
        extended=replay_run(records+[candle(9,10000,109)])[1]
        self.assertEqual(outputs,extended[:len(outputs)])
        self.assertEqual(sha256_bytes(first),sha256_bytes(replay_run(records,True)[0]))

    def test_T20_precision(self):
        cases=[(["100.000000000000003","100.000000000000006","100.00000000000001"],
                "0.00000000000001","0.000000000000","UP"),
               (["100.00000000001","100.00000000003","100.00000000005"],
                "0.00000000005","0.000000000000","UP"),
               (["100.00000000005","100.00000000010","100.00000000015"],
                "0.00000000015","0.000000000002","UP"),
               (["99.999999999999997","99.999999999999994","99.99999999999999"],
                "-0.00000000000001","0.000000000000","DOWN")]
        for move,d,ret,direction in cases:
            with self.subTest(move=move),localcontext() as ctx:
                ctx.prec=2
                o=run(fixture(move))[1][-1]
                self.check(o,displacement=d,**{"return":ret},direction=direction,efficiency="1.000000000000")
                if abs(exact(d))==Fraction(1,10**14):
                    self.assertEqual(o["impulse"],"0.000000000000")


if __name__=="__main__":
    unittest.main(verbosity=2)
