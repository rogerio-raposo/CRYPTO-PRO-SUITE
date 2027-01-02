import unittest
from acquisition_telemetry import Progress
import expanded_transport as tr
class Tests(unittest.TestCase):
    def test_success(self):
        p=Progress();events=[]
        f=lambda *a,**k:b"test"
        for i in range(1,133):
            c=p.get(i,"CHECKSUM","not-output",9,deadline=1,fetch=f,emit=events.append)
            z=p.get(i,"ZIP","not-output",9,deadline=1,fetch=f,emit=events.append)
            p.verify(i,{},z,c,verify=lambda *a:True,emit=events.append)
        self.assertEqual((p.calls_started,p.bodies_returned,p.pairs_verified),(264,264,132))
        self.assertEqual(events,[])
    def test_failure_no_raw_details(self):
        p=Progress();events=[]
        def fail(*a,**k):raise tr.TransportFault(tr.Failure.HTTP_ACCESS_DENIED)
        with self.assertRaises(tr.TransportFault):p.get(1,"CHECKSUM","not-output",9,deadline=1,fetch=fail,emit=events.append)
        self.assertEqual(events,["FAIL pair=1/132 kind=CHECKSUM stage=HTTP_ACCESS_DENIED calls_started=1 bodies_returned=0 pairs_verified=0"])
    def test_unexpected_error_no_raw_details(self):
        p=Progress();events=[]
        def fail(*a,**k):raise RuntimeError("never print arbitrary details")
        with self.assertRaises(RuntimeError):p.get(1,"CHECKSUM","not-output",9,deadline=1,fetch=fail,emit=events.append)
        self.assertIn("WORKER_UNKNOWN",events[0]);self.assertNotIn("never print",events[0])
    def test_pair_failure(self):
        p=Progress();events=[]
        f=lambda *a,**k:b"test"
        c=p.get(1,"CHECKSUM","not-output",9,deadline=1,fetch=f,emit=events.append)
        z=p.get(1,"ZIP","not-output",9,deadline=1,fetch=f,emit=events.append)
        def reject(*a):raise ValueError("no arbitrary content")
        with self.assertRaises(ValueError):p.verify(1,{},z,c,verify=reject,emit=events.append)
        self.assertEqual(events,["FAIL pair=1/132 kind=PAIR stage=PAIR_CONTRACT calls_started=2 bodies_returned=2 pairs_verified=0"])
if __name__=="__main__":unittest.main(verbosity=2)
