import unittest,io,zipfile
from unittest.mock import patch
import cp85_inventory as p
def fixture(pair,rows=None):
    a=p.sc.bounds(pair["month"])[0]//1000;name=p.rc.names(pair)[0]
    if rows is None:rows=[f"{a},1,2,1,2,1,{a+3599999},1,1,1,1,0\n"]
    z=io.BytesIO()
    with zipfile.ZipFile(z,"w") as f:f.writestr(name[:-4]+".csv","".join(rows))
    raw=z.getvalue();return raw,(p.sc.sha(raw)+"  "+name+"\n").encode()
class Scan(unittest.TestCase):
    def setUp(self):self.pair=p.PLAN[4];self.a=p.sc.bounds(self.pair["month"])[0]//1000
    def row(self,a,delta=3599999,ohlc="1,2,1,2"):
        return f"{a},{ohlc},1,{a+delta},1,1,1,1,0\n"
    def test_valid_gap(self):
        d=p.inspect(self.pair,*fixture(self.pair));self.assertEqual(d["classification"],"VALID");self.assertEqual(d["missing_open_slots"],671)
    def test_checksum(self):
        a,b=fixture(self.pair);self.assertEqual(p.inspect(self.pair,a+b"x",b)["classification"],"FATAL_ARCHIVE")
    def test_quarantine(self):
        d=p.inspect(self.pair,*fixture(self.pair,[self.row(self.a),self.row(self.a+3600000,-1)]));self.assertEqual(d["classification"],"CP82_QUARANTINE");self.assertEqual(d["cp82_quarantinable_rows"],1)
    def test_mixed_fatal(self):
        d=p.inspect(self.pair,*fixture(self.pair,[self.row(self.a,1800000),self.row(self.a,ohlc="2,1,1,2"),self.row(self.a+3600000), "bad\n"]));self.assertEqual(d["classification"],"FATAL_ROWS");self.assertEqual(d["flags"]["EARLY_CLOSE"],1);self.assertEqual(d["flags"]["ORDER"],1);self.assertEqual(d["flags"]["OHLC"],1);self.assertEqual(d["flags"]["COLUMNS"],1)
    def test_empty_after_quarantine(self):
        d=p.inspect(self.pair,*fixture(self.pair,[self.row(self.a+3600000,-1)]));self.assertEqual(d["classification"],"FATAL_ROWS")
    def test_full_inventory(self):
        urls={q["url"]+s:b for q in p.PLAN for s,b in zip(("",".CHECKSUM"),fixture(q))}
        calls=[];out=[]
        def get(u,cap,**kw):calls.append(u);return urls[u]
        s=p.inventory(get=get,output=lambda k,x:out.append((k,x)))
        self.assertEqual(s["coverage"],"COMPLETE");self.assertEqual(len(calls),248);self.assertEqual(len(set(calls)),248);self.assertEqual(s["classes"],{"VALID":124})
    def test_systemic_stop(self):
        def fail(*a,**kw):raise p.TransportFault(p.Failure.HTTP_RATE_LIMIT)
        s=p.inventory(get=fail,output=lambda *a:None);self.assertEqual(s["coverage"],"INCOMPLETE");self.assertEqual(s["requests_attempted"],1)
    def test_isolated_404(self):
        def fail(*a,**kw):raise p.TransportFault(p.Failure.HTTP_NOT_FOUND)
        s=p.inventory(get=fail,output=lambda *a:None);self.assertEqual(s["pairs_reported"],124);self.assertEqual(s["coverage"],"INCOMPLETE")
if __name__=="__main__":unittest.main()
