import unittest
from unittest.mock import patch
from windows import parse_tcp, processes


class WindowsTests(unittest.TestCase):
    def test_tcp(self):
        rows, _ = parse_tcp('TCP 127.0.0.1:80 0.0.0.0:0 LISTENING 9\n'
                            'TCP [::1]:42 [::1]:90 ESTABLISHED 8\n'
                            'UDP x y 1\nTCP a b TIME_WAIT 4')
        self.assertEqual(len(rows), 2)

    @patch('windows.execute', return_value='[{"Id": 8,"ProcessName":"Example"}]')
    def test_processes(self, _):
        self.assertEqual(processes(), ({'8': 'Example'}, 0))

