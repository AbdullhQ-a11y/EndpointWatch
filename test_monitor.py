import tempfile
import unittest
from pathlib import Path
from monitor import Monitor, files, severity


class Changes(unittest.TestCase):
    def test_integrity(self):
        with tempfile.TemporaryDirectory() as folder:
            m = Monitor()
            p = Path(folder) / 'policy.txt'
            scan = lambda: m.update({'Files': lambda: files(folder)})['events']
            self.assertEqual(scan(), [])
            p.write_text('one')
            self.assertEqual(scan()[0]['action'], 'Added')
            p.write_text('two')
            self.assertEqual(scan()[0]['action'], 'Changed')
            self.assertEqual(len(scan()), 2)
            p.unlink()
            self.assertEqual(scan()[0]['action'], 'Removed')

    def test_unavailable_does_not_create_removals(self):
        m = Monitor()
        m.update({'Files': lambda: ({'a': '1'}, 0)})
        def unavailable():
            raise OSError
        self.assertFalse(m.update({'Files': unavailable})['events'])
        self.assertFalse(m.update({'Files': lambda: ({}, 1)})['events'])

    def test_ranking(self):
        self.assertEqual(severity('Startup', 'demo', 'Added'), 'High')
        self.assertEqual(severity('Files', 'script.PS1', 'Changed'), 'Medium')

    def test_bounded(self):
        m = Monitor()
        m.update({'Processes': lambda: ({}, 0)})
        r = m.update({'Processes': lambda: ({str(i): 'p' for i in range(600)}, 0)})
        self.assertEqual(len(r['events']), 500)

