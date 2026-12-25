import unittest
from datafeed_consumer import *
class DataFeedConsumerTest(unittest.TestCase):
    def test_units_and_metadata_scope(self):
        w=scope("VAL")["BTCUSDT","1d","2025H1"];m=expected_months(w.start_us-90*DAY,w.end_us)
        self.assertEqual(m[0],{"month":"2024-10","unit":"ms"})
        self.assertEqual(m[3],{"month":"2025-01","unit":"us"})
        self.assertEqual(m[-1],{"month":"2025-06","unit":"us"})
    def test_formal_packet_denied(self):
        with self.assertRaises(GateError):verify_rehearsal_packet({"manifest":{"experiment":EXPERIMENT,"mode":"FORMAL"}},"DEV","BTCUSDT","2021H1")
if __name__=="__main__":unittest.main()
