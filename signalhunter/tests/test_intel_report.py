import unittest, tempfile, sqlite3, threading
from pathlib import Path
from unittest.mock import patch
import server
from radar import Radar

class IntelReportTests(unittest.TestCase):
    def test_report_and_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with patch.object(server,'DATA',root),patch.object(server,'DB',root/'signals.db'):
                # Copy the existing test schema, then isolate test inserts.
                with sqlite3.connect(self.original_db) as src,sqlite3.connect(server.DB) as dst:
                    src.backup(dst)
                with server.connect() as c:
                    c.execute('DELETE FROM observations')
                    c.execute('DELETE FROM signals')
                    c.execute('DELETE FROM analysis_events')
                    c.execute('INSERT INTO signals(hz,first_seen,last_seen,peak,snr,bandwidth) VALUES(?,?,?,?,?,?)',(103800000,server.now(),server.now(),-20,15,100000))
                    c.execute('INSERT INTO observations(hz,seen,snr,bandwidth) VALUES(?,?,?,?)',(103800000,server.now(),15,100000))
                server.save_recognition(103800000,{'label':'Likely broadcast audio','clip_percent':0})
                report=server.intel_report()
                self.assertEqual(report['new'],1)
                self.assertEqual(report['observations'],1)
                self.assertEqual(report['analysis_events']['analysed'],1)
                self.assertEqual(report['categories'][0]['group'],'FM broadcast')
                name=server.create_backup()
                with sqlite3.connect(root/'database-backups'/name) as c:
                    self.assertEqual(c.execute('PRAGMA quick_check').fetchone()[0],'ok')
                    self.assertEqual(c.execute('SELECT count(*) FROM observations').fetchone()[0],1)
    def setUp(self):
        self.original_db=server.DB
    def test_persistent_positions(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);state={'mode':'idle'}
            radar=Radar(p,p/'signals.db',threading.RLock(),state)
            radar.ingest({'messages':2,'aircraft':[{'hex':'abc123','seen':0.1,'seen_pos':0.1,'lat':52.0,'lon':-1.0,'alt_baro':10000}]},None)
            radar=Radar(p,p/'signals.db',threading.RLock(),state)
            self.assertEqual(len(radar.saved_trail('abc123')['points']),1)
            self.assertEqual(radar.daily()[0]['aircraft'],1)
            with self.assertRaises(ValueError):radar.saved_trail('../')
