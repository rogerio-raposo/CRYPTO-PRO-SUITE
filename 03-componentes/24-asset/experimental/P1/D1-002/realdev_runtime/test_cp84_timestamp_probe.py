import io, zipfile, unittest
from cp84_timestamp_probe import inspect, PAIR
from source_contract import sha, bounds, ContractError
def fixture(delta=3599999,shift=0):
    a=bounds(PAIR["month"])[0]//1000+shift
    d=io.BytesIO()
    with zipfile.ZipFile(d,"w") as z:z.writestr("BTCUSDT-1h-2021-02.csv",f"{a},1,2,1,2,1,{a+delta},1,1,1,1,0\n")
    raw=d.getvalue();return raw,(sha(raw)+"  BTCUSDT-1h-2021-02.zip\n").encode()
class Probe(unittest.TestCase):
    def test_valid(self):
        d=inspect(*fixture());self.assertEqual(d["producer"]["result"],"PASS");self.assertEqual(d["independent_verifier"]["result"],"PASS")
    def test_offset(self):
        d=inspect(*fixture(delta=3600000));self.assertEqual(d["failures_by_type"],{"CLOSE_OFFSET":1,"LATE_CLOSE":1});self.assertEqual(d["producer"]["result"],"DENIED");self.assertEqual(d["independent_verifier"]["result"],"DENIED")
    def test_backward_same_month(self):
        d=inspect(*fixture(delta=-1000,shift=3600000))
        self.assertEqual(d["timestamp_quarantinable_rows"],1)
        self.assertEqual(d["timestamp_fatal_rows"],0)
        # Single quarantined row is fatal because no accepted rows remain.
        self.assertEqual(d["producer"]["result"],"DENIED")
    def test_backward_outside_month(self):
        d=inspect(*fixture(delta=-1000))
        self.assertEqual(d["timestamp_fatal_rows"],1)
        self.assertIn("CLOSE_OUTSIDE_MONTH",d["failures_by_type"])
        self.assertEqual(d["producer"]["result"],"DENIED")
        self.assertEqual(d["independent_verifier"]["result"],"DENIED")
    def test_early_close(self):
        d=inspect(*fixture(delta=1800000))
        self.assertEqual(d["timestamp_fatal_rows"],1)
        self.assertIn("EARLY_CLOSE",d["failures_by_type"])
    def test_alignment(self):
        self.assertEqual(inspect(*fixture(shift=1))["failures_by_type"],{"OPEN_ALIGNMENT":1})
    def test_checksum(self):
        raw,check=fixture()
        with self.assertRaises(ContractError):inspect(raw+b"x",check)
if __name__=="__main__":unittest.main()
