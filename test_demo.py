import unittest
from demo import demo


class Demo(unittest.TestCase):
    def test_stable_case(self):
        self.assertEqual(demo(), demo())
        events = demo()['events']
        self.assertEqual(len(events), 5)
        self.assertEqual(events[0]['severity'], 'High')
        self.assertEqual(events[1]['group'], 'TCP')
        self.assertEqual(events[-1]['action'], 'Changed')

