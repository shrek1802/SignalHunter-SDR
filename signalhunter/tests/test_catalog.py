import unittest, numpy as np
import server
from live import channel_snr, RATE, BLOCK
class CatalogTest(unittest.TestCase):
    def test_groups(self):
        self.assertEqual(server.database_group(103800000),'FM broadcast')
        self.assertEqual(server.database_group(27781250),'CB radio')
        self.assertEqual(server.database_group(433920000),'Wireless / IoT shared')
        self.assertEqual(server.database_group(1090000000),'Aviation & navigation')
        self.assertEqual(server.database_group(455000000),'Business / shared allocations')
    def test_lifecycle(self):
        self.assertEqual(server.lifecycle({'clip_percent':10},None,0),'Overload suspected')
        self.assertEqual(server.lifecycle(None,'pending',0),'Queued')
    def test_rds(self):
        x='{"pi":"0xC204","ps":"BBC R2  "}'
        self.assertIsNone(server.parse_rds([x]))
        self.assertEqual(server.parse_rds([x,'bad',x]),{'ps':'BBC R2','pi':'0xC204'})
    def test_empty_activity(self):
        a=server.activity_profile(1749999999)
        self.assertEqual(len(a['grid']),7);self.assertEqual(len(a['grid'][0]),24)
        self.assertEqual(a['total'],0)
    def test_signal_estimate(self):
        hz=96200000;center=96450000;t=np.arange(BLOCK)/RATE
        z=.5*np.exp(2j*np.pi*(hz-center)*t)
        self.assertGreater(channel_snr(z,hz,center,'wbfm'),10)

    def test_priority_keeps_all_bands(self):
        from unittest.mock import patch
        plan=[(24,40),(88,108),(430,440)]
        with patch.object(server,'rows',return_value=[{'hz':103800000,'n':12}]):
            p=server.priority_plan(plan)
        self.assertEqual(p[0],(1,(88,108)))
        self.assertEqual(sorted(i for i,_ in p),[0,1,2])
