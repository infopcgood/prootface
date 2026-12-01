import math
import unittest
from prootface.metrics import Metrics, distribution


class MetricsTests(unittest.TestCase):
    def test_bounded_timings_and_expiring_event_rate(self):
        clock=[0.]
        metrics=Metrics(samples=3,window=5,clock=lambda:clock[0])
        for value in (100,1,2,3):
            metrics.observe('work',value)
        metrics.event('frames');clock[0]=1.;metrics.event('frames')
        snapshot=metrics.snapshot()
        self.assertEqual(snapshot['rates_hz']['frames'],2)
        self.assertEqual(snapshot['counts']['frames'],2)
        self.assertEqual(snapshot['timings']['work']['samples'],3)
        self.assertEqual(snapshot['timings']['work']['p95_ms'],3)
        clock[0]=7.
        self.assertEqual(metrics.snapshot()['rates_hz']['frames'],0)

    def test_invalid_timings_and_empty_distribution(self):
        for value in (-1,math.inf,math.nan):
            with self.assertRaises(ValueError): Metrics().observe('bad',value)
        self.assertIsNone(distribution([])['p95_ms'])
